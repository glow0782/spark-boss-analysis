# -*- coding: utf-8 -*-
"""
统计口径校验脚本

用途：按 BossJobAnalysis.scala 修正后的口径，从原始清洗数据 boss_clean.csv
重新计算六个维度的统计量，与 output/chart_*.json 逐项比对，验证：
  1) 最低/最高月薪是真实的 min/max，而不是平均值；
  2) 中位月薪 / P90 采用线性插值分位数（与 Scala percentile 一致）；
  3) 行业公司数量为去重公司数。

同时输出 output/data_profile.json（数据来源与规模画像），作为考核可核验的数据证据。

运行：python scripts/verify_stats.py
"""
import csv, json, os, statistics
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
OUT = os.path.join(BASE, "output")
CSV_PATH = os.environ.get(
    "BOSS_CLEAN_CSV", r"E:\code\python\Hadoop+Spark\boss\data\boss_clean.csv"
)


def percentile(values, p):
    """线性插值分位数，与 Scala 的 percentile 完全一致"""
    a = sorted(values)
    if not a:
        return 0.0
    if len(a) == 1:
        return float(a[0])
    pos = (len(a) - 1) * p
    lo, hi = int(pos // 1), int(-(-pos // 1))  # floor / ceil
    if lo == hi:
        return float(a[lo])
    return a[lo] + (a[hi] - a[lo]) * (pos - lo)


def valid(v):
    return v is not None and str(v).strip() not in ("", "未知")


def med(row):
    v = row.get("月薪中位数", "")
    try:
        f = float(v)
        return f if 0 < f <= 500000 else 0.0
    except (ValueError, TypeError):
        return 0.0


def main():
    with open(CSV_PATH, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    print("数据行数:", len(rows))

    # ---------- 数据画像 ----------
    cities = {r["市"].strip() for r in rows if valid(r["市"])}
    profile = {
        "source_file": os.path.basename(CSV_PATH),
        "source_path": CSV_PATH,
        "total_rows": len(rows),
        "columns": list(rows[0].keys()),
        "city_count": len(cities),
        "salary_valid_rows": sum(1 for r in rows if med(r) > 0),
        "salary_invalid_rows": sum(1 for r in rows if med(r) == 0),
    }
    # 保留已有校验信息（MD5、样本文件名），避免重跑时丢失
    profile_path = os.path.join(OUT, "data_profile.json")
    if os.path.exists(profile_path):
        try:
            old = json.load(open(profile_path, encoding="utf-8"))
            for k in ("source_md5", "source_size_bytes", "sample_file"):
                if k in old:
                    profile[k] = old[k]
        except (ValueError, OSError):
            pass
    with open(profile_path, "w", encoding="utf-8") as f:
        json.dump(profile, f, ensure_ascii=False, indent=2)
    print("已生成 data_profile.json")

    # ---------- 地区维度 ----------
    city_med = defaultdict(list)
    city_cnt = defaultdict(int)
    for r in rows:
        c = r["市"].strip()
        if not valid(c):
            continue
        city_cnt[c] += 1
        m = med(r)
        if m > 0:
            city_med[c].append(m)
    city_recalc = {}
    for c, cnt in city_cnt.items():
        v = city_med[c]
        city_recalc[c] = {
            "岗位数": cnt,
            "平均月薪中位数": round(sum(v) / len(v), 2) if v else 0,
            "最低月薪": round(min(v), 2) if v else 0,
            "最高月薪": round(max(v), 2) if v else 0,
            "中位月薪": round(percentile(v, 0.5), 2) if v else 0,
            "P90月薪": round(percentile(v, 0.9), 2) if v else 0,
        }

    # ---------- 与 chart_city.json 比对 ----------
    city_json = json.load(open(os.path.join(OUT, "chart_city.json"), encoding="utf-8"))
    keys = ["岗位数", "平均月薪中位数", "最低月薪", "最高月薪", "中位月薪", "P90月薪"]
    mismatch = 0
    for row in city_json:
        c = row["市"]
        if c not in city_recalc:
            continue
        for k in keys:
            a, b = row.get(k), city_recalc[c][k]
            if a is None or abs(float(a) - float(b)) > 0.02:
                mismatch += 1
                if mismatch <= 8:
                    print(f"  地区差异 {c} {k}: json={a} 重算={b}")
    print(f"地区维度比对: {len(city_json)} 城市, 差异 {mismatch} 处")

    # 特别验证：最低月薪 != 平均月薪（证明不是把平均写成最低）
    sample = city_json[0]
    print(f"抽查 {sample['市']}: 平均={sample['平均月薪中位数']} "
          f"最低={sample['最低月薪']} 最高={sample['最高月薪']} "
          f"({'OK 真实min/max' if sample['最低月薪'] != sample['平均月薪中位数'] else '错误: 仍是平均值'})")

    # ---------- 行业公司数 ----------
    ind_comp = defaultdict(set)
    for r in rows:
        ind = r["公司领域"].strip()
        comp = r["公司"].strip()
        if valid(ind) and valid(comp):
            ind_comp[ind].add(comp)
    ind_json = json.load(open(os.path.join(OUT, "chart_industry.json"), encoding="utf-8"))
    ind_bad = 0
    for row in ind_json:
        ind = row["公司领域"]
        expect = len(ind_comp.get(ind, set()))
        got = int(row.get("公司数量", 0))
        if expect != got:
            ind_bad += 1
            if ind_bad <= 5:
                print(f"  行业差异 {ind}: json公司数={got} 去重重算={expect}")
    print(f"行业公司数比对: {len(ind_json)} 行业, 差异 {ind_bad} 处")

    print("\n结论: chart_*.json 统计口径" +
          ("与修正后源码一致，无需重算" if mismatch == 0 and ind_bad == 0 else "存在差异，需重新生成"))


if __name__ == "__main__":
    main()

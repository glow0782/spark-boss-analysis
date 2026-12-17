# -*- coding: utf-8 -*-
"""
用修正后的统一口径重算六份 chart_*.json

统计口径与 BossJobAnalysis.scala 修正版完全一致：
  - 平均月薪 = 有效月薪中位数之和 / 有效样本数
  - 最低/最高月薪 = 有效月薪中位数的真实 min / max
  - 中位月薪 / P90 = 线性插值分位数（对应 Scala percentile）
  - 行业公司数 = 去重公司数
  - 技能占比 = 技能出现次数 / 岗位总数 × 100

重算后同步刷新 chart_data.js（file:// 离线模式的快照）。
运行：python scripts/regen_charts.py
"""
import csv, json, os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
OUT = os.path.join(BASE, "output")
CSV_PATH = os.environ.get(
    "BOSS_CLEAN_CSV", r"E:\code\python\Hadoop+Spark\boss\data\boss_clean.csv"
)


def percentile(values, p):
    a = sorted(values)
    if not a:
        return 0.0
    if len(a) == 1:
        return float(a[0])
    pos = (len(a) - 1) * p
    lo, hi = int(pos // 1), int(-(-pos // 1))
    return float(a[lo]) if lo == hi else a[lo] + (a[hi] - a[lo]) * (pos - lo)


def r2(x):
    return round(x, 2)


def valid(v):
    return v is not None and str(v).strip() not in ("", "未知")


def med(row):
    try:
        f = float(row.get("月薪中位数", ""))
        return f if 0 < f <= 500000 else 0.0
    except (ValueError, TypeError):
        return 0.0


def dump(name, data):
    p = os.path.join(OUT, name)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print(f"  {name}: {len(data)} 条, {os.path.getsize(p)} bytes")


def main():
    with open(CSV_PATH, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    total = len(rows)
    print("数据行数:", total)

    # 1. 城市
    cm, cc = defaultdict(list), defaultdict(int)
    for r in rows:
        c = r["市"].strip()
        if not valid(c):
            continue
        cc[c] += 1
        m = med(r)
        if m > 0:
            cm[c].append(m)
    city = []
    for c, n in cc.items():
        v = cm[c]
        city.append({
            "市": c, "岗位数": n,
            "平均月薪中位数": r2(sum(v) / len(v)) if v else 0,
            "最低月薪": r2(min(v)) if v else 0,
            "最高月薪": r2(max(v)) if v else 0,
            "中位月薪": r2(percentile(v, 0.5)) if v else 0,
            "P90月薪": r2(percentile(v, 0.9)) if v else 0,
        })
    city.sort(key=lambda x: x["岗位数"], reverse=True)

    # 2. 学历
    level_map = {"初中及以下": 1, "高中": 2, "中专/中技": 3, "大专": 4, "本科": 5, "硕士": 6, "博士": 7}
    em, ec = defaultdict(list), defaultdict(int)
    for r in rows:
        e = r["学历要求"].strip()
        if not valid(e):
            continue
        lv = r["学历等级"].strip()
        key = (e, lv)
        ec[key] += 1
        m = med(r)
        if m > 0:
            em[key].append(m)
    edu = []
    for (e, lv), n in ec.items():
        v = em[(e, lv)]
        edu.append({
            "学历要求": e, "学历等级": float(lv) if lv else 0,
            "岗位数": n,
            "平均月薪中位数": r2(sum(v) / len(v)) if v else 0,
            "最低月薪": r2(min(v)) if v else 0,
            "最高月薪": r2(max(v)) if v else 0,
            "中位月薪": r2(percentile(v, 0.5)) if v else 0,
        })
    edu.sort(key=lambda x: x["岗位数"], reverse=True)

    # 3. 经验
    em2, ec2, elow, ehigh = defaultdict(list), defaultdict(int), defaultdict(list), defaultdict(list)
    for r in rows:
        e = r["经验要求"].strip()
        if not valid(e):
            continue
        ec2[e] += 1
        m = med(r)
        if m > 0:
            em2[e].append(m)
        try:
            lo = float(r["经验下限"])
            if lo > 0:
                elow[e].append(lo)
        except (ValueError, TypeError):
            pass
        try:
            hi = float(r["经验上限"])
            if hi > 0:
                ehigh[e].append(hi)
        except (ValueError, TypeError):
            pass
    exp = []
    for e, n in ec2.items():
        v = em2[e]
        exp.append({
            "经验要求": e, "岗位数": n,
            "平均月薪中位数": r2(sum(v) / len(v)) if v else 0,
            "最低月薪": r2(min(v)) if v else 0,
            "最高月薪": r2(max(v)) if v else 0,
            "中位月薪": r2(percentile(v, 0.5)) if v else 0,
            "经验下限均值": r2(sum(elow[e]) / len(elow[e])) if elow[e] else 0,
            "经验上限均值": r2(sum(ehigh[e]) / len(ehigh[e])) if ehigh[e] else 0,
        })
    exp.sort(key=lambda x: x["经验下限均值"])

    # 4. 技能
    sc = defaultdict(int)
    sm = defaultdict(float)
    for r in rows:
        m = med(r)
        for s in r["技能需求"].split("|"):
            s = s.strip()
            if len(s) > 1:
                sc[s] += 1
                sm[s] += m
    skill = [{
        "skill": s, "岗位数": n,
        "平均月薪": r2(sm[s] / n) if n else 0,
        "占比": r2(n / total * 100),
    } for s, n in sc.items()]
    skill.sort(key=lambda x: x["岗位数"], reverse=True)

    # 5. 行业
    im, ic, icomp = defaultdict(list), defaultdict(int), defaultdict(set)
    for r in rows:
        ind = r["公司领域"].strip()
        if not valid(ind):
            continue
        ic[ind] += 1
        m = med(r)
        if m > 0:
            im[ind].append(m)
        comp = r["公司"].strip()
        if valid(comp):
            icomp[ind].add(comp)
    industry = []
    for ind, n in ic.items():
        v = im[ind]
        industry.append({
            "公司领域": ind, "岗位数": n,
            "平均月薪": r2(sum(v) / len(v)) if v else 0,
            "中位月薪": r2(percentile(v, 0.5)) if v else 0,
            "公司数量": len(icomp[ind]),
        })
    industry.sort(key=lambda x: x["岗位数"], reverse=True)

    # 6. 薪资区间
    def bucket(m):
        if m == 0:
            return "未知"
        for hi, name in [(5000, "5k及以下"), (10000, "5-10k"), (15000, "10-15k"),
                         (20000, "15-20k"), (30000, "20-30k"), (50000, "30-50k")]:
            if m <= hi:
                return name
        return "50k以上"
    bc, bm = defaultdict(int), defaultdict(float)
    for r in rows:
        m = med(r)
        b = bucket(m)
        bc[b] += 1
        bm[b] += m
    order = ["5k及以下", "5-10k", "10-15k", "15-20k", "20-30k", "30-50k", "50k以上", "未知"]
    salary = [{"薪资区间": b, "岗位数": bc[b],
               "平均月薪": r2(bm[b] / bc[b]) if bc[b] else 0}
              for b in order if bc[b]]

    print("重算完成，写出 chart_*.json:")
    for name, data in [
        ("chart_city.json", city), ("chart_education.json", edu),
        ("chart_experience.json", exp), ("chart_skill.json", skill),
        ("chart_industry.json", industry), ("chart_salary.json", salary),
    ]:
        dump(name, data)

    # 刷新离线快照 chart_data.js（保留旧字段结构，供旧版页面兼容）
    snapshot = {
        "city": city, "edu": edu, "exp": exp, "salary": salary,
        "industry": industry, "skill": skill,
    }
    p = os.path.join(OUT, "chart_data.js")
    with open(p, "w", encoding="utf-8") as f:
        f.write("window.CHART_DATA = ")
        json.dump(snapshot, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")
    print(f"  chart_data.js 已刷新, {os.path.getsize(p)} bytes")


if __name__ == "__main__":
    main()

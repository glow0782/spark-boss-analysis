# -*- coding: utf-8 -*-
"""从清洗后的行级数据 boss_clean.csv 生成看板用的紧凑数据文件。

输入: E:\\code\\python\\Hadoop+Spark\\boss\\data\\boss_clean.csv (20004 条, 27 列)
输出: output/records.json          (http 模式 fetch)
      output/records_data.js       (file:// 双击模式，window.RECORDS = {...})

做法: 对城市/区/学历/经验/行业/岗位/公司/技能做字典编码，每条记录只存索引，
显著压缩体积（原始 CSV 8.4MB -> 约 2.1MB）。重跑 Spark 后用本脚本刷新看板数据。
"""
import csv
import json
import os

SRC = r"E:\code\python\Hadoop+Spark\boss\data\boss_clean.csv"
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(BASE, "output")
SAL_LABELS = ["5k及以下", "5-10k", "10-15k", "15-20k", "20-30k", "30-50k", "50k以上"]


def salary_bucket(v):
    if not v:
        return -1
    v = float(v)
    if v <= 5000: return 0
    if v <= 10000: return 1
    if v <= 15000: return 2
    if v <= 20000: return 3
    if v <= 30000: return 4
    if v <= 50000: return 5
    return 6


def build_dict(rows, key):
    vals = sorted({r[key] for r in rows if r[key]})
    return vals, {v: i for i, v in enumerate(vals)}


def main():
    if not os.path.exists(SRC):
        raise FileNotFoundError("找不到清洗数据: " + SRC)
    rows = list(csv.DictReader(open(SRC, encoding="utf-8-sig")))

    cities, ci = build_dict(rows, "市")
    dists, di = build_dict(rows, "区")
    edus, ei = build_dict(rows, "学历要求")
    exps, xi = build_dict(rows, "经验要求")
    inds, ni = build_dict(rows, "公司领域")
    titles, ti = build_dict(rows, "岗位名称")
    comps, coi = build_dict(rows, "公司")

    skill_counter = {}
    for r in rows:
        for s in r["技能需求"].split("|"):
            s = s.strip()
            if s:
                skill_counter[s] = skill_counter.get(s, 0) + 1
    skills = [s for s, _ in sorted(skill_counter.items(), key=lambda x: -x[1])]
    si = {s: i for i, s in enumerate(skills)}

    records = []
    for r in rows:
        sk = [si[s.strip()] for s in r["技能需求"].split("|") if s.strip() in si]
        mid = int(float(r["月薪中位数"])) if r["月薪中位数"] else -1
        records.append([
            ci.get(r["市"], -1), di.get(r["区"], -1), ei.get(r["学历要求"], -1),
            xi.get(r["经验要求"], -1), ni.get(r["公司领域"], -1),
            salary_bucket(r["月薪中位数"]), mid, sk,
            ti.get(r["岗位名称"], -1), coi.get(r["公司"], -1), r["薪资"],
        ])

    payload = {
        "meta": {"total": len(rows)},
        "dict": {"cities": cities, "dists": dists, "edus": edus, "exps": exps,
                 "inds": inds, "titles": titles, "comps": comps,
                 "skills": skills, "salLabels": SAL_LABELS},
        "records": records,
    }
    text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "records.json"), "w", encoding="utf-8") as f:
        f.write(text)
    with open(os.path.join(OUT_DIR, "records_data.js"), "w", encoding="utf-8") as f:
        f.write("window.RECORDS = " + text + ";\n")

    print("records:", len(records))
    print("output/records.json    ", os.path.getsize(os.path.join(OUT_DIR, "records.json")), "bytes")
    print("output/records_data.js ", os.path.getsize(os.path.join(OUT_DIR, "records_data.js")), "bytes")


if __name__ == "__main__":
    main()

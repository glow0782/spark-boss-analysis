# -*- coding: utf-8 -*-
"""根据 Spark 分析结果生成说明书插图（学术朴素风格）。"""
import os
import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

plt.rcParams["font.sans-serif"] = ["SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 10.5
plt.rcParams["axes.edgecolor"] = "#555555"
plt.rcParams["axes.linewidth"] = 0.8

BASE = r"F:\专业课\Spark\scala\output"
FIG = os.path.join(BASE, "figures")
os.makedirs(FIG, exist_ok=True)

BLUE = "#2E5C8A"
RED = "#B4453C"
GRAY = "#8A8A8A"

import json

# 统一从 chart_*.json 读取（与修正后的统计口径一致），不再依赖已从 HDFS 下载的 *_stats.csv
_JSON_MAP = {
    "region_stats.csv": "chart_city.json",
    "edu_stats.csv": "chart_education.json",
    "exp_stats.csv": "chart_experience.json",
    "salary_stats.csv": "chart_salary.json",
    "industry_stats.csv": "chart_industry.json",
    "skill_stats.csv": "chart_skill.json",
}

def read(name):
    """兼容旧调用名，实际从 chart_*.json 读取并补齐缺失字段。"""
    fname = _JSON_MAP.get(name, name)
    with open(os.path.join(BASE, fname), encoding="utf-8") as f:
        rows = json.load(f)
    # 薪资维度旧脚本用“岗位数/薪资区间”，JSON 同名；补默认字段避免 KeyError
    for r in rows:
        for k, v in (("岗位数", 0), ("平均月薪中位数", 0), ("平均月薪", 0),
                     ("中位月薪", 0), ("公司领域", ""), ("skill", ""),
                     ("薪资区间", ""), ("学历要求", ""), ("经验要求", ""),
                     ("市", "")):
            r.setdefault(k, v)
    return rows

def grid(ax, axis="y"):
    ax.grid(axis=axis, alpha=0.22, lw=0.5, color="#666666")
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)

def save(fig, name):
    fig.tight_layout()
    p = os.path.join(FIG, name)
    fig.savefig(p, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", p)

# 图1 城市岗位数 Top12 + 平均月薪
r = read("region_stats.csv")
r = sorted(r, key=lambda x: int(x["岗位数"]), reverse=True)[:12]
city = [x["市"] for x in r]
cnt = [int(x["岗位数"]) for x in r]
avg = [float(x["平均月薪中位数"]) for x in r]
fig, ax = plt.subplots(figsize=(8.4, 4.6))
bars = ax.bar(city, cnt, color=BLUE, width=0.62, label="岗位数")
ax.set_ylabel("岗位数（条）", color=BLUE)
ax.tick_params(axis="x", labelrotation=35)
grid(ax)
ax2 = ax.twinx()
ax2.plot(city, avg, color=RED, marker="o", ms=4.5, lw=1.6, label="平均月薪")
ax2.set_ylabel("平均月薪中位数（元）", color=RED)
ax2.grid(False)
for s in ("top",):
    ax2.spines[s].set_visible(False)
ax.set_title("各城市岗位数量与平均月薪（岗位数 Top12）", fontweight="bold")
save(fig, "fig1_region.png")

# 图2 学历分布 + 平均月薪
e = read("edu_stats.csv")
order = ["初中及以下", "高中", "中专/中技", "大专", "本科", "硕士", "博士"]
emap = {x["学历要求"]: x for x in e}
edu = [k for k in order if k in emap]
cnt = [int(emap[k]["岗位数"]) for k in edu]
avg = [float(emap[k]["平均月薪中位数"]) for k in edu]
fig, ax = plt.subplots(figsize=(8.4, 4.4))
ax.bar(edu, cnt, color=BLUE, width=0.6, label="岗位数")
ax.set_ylabel("岗位数（条）", color=BLUE)
ax.tick_params(axis="x", labelrotation=20)
grid(ax)
ax2 = ax.twinx()
ax2.plot(edu, avg, color=RED, marker="o", ms=4.5, lw=1.6)
ax2.set_ylabel("平均月薪中位数（元）", color=RED)
ax2.grid(False)
ax2.spines["top"].set_visible(False)
ax.set_title("不同学历要求的岗位数量与平均月薪", fontweight="bold")
save(fig, "fig2_education.png")

# 图3 经验分布 + 中位月薪
x = read("exp_stats.csv")
xorder = ["在校/应届", "1年以内", "1-3年", "3-5年", "5-10年", "10年以上"]
xmap = {a["经验要求"]: a for a in x}
xp = [k for k in xorder if k in xmap]
cnt = [int(xmap[k]["岗位数"]) for k in xp]
med = [float(xmap[k]["中位月薪"]) for k in xp]
fig, ax = plt.subplots(figsize=(8.4, 4.4))
ax.bar(xp, cnt, color=BLUE, width=0.6)
ax.set_ylabel("岗位数（条）", color=BLUE)
grid(ax)
ax2 = ax.twinx()
ax2.plot(xp, med, color=RED, marker="s", ms=4.5, lw=1.6)
ax2.set_ylabel("中位月薪（元）", color=RED)
ax2.grid(False)
ax2.spines["top"].set_visible(False)
ax.set_title("不同经验要求的岗位数量与中位月薪", fontweight="bold")
save(fig, "fig3_experience.png")

# 图4 薪资区间分布
s = read("salary_stats.csv")
sorder = ["5k及以下", "5-10k", "10-15k", "15-20k", "20-30k", "30-50k", "50k以上"]
smap = {a["薪资区间"]: a for a in s}
sk = [k for k in sorder if k in smap]
cnt = [int(smap[k]["岗位数"]) for k in sk]
fig, ax = plt.subplots(figsize=(8.4, 4.2))
bars = ax.bar(sk, cnt, color=[GRAY, BLUE, BLUE, BLUE, BLUE, RED, RED], width=0.62)
for b, v in zip(bars, cnt):
    ax.text(b.get_x() + b.get_width()/2, v + 80, str(v), ha="center", va="bottom", fontsize=9)
ax.set_ylabel("岗位数（条）")
ax.set_ylim(0, max(cnt) * 1.15)
grid(ax)
ax.set_title("岗位月薪区间分布", fontweight="bold")
save(fig, "fig4_salary.png")

# 图5 行业 Top10
ind = read("industry_stats.csv")
ind = sorted(ind, key=lambda a: int(a["岗位数"]), reverse=True)[:10]
name = [a["公司领域"] for a in ind][::-1]
cnt = [int(a["岗位数"]) for a in ind][::-1]
fig, ax = plt.subplots(figsize=(8.4, 5.0))
ax.barh(name, cnt, color=BLUE, height=0.62)
for i, v in enumerate(cnt):
    ax.text(v + 25, i, str(v), va="center", fontsize=9)
ax.set_xlabel("岗位数（条）")
ax.set_xlim(0, max(cnt) * 1.15)
grid(ax, axis="x")
ax.set_title("岗位数量最多的十个行业领域", fontweight="bold")
save(fig, "fig5_industry.png")

# 图6 技能 Top15
sk = read("skill_stats.csv")
sk = sorted(sk, key=lambda a: int(a["岗位数"]), reverse=True)[:15]
name = [a["skill"] for a in sk][::-1]
cnt = [int(a["岗位数"]) for a in sk][::-1]
fig, ax = plt.subplots(figsize=(8.4, 5.6))
ax.barh(name, cnt, color=BLUE, height=0.62)
for i, v in enumerate(cnt):
    ax.text(v + 12, i, str(v), va="center", fontsize=8.5)
ax.set_xlabel("岗位出现次数（次）")
ax.set_xlim(0, max(cnt) * 1.15)
grid(ax, axis="x")
ax.set_title("需求频次最高的十五项技能", fontweight="bold")
save(fig, "fig6_skill.png")

print("ALL FIGURES DONE")

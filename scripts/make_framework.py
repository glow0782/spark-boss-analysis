# -*- coding: utf-8 -*-
"""绘制系统总体框架与数据流程图（朴素学术风，淡色填充，中文 SimHei）。"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams["font.sans-serif"] = ["SimHei"]
plt.rcParams["axes.unicode_minus"] = False

OUT = r"F:\专业课\Spark\scala\output\figures"
os.makedirs(OUT, exist_ok=True)

fig, ax = plt.subplots(figsize=(13, 12))
ax.set_xlim(0, 105)
ax.set_ylim(0, 105)
ax.axis("off")

# 配色：淡填充 + 中等边框
LAYERS = {
    "collect": ("#E8F0FE", "#4A7FC1"),
    "prep":    ("#E6F4EA", "#3E8E5A"),
    "compute": ("#FEF3E0", "#C88A2E"),
    "result":  ("#F3E8FD", "#8A5BB5"),
    "viz":     ("#E0F4F5", "#2E8B8E"),
}


def box(x, y, w, h, text, key, fs=11.5, weight="normal", tc="#222222"):
    fc, ec = LAYERS[key]
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.4,rounding_size=1.6",
        linewidth=1.4, edgecolor=ec, facecolor=fc, zorder=2,
    )
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, fontweight=weight, color=tc,
            linespacing=1.5, zorder=3)


def layer_tag(x, y, h, text, key):
    fc, ec = LAYERS[key]
    patch = FancyBboxPatch(
        (x, y), 4.6, h,
        boxstyle="round,pad=0.2,rounding_size=1.0",
        linewidth=1.2, edgecolor=ec, facecolor=ec, zorder=2,
    )
    ax.add_patch(patch)
    ax.text(x + 2.3, y + h / 2, text, ha="center", va="center",
            fontsize=12, fontweight="bold", color="white",
            rotation=90, linespacing=1.2, zorder=3)


def arrow(x1, y1, x2, y2, label=None, label_side="right", fs=10):
    a = FancyArrowPatch(
        (x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=15,
        linewidth=1.5, color="#555555", shrinkA=0, shrinkB=0, zorder=4,
    )
    ax.add_patch(a)
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        dx = 2.2 if label_side == "right" else -2.2
        ha = "left" if label_side == "right" else "right"
        ax.text(mx + dx, my, label, ha=ha, va="center", fontsize=fs,
                color="#444444",
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9),
                zorder=5)


# ===== 标题 =====
ax.text(52.5, 101.5, "基于 Spark 的 Boss 直聘岗位分析系统总体框架",
        ha="center", va="center", fontsize=19, fontweight="bold", color="#1A1A1A")
ax.text(52.5, 97.8, "数据采集 → 分布式存储 → Spark 清洗与多维分析 → 可视化 的完整处理链路",
        ha="center", va="center", fontsize=11, color="#666666")

# ===== 层1：数据采集 =====
layer_tag(1, 84, 12, "数据采集层", "collect")
box(7, 84, 22, 12, "Boss 直聘平台\n计算机类岗位数据源", "collect", fs=11.5)
arrow(29, 90, 34, 90, "接口响应", fs=9.5)
box(34, 84, 37, 12, "DrissionPage 接口监听爬虫\n关键词(29) × 城市(24) 轮询采集\njobId 去重 · 随机延时 · 风控冷却", "collect", fs=10.5)
arrow(71, 90, 76, 90, "落盘", fs=9.5)
box(76, 84, 25, 12, "boss.csv\n20,004 条 · 17 字段", "collect", fs=11.5, weight="bold")

# 层间箭头
arrow(52.5, 84, 52.5, 79, "原始 CSV", "right", 10)

# ===== 层2：数据预处理 =====
layer_tag(1, 66, 12, "数据预处理层", "prep")
box(7, 66, 57, 12,
    "Python / pandas 结构化解析\n去重 · 缺失值填充 · 异常值修正\n薪资文本→月薪下限/上限/中位数 · 学历映射 1~7 级 · 经验年限解析",
    "prep", fs=10.5)
arrow(64, 72, 70, 72, "清洗", fs=9.5)
box(70, 66, 31, 12, "boss_clean.csv\n20,004 条 · 27 字段", "prep", fs=11.5, weight="bold")

arrow(52.5, 66, 52.5, 61, "清洗后 CSV", "right", 10)

# ===== 层3：分布式存储与计算（大层） =====
layer_tag(1, 32, 27, "分布式存储与计算层", "compute")
box(7, 47, 42, 10, "① 数据上传 HDFS\nsftp/scp → hadoop102\nhdfs://mycluster/user/hadoop/boss/data", "compute", fs=10)
box(55, 47, 45, 10, "② Scala 源码编译\nscala-compiler → boss_classes\n打包 boss-analysis.jar", "compute", fs=10)
box(7, 33, 42, 10, "③ 提交 YARN 集群\nspark-submit --master yarn\n3 Executors · Driver/Executor 1G", "compute", fs=10)
box(55, 33, 45, 10, "④ Spark SQL 六维度分析\n地区/学历/经验/薪资/技能/行业\n清洗 → 聚合 → 分位数 → 导出", "compute", fs=10)
arrow(28, 47, 28, 43.5)
arrow(77.5, 47, 77.5, 43.5)
arrow(49, 38, 55, 38)

arrow(52.5, 32, 52.5, 27, "分析结果", "right", 10)

# ===== 层4：结果存储 =====
layer_tag(1, 16, 10, "结果存储层", "result")
box(7, 16, 93, 10,
    "HDFS  /user/hadoop/boss/output/\ncleaned/ · 6×统计 CSV · 6×chart_*.json · summary_report.txt · _SUCCESS",
    "result", fs=11)

arrow(52.5, 16, 52.5, 12, "JSON 数据", "right", 10)

# ===== 层5：可视化 =====
layer_tag(1, 2, 9, "可视化展示层", "viz")
box(7, 2, 46, 9, "ECharts 5.5 交互式可视化页面\n双轴图 · 柱状图 · 条形图 · 悬停查看与图例切换", "viz", fs=10.5)
arrow(53, 6.5, 58, 6.5)
box(58, 2, 42, 9, "设计说明书\n7 章正文 · 18 张插图 · 12 张三线表", "viz", fs=10.5, weight="bold")

# ===== 页脚 =====
ax.text(52.5, -1.5,
        "数据规模 20,004 条  |  三节点 Hadoop HA 集群  |  Spark 3.3.1 (Scala 2.12.15)  |  JDK 1.8",
        ha="center", va="center", fontsize=9.5, color="#777777")

path = os.path.join(OUT, "framework.png")
plt.savefig(path, dpi=170, bbox_inches="tight", facecolor="white", pad_inches=0.25)
plt.close(fig)
print("框架流程图已生成:", path)

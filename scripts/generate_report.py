# -*- coding: utf-8 -*-
"""生成优化版《基于Spark的Boss直聘求职岗位大数据分析》设计说明书 docx
字体规范：一级标题黑体三号、二级标题黑体小三、正文宋体小四，
左对齐、首行缩进2字符、1.5倍行距、段前段后0；三线表；含数据分析插图。
"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

FIG = r"F:\专业课\Spark\scala\output\figures"
SS = r"F:\专业课\Spark\scala\output\screenshots"
OUT = os.environ.get(
    "REPORT_OUT",
    r"F:\专业课\Spark\scala\设计说明书_基于Spark的Boss直聘求职岗位大数据分析.docx"
)

HEI, SONG = "黑体", "宋体"
C_BODY = RGBColor(0x00, 0x00, 0x00)


# ---------- 基础工具 ----------
def set_font(run, name=SONG, size=12, bold=False, color=C_BODY):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:eastAsia"), name)
    rfonts.set(qn("w:ascii"), name)
    rfonts.set(qn("w:hAnsi"), name)


def set_indent(paragraph, chars=2, size=12):
    """首行缩进 N 字符（用 firstLineChars，兼容 WPS/Word）。"""
    ppr = paragraph._element.get_or_add_pPr()
    ind = ppr.find(qn("w:ind"))
    if ind is None:
        ind = OxmlElement("w:ind")
        ppr.append(ind)
    ind.set(qn("w:firstLineChars"), str(int(chars * 100)))
    ind.set(qn("w:firstLine"), str(int(chars * size * 20)))


def format_para(p, first_indent=2, size=12, align=WD_ALIGN_PARAGRAPH.LEFT):
    pf = p.paragraph_format
    pf.alignment = align
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    if first_indent:
        set_indent(p, first_indent, size)
    else:
        ppr = p._element.get_or_add_pPr()
        ind = ppr.find(qn("w:ind"))
        if ind is not None:
            ppr.remove(ind)
    return p


def heading(doc, text, level=1):
    """level1 黑体三号16pt；level2 黑体小三15pt；level3 黑体小四12pt。"""
    p = doc.add_paragraph()
    size = {1: 16, 2: 15, 3: 12}[level]
    run = p.add_run(text)
    set_font(run, HEI, size, bold=False)
    format_para(p, first_indent=2, size=size)
    # 大纲级别，便于生成目录结构
    ppr = p._element.get_or_add_pPr()
    ol = OxmlElement("w:outlineLvl")
    ol.set(qn("w:val"), str(level - 1))
    ppr.append(ol)
    return p


def para(doc, text, size=12, first_indent=2, align=WD_ALIGN_PARAGRAPH.JUSTIFY, bold=False):
    p = doc.add_paragraph()
    run = p.add_run(text)
    set_font(run, SONG, size, bold=bold)
    format_para(p, first_indent=first_indent, size=size, align=align)
    return p


def caption(doc, text):
    p = doc.add_paragraph()
    run = p.add_run(text)
    set_font(run, SONG, 10.5, bold=False)
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.line_spacing = 1.5
    pf.space_before = Pt(4)
    pf.space_after = Pt(8)
    set_indent(p, 0)
    return p


def add_figure(doc, filename, caption_text, width_cm=14.5):
    path = os.path.join(FIG, filename)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    set_indent(p, 0)
    p.add_run().add_picture(path, width=Cm(width_cm))
    caption(doc, caption_text)


def add_shot(doc, filename, caption_text, width_cm=15.0):
    """插入真实运行截图（来自 output/screenshots）+ 图题。"""
    path = os.path.join(SS, filename)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    set_indent(p, 0)
    p.add_run().add_picture(path, width=Cm(width_cm))
    caption(doc, caption_text)


def code_block(doc, lines):
    """代码/流程清单：等宽、灰底、无首行缩进、单倍行距。"""
    text = lines if isinstance(lines, str) else "\n".join(lines)
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(0.74)
    pf.line_spacing = 1.15
    pf.space_before = Pt(4)
    pf.space_after = Pt(6)
    set_indent(p, 0)
    ppr = p._element.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), "F4F4F4")
    ppr.append(shd)
    for i, line in enumerate(text.split("\n")):
        run = p.add_run(line + ("\n" if i < len(text.split("\n")) - 1 else ""))
        set_font(run, "Consolas", 10.5, color=RGBColor(0x33, 0x33, 0x33))
    return p


# ---------- 三线表 ----------
def _set_cell_border(cell, **kwargs):
    tc = cell._tc
    tcpr = tc.get_or_add_tcPr()
    borders = tcpr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tcpr.append(borders)
    for edge, val in kwargs.items():
        tag = "w:" + edge
        el = borders.find(qn(tag))
        if el is None:
            el = OxmlElement(tag)
            borders.append(el)
        el.set(qn("w:val"), val.get("val", "nil"))
        if "sz" in val:
            el.set(qn("w:sz"), str(val["sz"]))
        if "color" in val:
            el.set(qn("w:color"), val["color"])


def three_line_table(doc, headers, rows, widths=None, font_size=10.5):
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = True

    def fill(cell, text, bold=False):
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf = p.paragraph_format
        pf.line_spacing = 1.15
        pf.space_before = Pt(2)
        pf.space_after = Pt(2)
        set_indent(p, 0)
        r = p.add_run(str(text))
        set_font(r, HEI if bold else SONG, font_size, bold=bold)

    for i, h in enumerate(headers):
        fill(t.rows[0].cells[i], h, bold=True)
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            fill(t.rows[ri + 1].cells[ci], val)

    # 三线：外框上下粗线，表头下细线，无竖线、无内部横线
    top = {"val": "single", "sz": 12, "color": "000000"}
    bot = {"val": "single", "sz": 12, "color": "000000"}
    mid = {"val": "single", "sz": 6, "color": "000000"}
    nil = {"val": "nil"}
    for ci in range(len(headers)):
        _set_cell_border(t.rows[0].cells[ci], top=top, bottom=mid, left=nil, right=nil)
        last = len(rows)
        _set_cell_border(t.rows[last].cells[ci], top=nil, bottom=bot, left=nil, right=nil)
        for ri in range(1, last):
            _set_cell_border(t.rows[ri].cells[ci], top=nil, bottom=nil, left=nil, right=nil)

    if widths:
        for ri in range(len(t.rows)):
            for ci, w in enumerate(widths):
                t.rows[ri].cells[ci].width = Cm(w)
    return t


# =====================================================================
def main():
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin, sec.bottom_margin = Cm(2.54), Cm(2.54)
    sec.left_margin, sec.right_margin = Cm(3.17), Cm(3.17)

    # ---------- 封面 ----------
    for _ in range(3):
        doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_indent(p, 0)
    set_font(p.add_run("《大数据系统开发技术》"), HEI, 26)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_indent(p, 0)
    set_font(p.add_run("课程实践考核设计说明书"), HEI, 26)
    for _ in range(2):
        doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_indent(p, 0)
    set_font(p.add_run("题    目：基于 Spark 的 Boss 直聘求职岗位大数据分析"), SONG, 16)
    for _ in range(7):
        doc.add_paragraph()
    info = [
        ("学    院：", "信息工程学院"),
        ("专    业：", "数据科学与大数据技术"),
        ("年    级：", "2024 级"),
        ("学生姓名：", "　　　　　　　"),
        ("学    号：", "　　　　　　　"),
        ("任课教师：", "韩宇"),
        ("完成日期：", "2027 年 1 月"),
    ]
    for k, v in info:
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.8
        set_indent(p, 0)
        set_font(p.add_run(k + v), SONG, 14)
    doc.add_page_break()

    # ---------- 目录 ----------
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_indent(p, 0)
    set_font(p.add_run("目　　录"), HEI, 16)
    p.paragraph_format.space_after = Pt(12)
    toc = [
        ("1  项目背景", ""), ("2  环境搭建", ""), ("3  数据获取及存储", ""),
        ("4  数据清洗", ""), ("5  数据分析", ""),
        ("    5.1  地区维度分析", ""), ("    5.2  学历维度分析", ""),
        ("    5.3  经验维度分析", ""), ("    5.4  薪资维度分析", ""),
        ("    5.5  技能维度分析", ""), ("    5.6  行业维度分析", ""),
        ("6  数据可视化", ""), ("7  总结", ""), ("参考文献", ""), ("附录  核心程序清单", ""),
    ]
    for item, _ in toc:
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.line_spacing = 1.5
        pf.space_before = pf.space_after = Pt(0)
        set_indent(p, 0)
        sub = item.startswith("    ")
        set_font(p.add_run(item.strip()), SONG, 10.5 if sub else 12, bold=not sub)
    doc.add_page_break()

    # ================= 1 项目背景 =================
    heading(doc, "1  项目背景", 1)
    heading(doc, "1.1  研究背景与意义", 2)
    para(doc, "随着互联网招聘行业的快速发展，网络招聘平台已成为求职者和用人单位对接的主要渠道。"
              "以 Boss 直聘为代表的平台沉淀了大量结构化的岗位信息，涵盖岗位名称、薪资、学历要求、"
              "经验要求、技能标签、企业规模与所属行业等多个维度。这些数据不仅反映了当下就业市场的"
              "人才需求结构，也蕴含着行业分布、技能演进与薪资水平等有价值的信息。然而，单个岗位记录"
              "的信息是有限的，只有在对海量数据进行汇聚、清洗和多维度统计分析之后，才能从整体上把握"
              "计算机类岗位的市场规律，为求职者择业、企业用人以及高校人才培养方向调整提供参考依据。")
    para(doc, "从研究意义上看，计算机类岗位是数字经济发展中最活跃、更新最快的就业方向之一。一方面，"
              "Python、Java、人工智能、大数据等技能标签的出现频次直接折射出技术栈的演进趋势，能够为"
              "高校课程设置与人才培养方案调整提供数据支撑；另一方面，岗位数量与薪资水平的地域差异"
              "反映了产业集聚与人才流动的现实格局，对求职者判断就业城市、规划职业发展路径具有实际"
              "参考价值。因此，对招聘数据进行系统化的采集与多维度分析，兼具学术探察与现实应用的双重意义。")
    para(doc, "Hadoop 分布式文件系统（HDFS）具备高容错、高吞吐的特性，适合海量数据的分布式存储；"
              "Spark 基于内存计算，相比传统的 MapReduce 具有更高的迭代计算效率，其 RDD 与 DataFrame "
              "API 为数据清洗和聚合分析提供了简洁而强大的编程抽象。将二者结合构建大数据分析平台，"
              "能够完整覆盖从数据存储、清洗、分析到结果导出的全流程。本课程实践以 Boss 直聘计算机类"
              "求职岗位数据为对象，综合运用 HDFS 与 Spark 技术，完成一次端到端的大数据分析实战，"
              "既检验学生对大数据处理编程模型的理解与实现能力，也为后续课程学习和相关研究奠定基础。")
    para(doc, "本课题选择 Scala 作为分析程序的开发语言。Scala 运行于 JVM 之上，与 Java 生态无缝兼容，"
              "既是 Spark 框架的原生实现语言，也是其 API 的第一公民。使用 Scala 编写 Spark 程序能够"
              "直接、完整地调用 DataFrame、Dataset 与 SQL 函数库，避免 Python 接口在类型安全与性能上的"
              "额外开销，也更契合本课程对 Spark 编程模型的考查要求。")

    heading(doc, "1.2  项目目标与主要工作", 2)
    para(doc, "本项目拟达成以下目标：一是搭建稳定的 Hadoop 高可用集群与 Spark 计算环境，为后续分析"
              "提供可靠的分布式基础设施；二是通过网络爬虫采集真实的招聘数据，并完成数据的分布式存储；"
              "三是编写 Scala 程序对原始数据进行清洗与规范化处理，保证分析数据的质量；四是从地区、"
              "学历、经验、薪资、技能和行业六个维度开展聚合分析，挖掘数据背后的规律；五是将分析结果"
              "以图表形式可视化呈现，并形成完整的设计说明书。")
    para(doc, "围绕上述目标，项目的主要工作包括：数据采集与预处理、集群环境部署、HDFS 存储方案设计、"
              "Spark 数据清洗程序开发、六维度统计分析程序开发、ECharts 可视化页面设计以及系统测试与"
              "结果分析。各部分之间相互衔接，构成一条完整的大数据处理链路。其中，数据采集环节需要"
              "应对平台反爬机制并保证样本规模；环境搭建环节涉及 Hadoop 高可用配置与 Spark on YARN "
              "集成，是后续一切计算的前提；清洗与分析环节是项目的核心，直接决定结论的可靠性；可视化"
              "环节则将抽象的数据结论转化为直观的图形表达，便于结果的解读与展示。")
    para(doc, "从考查要求来看，本项目对应实践考核方案中的五项能力点：环境搭建（10 分）、数据获取与"
              "预处理（30 分）、数据多维度分析（30 分）、数据可视化（15 分）以及答辩与报告（15 分）。"
              "本说明书按照“背景—环境—获取与存储—清洗—分析—可视化—总结”的结构组织，逐项对应上述"
              "能力点，并在相应章节辅以集群运行截图与程序输出，以佐证系统的真实运行情况。")

    heading(doc, "1.3  技术路线", 2)
    para(doc, "项目整体遵循“采集—存储—清洗—分析—可视化”的技术路线：首先利用 Python 爬虫采集数据并"
              "落地为 CSV 文件，其次上传至 HDFS 进行分布式存储，然后使用 Scala 编写的 Spark 程序完成"
              "数据清洗和多维度分析并将结果写回 HDFS，最后将结果数据导出为 JSON 供前端 ECharts 页面"
              "渲染。整个过程在三节点 Linux 集群上完成，具体技术栈如表 1-1 所示。")
    caption(doc, "表 1-1  系统主要技术栈")
    three_line_table(doc,
        ["技术组件", "版本", "在系统中的作用"],
        [
            ["Linux", "CentOS 7", "三节点集群操作系统"],
            ["Hadoop", "3.3.4", "HDFS 分布式存储与 YARN 资源调度"],
            ["Spark", "3.3.1（Scala 2.12.15）", "分布式计算引擎"],
            ["ZooKeeper", "3.x", "HDFS HA 自动故障转移"],
            ["JDK", "1.8", "Java / Scala 运行环境"],
            ["Python", "3.12", "数据采集与初步处理"],
            ["ECharts", "5.5.0", "分析结果可视化"],
        ], widths=[3.2, 4.2, 8.0])
    para(doc, "为直观呈现系统的整体结构与数据流转过程，图 1-1 给出了本项目的总体框架。系统自下而上"
              "分为五个层次：数据采集层负责从招聘平台接口爬取原始岗位数据；数据预处理层对原始数据进行"
              "结构化解析；分布式存储与计算层完成数据上云、源码编译与 Spark 集群计算；结果存储层将各"
              "维度分析结果持久化到 HDFS；可视化展示层则将结果渲染为交互式图表并形成设计说明书。各层"
              "之间通过标准数据格式衔接，构成一条完整、可追溯的大数据处理流水线。")
    add_figure(doc, "framework.png", "图 1-1  系统总体框架与数据流程图", width_cm=15.5)

    # ================= 2 环境搭建 =================
    doc.add_page_break()
    heading(doc, "2  环境搭建", 1)
    heading(doc, "2.1  集群拓扑与节点规划", 2)
    para(doc, "系统采用三节点虚拟机集群，节点间通过内网互联并配置 SSH 免密登录。集群启用 HDFS 高可用"
              "（High Availability）架构，配置两个 NameNode 互为主备，借助 ZooKeeper 集群实现 Active "
              "节点的自动故障转移，从而避免单点故障导致存储服务不可用。YARN 负责集群资源管理与任务"
              "调度，Spark 应用以 YARN Cluster 模式提交。各节点的角色分配如表 2-1 所示。")
    caption(doc, "表 2-1  集群节点与角色分配")
    three_line_table(doc,
        ["主机名", "IP 地址", "主要角色", "内存"],
        [
            ["hadoop102", "192.168.10.102", "ResourceManager、ZooKeeper、DataNode", "4 GB"],
            ["hadoop103", "192.168.10.103", "NameNode（Active）、NodeManager、ZooKeeper", "4 GB"],
            ["hadoop104", "192.168.10.104", "NameNode（Standby）、NodeManager、ZooKeeper", "4 GB"],
        ], widths=[2.8, 3.4, 7.4, 2.0])

    heading(doc, "2.2  软件安装与配置", 2)
    para(doc, "三台虚拟机统一安装 CentOS 7 操作系统与 JDK 1.8，并配置 JAVA_HOME、HADOOP_HOME 等环境"
              "变量。Hadoop 3.3.4 部署于 /opt/module/hadoop-3.3.4 目录，Spark 3.3.1 部署于 /opt/module/spark "
              "目录。为保证 Spark 与 Hadoop 协同工作，需在 spark-env.sh 中指定 JAVA_HOME 与 HADOOP_CONF_DIR，"
              "并通过 spark-defaults.conf 配置 spark.yarn.jars 指向 HDFS 上的 Spark jar 包，避免每次提交任务"
              "重复上传依赖。")
    para(doc, "在正式启动集群之前，首先需要配置节点间的 SSH 免密登录。Hadoop 的各启动脚本会通过 SSH "
              "远程登录到其他节点拉起进程，若每次登录都要求输入密码，集群将无法自动启动。配置方法是在 "
              "hadoop102 上生成 RSA 密钥对，将公钥追加到本机及 hadoop103、hadoop104 的 authorized_keys "
              "文件中，并通过 ssh hadoop@hadoop103 hostname 等命令验证——若能直接输出主机名而不提示密码，"
              "则说明免密登录配置成功。")
    para(doc, "HDFS 高可用配置的核心是对 hdfs-site.xml 与 core-site.xml 的设置：在 hdfs-site.xml 中声明 "
              "nameservice 逻辑名称 mycluster 及其下两个 NameNode 的 RPC 与 HTTP 地址，配置 "
              "dfs.ha.automatic-failover.enabled 为 true 并指定 ZooKeeper 集群地址；在 core-site.xml 中将 "
              "fs.defaultFS 设置为 hdfs://mycluster。完成配置后依次启动 JournalNode、格式化 NameNode、"
              "启动 ZooKeeper 集群与 DFSZKFailoverController，最终通过 hdfs haadmin -getAllServiceState "
              "命令验证主备状态。其中 JournalNode 负责在两个 NameNode 之间共享编辑日志，保证主备节点的"
              "元数据一致；DFSZKFailoverController 则借助 ZooKeeper 的临时节点机制监控 NameNode 健康状态，"
              "在 Active 节点故障时自动完成主备切换。")
    para(doc, "YARN 方面，在 hadoop102 上配置 yarn.resourcemanager.hostname 并启动 ResourceManager，"
              "三个节点均启动 NodeManager 作为计算节点。为使 Spark 能够正确读取 Hadoop 配置与依赖，"
              "spark-env.sh 中设置了 HADOOP_CONF_DIR 指向 Hadoop 配置目录，并通过 SPARK_DIST_CLASSPATH "
              "引入 Hadoop 类路径。经过上述配置，Spark 应用即可通过 spark-submit 提交到 YARN 集群执行。")

    heading(doc, "2.3  集群启动与验证", 2)
    para(doc, "集群的启动顺序为：先启动 ZooKeeper 集群，再启动 HDFS，最后启动 YARN。服务启动完成后，"
              "通过以下命令验证各组件运行状态：")
    code_block(doc, [
        "# 查看 HDFS 主备状态",
        "hdfs haadmin -getServiceState nn1",
        "hdfs haadmin -getServiceState nn2",
        "# 实际输出：nn1（hadoop102）为 standby，nn2（hadoop103）为 active",
        "",
        "# 查看各节点 Java 进程",
        "jps",
        "",
        "# 访问 Web 监控界面",
        "http://hadoop103:9870    # HDFS NameNode",
        "http://hadoop102:8088    # YARN ResourceManager",
    ])
    para(doc, "集群启动完成后，在 hadoop102 上执行 jps 命令逐项核对进程，如图 2-1 所示。可以看到 "
              "NameNode、DataNode、ResourceManager、NodeManager、JournalNode、DFSZKFailoverController "
              "与 QuorumPeerMain 进程均已正常启动，说明 HDFS、YARN 与 ZooKeeper 三大组件运行就绪。")
    add_shot(doc, "shot01_jps_cluster.png", "图 2-1  集群进程启动验证（jps 输出）")

    para(doc, "随后通过 hdfs haadmin 命令验证 NameNode 主备状态，并查看已上传到 HDFS 的原始数据文件，"
              "结果如图 2-2 所示。其中 nn2（hadoop103）处于 active 状态、nn1（hadoop102）处于 standby "
              "状态，主备切换机制正常；清洗前后的两份数据文件均已成功存储于 /user/hadoop/boss/data/ 目录。")
    add_shot(doc, "shot02_hdfs_data.png", "图 2-2  HDFS 高可用状态与数据文件验证")

    para(doc, "集群核心配置文件的关键参数如图 2-3 所示。core-site.xml 中将 fs.defaultFS 设为 "
              "hdfs://mycluster，hdfs-site.xml 定义了 mycluster 命名空间及 nn1、nn2 两个 NameNode 的 "
              "RPC 地址与故障转移代理，yarn-site.xml 指定 ResourceManager 位于 hadoop102，spark-env.sh "
              "则配置了 JAVA_HOME、HADOOP_CONF_DIR 与 Spark 运行时类路径。")
    add_shot(doc, "shot03_hadoop_config.png", "图 2-3  集群核心配置参数（core-site / hdfs-site / yarn-site / spark-env）")

    para(doc, "最后通过浏览器访问 YARN ResourceManager 的 Web 监控界面（http://hadoop102:8088），"
              "集群节点与资源调度状态如图 2-4 所示，界面显示各节点在线、调度器工作正常。")
    add_shot(doc, "shot04_yarn_web.png", "图 2-4  YARN ResourceManager 集群监控界面（8088 端口）")

    para(doc, "综上，两个 NameNode 主备状态正常，三个 DataNode 均在线，YARN 资源管理器和节点管理器"
              "运行稳定，说明分布式环境搭建成功，具备开展后续数据存储与计算的条件。")

    # ================= 3 数据获取及存储 =================
    doc.add_page_break()
    heading(doc, "3  数据获取及存储", 1)
    heading(doc, "3.1  数据来源与采集方法", 2)
    para(doc, "原始数据来自 Boss 直聘平台的计算机类求职岗位。采集程序基于 DrissionPage 实现，利用其"
              "接口监听（listen）功能捕获岗位列表接口返回的数据包，相比直接解析页面 DOM，接口监听方式"
              "获取的数据结构规整、字段完整且不易受页面改版影响。程序以“关键词 × 城市”为组合进行轮询"
              "采集，关键词覆盖大数据开发、Java 开发、Python 开发、算法工程师、前端开发、测试开发、"
              "运维工程师等 29 个计算机相关方向，城市覆盖北京、上海、广州、深圳、杭州等 24 个主要城市。")
    para(doc, "接口监听的具体实现是：初始化 ChromiumPage 浏览器对象后，先调用 listen.start('joblist') "
              "注册对岗位列表接口的监听，再访问目标检索页面；浏览器在加载页面时会自动发出岗位查询请求，"
              "监听器捕获该请求的响应包后，从响应 JSON 的 zpData.jobList 节点提取岗位数组。每条记录读取"
              "岗位名称、品牌名称、公司规模、所属行业、学历与经验要求、技能标签、福利标签、薪资描述、"
              "城市区县与经纬度等字段。相较于逐页解析 DOM，接口方式直接获得结构化 JSON，字段完整且不受"
              "页面样式调整影响。")
    para(doc, "在采集策略上，程序以岗位唯一标识 jobId 进行去重，避免同一岗位在不同关键词下被重复记录；"
              "同时设置了随机延时、连续无新数据自动轮换查询以及命中风控后的冷却休眠机制，以提升采集的"
              "稳定性。由于单个关键词在单一城市的岗位数量有限，程序采用“29 个关键词 × 24 个城市”的"
              "组合轮询方式扩大样本规模，并对采集结果增量写盘，确保中途异常退出时已采数据不丢失。最终"
              "采集得到有效岗位记录 20004 条，覆盖 24 个城市、157 个行业领域，数据规模满足课程实践对"
              "大数据分析的要求。")

    heading(doc, "3.2  数据字段设计", 2)
    para(doc, "采集的原始字段共 17 个，经清洗解析后扩展为 27 个字段。原始字段包括岗位名称、公司、规模、"
              "公司领域、学历要求、经验要求、技能需求、福利待遇、薪资、市、区、商圈、经纬度、岗位 ID、"
              "关键词和采集时间等，其中技能需求与福利待遇为以“|”分隔的多值标签字符串，薪资为形如"
              "“15-25K·13薪”的描述文本。由于原始薪资、学历、经验均以文本形式存储，无法直接参与数值"
              "计算，因此清洗阶段派生出 10 个结构化字段：月薪下限、月薪上限、月薪中位数、薪资月数、"
              "计薪方式、学历等级、经验下限、经验上限、技能数量与福利数量。其中月薪中位数是后续所有"
              "薪资相关分析的核心字段。主要字段的含义如表 3-1 所示。")
    caption(doc, "表 3-1  主要数据字段说明")
    three_line_table(doc,
        ["字段名", "类型", "含义说明"],
        [
            ["岗位名称", "String", "招聘岗位的标题"],
            ["公司 / 规模 / 公司领域", "String", "企业名称、人员规模与所属行业"],
            ["学历要求 / 经验要求", "String", "岗位对学历和工作年限的要求"],
            ["技能需求 / 福利待遇", "String", "技能与福利标签，多个标签以“|”分隔"],
            ["薪资", "String", "薪资描述文本，如“15-25K·13薪”"],
            ["市 / 区 / 商圈", "String", "岗位所在地理位置"],
            ["经度 / 纬度", "Double", "岗位位置的 GPS 坐标"],
            ["月薪下限 / 上限 / 中位数", "Double", "由薪资文本解析得到的数值"],
            ["学历等级", "Double", "学历映射等级，1（初中及以下）至 7（博士）"],
            ["岗位ID", "String", "岗位唯一标识，用于去重"],
        ], widths=[4.4, 2.4, 8.6])

    heading(doc, "3.3  HDFS 存储设计", 2)
    para(doc, "考虑到数据的原始性与分析结果的分离，HDFS 目录按原始数据、清洗结果和分析结果分层组织。"
              "原始数据与清洗后数据存放于 /user/hadoop/boss/data/ 目录，Spark 各维度分析结果存放于 "
              "/user/hadoop/boss/output/ 目录下对应的子目录中，图表数据以 JSON 格式单独存放。合理的目录"
              "规划便于数据追溯与结果复用，具体路径设计如表 3-2 所示。")
    caption(doc, "表 3-2  HDFS 目录规划")
    three_line_table(doc,
        ["HDFS 路径", "存放内容", "格式"],
        [
            ["/user/hadoop/boss/data/", "原始及清洗后岗位数据", "CSV"],
            ["/user/hadoop/boss/output/cleaned/", "Spark 清洗后的规范数据", "CSV"],
            ["/user/hadoop/boss/output/region_stats/", "地区维度分析结果", "CSV"],
            ["/user/hadoop/boss/output/edu_stats/", "学历维度分析结果", "CSV"],
            ["/user/hadoop/boss/output/exp_stats/", "经验维度分析结果", "CSV"],
            ["/user/hadoop/boss/output/skill_stats/", "技能维度分析结果", "CSV"],
            ["/user/hadoop/boss/output/industry_stats/", "行业维度分析结果", "CSV"],
            ["/user/hadoop/boss/output/salary_stats/", "薪资维度分析结果", "CSV"],
            ["/user/hadoop/boss/output/chart_*.json", "可视化图表数据", "JSON"],
        ], widths=[7.6, 6.0, 2.0])
    para(doc, "数据采集完成后，通过 scp 命令将本地 CSV 文件上传至 hadoop102 节点，再使用 hdfs dfs -put "
              "命令写入 HDFS。可通过 hdfs dfs -ls 与 hdfs dfs -count 命令核对文件是否完整上传。")

    # ================= 4 数据清洗 =================
    doc.add_page_break()
    heading(doc, "4  数据清洗", 1)
    heading(doc, "4.1  数据质量问题分析", 2)
    para(doc, "网络爬虫采集的数据不可避免地存在噪声与不规范之处，若直接用于分析将导致统计结果失真，"
              "因此清洗是保证结论可靠性的必要环节。对原始 20004 条记录的初步统计显示：数据整体质量"
              "较高，未发现整行重复记录和重复的岗位 ID；但部分字段存在缺失，其中经验要求缺失 930 条、"
              "技能需求缺失 7150 条、福利待遇缺失 3348 条、区与商圈各缺失约 2500 条、经纬度缺失 5 条、"
              "薪资缺失 15 条。技能需求字段的高缺失率主要源于部分岗位未在标题中标注技能标签，这类缺失"
              "在技能分析中通过过滤空值妥善处理，不影响其他维度的统计。")
    para(doc, "除缺失值外，数据不规范还体现在字段类型上。薪资字段以文本形式存储，包含“K”“·13薪”"
              "等字符，如“15-25K·13薪”表示月薪 1.5 万至 2.5 万、按 13 薪发放；经验字段同样为文本，"
              "如“1-3年”“3-5年”“经验不限”等。这些非结构化文本无法直接参与数值聚合，必须通过正则"
              "表达式提取其中的数值区间并转换为结构化字段，才能计算平均月薪、中位月薪以及经验年限均值"
              "等指标。此外，月薪中位数还可能存在极端异常值（如录入错误导致的超大数值），需要设定合理"
              "阈值加以修正。")

    heading(doc, "4.2  清洗流程与实现", 2)
    para(doc, "数据清洗基于 Spark DataFrame API 实现，主要包括去重、缺失值处理、异常值修正和字段解析"
              "四类操作。去重环节调用 dropDuplicates() 移除整行重复记录；缺失值处理将学历、经验、薪资"
              "等字段的空值统一填充为“未知”，技能与福利标签的空值填充为空字符串；异常值修正将月薪"
              "中位数小于 0 或大于 500000 的记录判定为异常并置空；字段解析则通过正则表达式从薪资文本"
              "中提取月薪下限、上限与薪资月数，进而计算月薪中位数，同时将学历要求映射为 1 至 7 的等级"
              "数值，将经验要求解析为经验上下限。核心清洗逻辑如下列代码所示。")
    code_block(doc, [
        "val cleaned = raw.dropDuplicates()",
        "  .withColumn(\"学历要求\", coalesce(nullif(col(\"学历要求\"), \"\"), lit(\"未知\")))",
        "  .withColumn(\"经验要求\", coalesce(nullif(col(\"经验要求\"), \"\"), lit(\"未知\")))",
        "  .withColumn(\"技能需求\", coalesce(col(\"技能需求\"), lit(\"\")))",
        "  .withColumn(\"月薪中位数\",",
        "     when(col(\"月薪中位数\") < 0 || col(\"月薪中位数\") > 500000, lit(null))",
        "       .otherwise(col(\"月薪中位数\")))",
        "cleaned.write.mode(\"overwrite\").option(\"header\", \"true\").csv(cleanPath)",
    ])
    para(doc, "以薪资字段为例，解析逻辑先用正则匹配“数字K-数字K”形式提取月薪下限与上限，再识别“·N薪”"
              "后缀得到薪资月数，最后取上下限均值作为月薪中位数。对于“经验不限”“应届生”等无明确年限"
              "的描述，经验上下限置空，在经验分析中单独归类。学历字段则按由低到高的顺序映射为等级数值："
              "初中及以下=1、高中=2、中专/中技=3、大专=4、本科=5、硕士=6、博士=7，从而使学历成为可比较"
              "的有序变量。")
    para(doc, "清洗前后的字段由 17 个扩展为 27 个，新增字段均为结构化数值，可直接用于后续的分组聚合"
              "与统计分析。清洗结果以 CSV 格式写回 HDFS 的 cleaned 目录，作为各维度分析的统一数据源。"
              "这种“一次清洗、多处复用”的设计避免了在每个分析任务中重复处理原始数据，既提升了作业"
              "执行效率，也保证了六个维度分析所依据的数据口径完全一致。")

    heading(doc, "4.3  清洗效果", 2)
    para(doc, "经过清洗，20004 条记录全部保留，数据完整性与一致性得到提升。薪资、经验等文本字段被"
              "成功转换为数值型字段，缺失值得到规范化标记，异常薪资被有效识别。清洗后的数据能够准确"
              "支撑地区、学历、经验、薪资、技能和行业六个维度的统计分析，为结果的可靠性提供了保障。")
    para(doc, "上述清洗逻辑随 Spark 作业一同提交到 YARN 集群执行。作业读取 HDFS 数据与清洗阶段的真实"
              "运行输出如图 4-1 所示：程序从 boss_clean_upload.csv 读入 20004 条、29 列记录，清洗后记录数"
              "保持不变，并将规范数据写回 output/cleaned 目录，随后进入六维度分析环节。")
    add_shot(doc, "shot05_spark_clean_output.png", "图 4-1  Spark 作业数据读取与清洗阶段运行输出")

    # ================= 5 数据分析 =================
    doc.add_page_break()
    heading(doc, "5  数据分析", 1)
    para(doc, "在完成数据清洗的基础上，本项目利用 Spark SQL 的 DataFrame API 从六个维度对岗位数据"
              "开展聚合分析。程序源码经 scala-compiler 编译打包为 boss-analysis.jar 后，通过 spark-submit "
              "以 YARN client 模式提交到集群，配置 3 个 Executor、每个 1 GB 内存与 1 核，编译与提交过程"
              "如图 5-0 所示。各维度分析结果均以 CSV 文件写回 HDFS，同时导出为 JSON 供可视化使用。")
    add_shot(doc, "shot04_yarn_web.png", "图 5-0  Scala 源码编译与 Spark 作业提交")
    para(doc, "各维度分析在集群上依次执行，Spark 通过 DataFrame.show() 打印的中间结果可直接佐证分析"
              "过程。以地区分析为例，程序输出的岗位数量与薪资统计表如图 5-0-1 所示，与后文表 5-1 的"
              "整理结果完全对应。")
    add_shot(doc, "shot06_spark_analysis_console.png", "图 5-0-1  地区维度分析的 Spark 控制台输出（节选）")

    heading(doc, "5.1  地区维度分析", 2)
    para(doc, "按“市”字段分组，统计各城市的岗位数量、平均月薪、最低与最高月薪、中位月薪以及 P90 月薪。"
              "其中平均、最低与最高月薪分别取该城市全部有效月薪中位数的均值与真实极值，中位月薪与 P90 "
              "月薪则由月薪序列排序后按线性插值分位数计算，避免将平均值误当作极值。统计结果显示，岗位"
              "数量排名前三的城市为天津（1270 条）、西安（1232 条）和杭州（1143 条）；而从薪资水平看，"
              "北京的平均月薪中位数最高，达到 24160 元，深圳为 19940 元，杭州为 19486 元，明显高于其他"
              "城市。这表明一线城市虽然岗位数量并非最多，但岗位薪资水平具有显著优势。各城市岗位数量与"
              "平均月薪的对比如图 5-1 所示。")
    add_figure(doc, "fig1_region.png", "图 5-1  各城市岗位数量与平均月薪对比（岗位数 Top12）")
    caption(doc, "表 5-1  主要城市岗位数量与薪资统计（节选）")
    three_line_table(doc,
        ["城市", "岗位数", "平均月薪（元）", "中位月薪（元）", "P90 月薪（元）"],
        [
            ["天津", "1270", "11391", "9500", "20500"],
            ["西安", "1232", "13150", "10500", "22500"],
            ["杭州", "1143", "19486", "15500", "37500"],
            ["深圳", "1032", "19940", "17500", "32500"],
            ["北京", "749", "24160", "20000", "50000"],
            ["上海", "748", "22338", "17500", "45000"],
        ], widths=[3.0, 2.6, 3.6, 3.4, 3.4])

    heading(doc, "5.2  学历维度分析", 2)
    para(doc, "按“学历要求”与“学历等级”分组，统计各学历层次的岗位数量与薪资水平。学历等级按初中及"
              "以下=1、高中=2、中专/中技=3、大专=4、本科=5、硕士=6、博士=7 进行映射，便于体现学历层次"
              "的递增关系。统计结果表明，本科是计算机类岗位的主体要求，岗位数达 12147 条，占比约 60.7%；"
              "大专学历岗位 5265 条，位列第二。从薪资角度看，学历与薪资呈明显的正相关关系：本科平均月薪"
              "16446 元，硕士达到 22131 元，博士更是高达 36182 元，说明高学历人才在薪资谈判中占据明显"
              "优势。各学历层次岗位数量与平均月薪对比如图 5-2 所示。")
    add_figure(doc, "fig2_education.png", "图 5-2  不同学历要求的岗位数量与平均月薪对比")
    caption(doc, "表 5-2  各学历层次岗位统计")
    three_line_table(doc,
        ["学历要求", "岗位数", "平均月薪（元）", "中位月薪（元）"],
        [
            ["博士", "116", "36182", "32500"],
            ["硕士", "646", "22131", "19000"],
            ["本科", "12147", "16446", "12500"],
            ["大专", "5265", "10471", "9000"],
            ["学历不限", "1246", "10871", "8000"],
            ["中专/中技", "289", "8320", "7000"],
        ], widths=[3.6, 3.0, 4.2, 4.2])

    heading(doc, "5.3  经验维度分析", 2)
    para(doc, "按“经验要求”分组，统计各经验档次的岗位数量与薪资水平，并结合解析得到的经验年限均值"
              "分析经验与薪资之间的关系。统计显示，3-5 年经验要求的岗位数量最多，达 6232 条；其次是"
              "1-3 年经验，为 4777 条；经验不限的岗位有 3385 条。薪资方面，经验与薪资同样呈现正相关："
              "1-3 年经验的平均月薪为 11600 元，3-5 年为 15792 元，5-10 年上升到 20492 元，10 年以上"
              "则达到 32728 元、中位月薪 23000 元。这说明随着工作经验的积累，岗位的薪资回报显著提升，"
              "经验是决定计算机类岗位薪资的重要因素之一。各经验档次岗位数量与中位月薪对比如图 5-3 所示。")
    add_figure(doc, "fig3_experience.png", "图 5-3  不同经验要求的岗位数量与中位月薪对比")
    caption(doc, "表 5-3  各经验档次岗位统计")
    three_line_table(doc,
        ["经验要求", "岗位数", "平均月薪（元）", "中位月薪（元）"],
        [
            ["经验不限", "3385", "13166", "8500"],
            ["1-3年", "4777", "11600", "9500"],
            ["3-5年", "6232", "15792", "12500"],
            ["5-10年", "3173", "20492", "17500"],
            ["10年以上", "243", "32728", "23000"],
        ], widths=[3.6, 3.0, 4.2, 4.2])
    para(doc, "学历与经验两个维度的 Spark 控制台输出如图 5-3-1 所示，表中数值与表 5-2、表 5-3 完全"
              "对应，其中本科岗位 12147 条、3-5 年经验岗位 6232 条，均为各自维度中数量最多的类别。")
    add_shot(doc, "shot11_edu_exp_console.png", "图 5-3-1  学历与经验维度分析的 Spark 控制台输出（节选）")

    heading(doc, "5.4  薪资维度分析", 2)
    para(doc, "将月薪中位数划分为 5k 及以下、5-10k、10-15k、15-20k、20-30k、30-50k、50k 以上和未知"
              "共 8 个区间，通过 CASE WHEN 表达式实现分箱并统计各区间岗位数量。统计结果表明，5-10k "
              "区间的岗位最多，达 6840 条；10-15k 区间为 5086 条；15-20k 和 20-30k 区间分别为 2768 条"
              "和 2521 条。薪资在 30k 以上的高薪岗位合计 1164 条，其中 50k 以上岗位 298 条。整体来看，"
              "计算机类岗位薪资主要集中在 5-20k 区间，占比超过七成，同时存在一定比例的高薪岗位，薪资"
              "分布呈现出明显的右偏特征。薪资区间分布如图 5-4 所示。")
    add_figure(doc, "fig4_salary.png", "图 5-4  岗位月薪区间分布")
    caption(doc, "表 5-4  各薪资区间岗位数量")
    three_line_table(doc,
        ["薪资区间", "岗位数", "平均月薪（元）"],
        [
            ["5k及以下", "1554", "3893"],
            ["5-10k", "6840", "7865"],
            ["10-15k", "5086", "12158"],
            ["15-20k", "2768", "17705"],
            ["20-30k", "2521", "25116"],
            ["30-50k", "866", "39390"],
            ["50k以上", "298", "75360"],
        ], widths=[4.4, 4.0, 6.0])

    heading(doc, "5.5  技能维度分析", 2)
    para(doc, "将“技能需求”字段中以“|”分隔的技能标签通过 split 与 explode 操作展开为多行，再按技能"
              "名称分组统计出现次数、平均月薪与占比。结果显示，Java 以 2696 次出现位居首位，占比 13.48%；"
              "Python 出现 2597 次，占比 12.98%，紧随其后。MySQL、Spring、C/C++ 等传统开发与数据库技能"
              "同样保持较高需求。值得注意的是，深度学习、机器学习、大模型算法等人工智能相关技能虽然"
              "出现频次相对较低，但其对应的平均月薪普遍在 19000 元以上，显著高于常规开发技能，反映出"
              "AI 方向岗位的高附加值特征。需求频次最高的技能如图 5-5 所示。")
    add_figure(doc, "fig6_skill.png", "图 5-5  需求频次最高的十五项技能")
    caption(doc, "表 5-5  热门技能需求统计（节选）")
    three_line_table(doc,
        ["技能", "出现次数", "平均月薪（元）", "占比（%）"],
        [
            ["Java", "2696", "14635", "13.48"],
            ["Python", "2597", "17155", "12.98"],
            ["MySQL", "1617", "13424", "8.08"],
            ["Spring", "1030", "13556", "5.15"],
            ["C/C++", "897", "20550", "4.48"],
            ["深度学习", "777", "19750", "3.88"],
            ["机器学习", "717", "20355", "3.58"],
            ["大模型算法", "650", "21236", "3.25"],
        ], widths=[4.0, 3.2, 4.2, 3.0])

    heading(doc, "5.6  行业维度分析", 2)
    para(doc, "按“公司领域”字段分组，统计各行业的岗位数量、平均月薪、中位月薪以及去重公司数。统计"
              "显示，计算机软件行业岗位数最多，达 3583 条，涉及 1960 家企业；互联网行业次之，为 3080 "
              "条，涉及 2011 家企业。人工智能、电子商务、游戏等行业也提供了大量岗位。从薪资水平看，"
              "半导体/芯片（20180 元）、人工智能（17536 元）、智能硬件（17717 元）以及汽车研发/制造"
              "（22758 元）等行业平均月薪较高，体现出技术密集型行业的薪资优势。岗位数量最多的十个行业"
              "如图 5-6 所示。")
    add_figure(doc, "fig5_industry.png", "图 5-6  岗位数量最多的十个行业领域")
    caption(doc, "表 5-6  主要行业岗位统计（节选）")
    three_line_table(doc,
        ["公司领域", "岗位数", "平均月薪（元）", "公司数量"],
        [
            ["计算机软件", "3583", "13399", "1960"],
            ["互联网", "3080", "16754", "2011"],
            ["人工智能", "901", "17536", "691"],
            ["电子商务", "832", "14431", "670"],
            ["游戏", "639", "13199", "527"],
            ["半导体/芯片", "431", "20180", "336"],
            ["大数据", "245", "13199", "181"],
        ], widths=[4.4, 3.0, 4.0, 3.0])

    para(doc, "六个维度的分析完成后，程序在控制台打印汇总报告，将关键结论集中呈现，如图 5-7 所示。"
              "报告显示数据总量 20004 条、覆盖 24 个城市、去重技能 11692 项、涉及 157 个行业领域，"
              "并分别列出各维度排名靠前的类别，与前文的图表分析结论一致。")
    add_shot(doc, "shot15_summary_report.png", "图 5-7  Spark 作业汇总报告运行输出")
    para(doc, "全部分析结果与可视化数据最终以 CSV 和 JSON 文件形式写回 HDFS 的 output 目录，如图 5-8 "
              "所示。目录中既包含六个维度的统计结果子目录，也包含 chart_*.json 图表数据与 summary_"
              "report.txt 汇总文件，且生成了 _SUCCESS 标识文件，标志作业成功完成。")
    add_shot(doc, "shot16_hdfs_output.png", "图 5-8  分析结果写回 HDFS 目录")
    para(doc, "作业在 YARN 上的运行状态如图 5-9 所示。在 ResourceManager 的 All Applications 界面可以"
              "查看应用 ID、提交用户、应用名称（Boss Job Big Data Analysis）、应用类型（SPARK）以及"
              "起止时间等信息，应用最终状态为 FINISHED，表明作业在集群上成功运行完毕。")
    add_shot(doc, "shot04_yarn_web.png", "图 5-9  YARN 应用列表中的 Spark 作业运行记录")

    # ================= 6 数据可视化 =================
    doc.add_page_break()
    heading(doc, "6  数据可视化", 1)
    heading(doc, "6.1  可视化方案设计", 2)
    para(doc, "数据可视化是分析结果的直观呈现环节，其目标是把抽象的统计数值转化为易于理解的图形，"
              "使读者能够快速把握数据分布、对比差异并发现趋势。本项目采用 ECharts 5.5.0 作为可视化"
              "工具。ECharts 是一款基于 JavaScript 的开源图表库，支持柱状图、折线图、饼图、散点图、"
              "词云等多种图表类型，具备配置灵活、交互性强、渲染效率高的特点。本项目将 ECharts 库文件"
              "下载至本地 lib 目录，页面无需联网即可运行，适合课程实践中离线展示分析结果。")
    para(doc, "图表类型的选择遵循“形式服务于内容”的原则，根据不同分析维度的特点分别选用：地区维度"
              "采用柱状图与折线图组合的双轴图，柱状图表示岗位数量、折线图表示平均月薪，便于对比数量"
              "与薪资的关系；学历与薪资维度采用柱状图展示分布；经验维度采用柱线混合图体现趋势；行业"
              "与技能维度由于类别较多，采用水平条形图以便完整展示排名；薪资维度采用分色柱状图突出不同"
              "区间。各维度与图表类型的对应关系如表 6-1 所示。")
    caption(doc, "表 6-1  分析维度与可视化图表对应关系")
    three_line_table(doc,
        ["分析维度", "图表类型", "设计意图"],
        [
            ["地区", "双轴柱线混合图", "柱表示岗位数，线表示平均月薪"],
            ["学历", "环形饼图", "展示各学历层次岗位占比"],
            ["经验", "双轴柱线混合图", "展示经验与薪资的变化趋势"],
            ["薪资", "分色柱状图", "突出不同薪资区间的分布"],
            ["技能", "水平条形图", "展示需求频次 Top15 技能"],
            ["行业", "水平条形图", "展示岗位数 Top10 行业"],
        ], widths=[3.0, 4.2, 8.2])

    heading(doc, "6.2  结果导出与页面实现", 2)
    para(doc, "Spark 程序将各维度分析结果导出为 JSON 数组格式，通过 saveAsTextFile 写回 HDFS，"
              "再下载到 Windows 本地的 output 目录。可视化页面不再把数据写死在脚本中，而是在运行时"
              "通过 fetch 接口动态读取 output 目录下的 chart_*.json 文件，经字段映射后调用 ECharts 的 "
              "setOption 接口绑定至对应图表。页面支持鼠标悬停查看详细数值、图例切换以及自适应缩放，"
              "能够清晰呈现数据背后的规律与趋势。第 5 章中各插图即为依据分析结果渲染的典型图表，"
              "从实际效果看，图表能够准确反映各维度的统计结论，达到了可视化的预期目标。")
    para(doc, "需要特别说明的是数据的自动刷新机制。由于浏览器在 file 协议下出于安全策略禁止脚本读取"
              "本地文件，页面需通过本地 HTTP 服务以 http 方式访问：双击 start_visualization.bat 即可"
              "一键启动端口为 8765 的服务并自动打开浏览器。页面默认每 10 秒轮询一次 JSON 文件（间隔"
              "可切换为 5 秒、30 秒或手动触发），仅当数据内容发生变化时才重新绘制图表，并在页面顶部"
              "显示连接状态与更新时间。这样，每当 Spark 作业产出新的分析结果并覆盖 output 目录中的 "
              "JSON 文件后，页面即可自动呈现最新数据，无需修改 HTML 代码，实现了分析结果与可视化"
              "展示之间的准实时同步。")
    para(doc, "可视化页面的整体实现效果如图 6-1 所示。页面顶部以数据卡片展示岗位总数、覆盖城市数、"
              "去重技能数与行业领域数四项核心指标，右上角为状态指示、更新时间、立即刷新按钮与轮询"
              "间隔选择；下方按维度分区展示各图表。用户将鼠标悬停在柱形或折线节点上即可查看精确数值，"
              "通过图例可以切换显示或隐藏对应系列，实现了分析结果的直观、交互式呈现。")
    add_shot(doc, "shot17_visualization.png", "图 6-1  动态可视化看板整体渲染效果")
    para(doc, "说明：图 6-1 为通过本地 HTTP 服务访问 visualization.html 的实际渲染截图。六个图表均由"
              "页面运行时动态读取 chart_*.json 生成，顶部数据卡片显示岗位总数 20004、覆盖城市 24、"
              "去重技能 11692、行业领域 157，与 Spark 作业导出的汇总报告完全一致；页面右上角可见"
              "“数据已是最新”的状态提示与更新时间，体现了自动刷新机制的工作效果。")

    heading(doc, "6.3  常见问题与解决办法", 2)
    para(doc, "在系统搭建与调试过程中，遇到了若干典型问题。这些问题既涉及 Hadoop 高可用集群的运行"
              "机制，也涉及 Spark SQL 对中文列名的处理细节。将这些问题的成因与解决办法加以总结，"
              "有助于加深对相关技术的理解，也为后续复现实验提供参考。主要问题及处理办法如表 6-2 所示。")
    caption(doc, "表 6-2  开发与调试中的常见问题及解决办法")
    three_line_table(doc,
        ["问题现象", "原因分析", "解决办法"],
        [
            ["两个 NameNode 均为 standby", "ZooKeeper 未在线或集群状态异常",
             "检查三节点 ZK 状态，必要时重启 ZooKeeper 与 HDFS"],
            ["编译报 object hadoop 不存在", "编译 classpath 缺少 Hadoop client jar",
             "在 classpath 中加入 hadoop-common 与 hadoop-hdfs-client 包"],
            ["运行报 Hive classes not found", "Spark 尝试加载 Hive 相关类",
             "移除 enableHiveSupport()，使用不含 Hive 支持的程序版本"],
            ["Output directory already exists", "HDFS 输出目录已存在",
             "程序启动时自动删除旧目录，或手动 hdfs dfs -rm -r"],
            ["中文列名在 expr() 中报错", "Spark SQL 中中文列名需反引号包裹",
             "将 expr 内的列名写作 `月薪中位数` 形式"],
            ["YARN 作业长时间处于 ACCEPTED", "集群资源不足或配置异常",
             "用 yarn node -list 查看资源，检查各节点 NodeManager"],
            ["浏览器图表空白", "ECharts CDN 未加载或数据未更新",
             "确认网络可访问 CDN，或改用本地 echarts.min.js"],
        ], widths=[5.2, 5.0, 5.2])
    para(doc, "其中较为典型的是中文列名的反引号问题。Spark SQL 的 expr() 函数接收的是 SQL 表达式字符串，"
              "当表达式中出现中文列名时，若不加反引号，解析器会将其误判为非法标识符而抛出异常。正确做法"
              "是用反引号包裹，例如 expr(\"percentile_approx(`月薪中位数`, 0.5, 100)\")。另一典型问题是"
              "YARN 作业长期停留在 ACCEPTED 状态，通常是由于集群可用资源不足，需通过 yarn node -list "
              "确认各节点状态，并检查提交参数中 Executor 数量与内存的设置是否合理。")

    # ================= 7 总结 =================
    doc.add_page_break()
    heading(doc, "7  总结", 1)
    para(doc, "本项目完整实现了从数据采集、分布式存储、Spark 清洗分析到可视化的全链路大数据分析流程，"
              "达到了课程实践考核的各项要求。在环境搭建方面，成功部署了三节点 Hadoop 高可用集群与 Spark "
              "计算框架，掌握了 HDFS HA 配置、ZooKeeper 故障转移以及 Spark on YARN 任务提交等关键技术；"
              "在数据获取方面，利用接口监听方式采集了 20004 条真实招聘数据，并设计了合理的 HDFS 分层"
              "存储方案；在数据处理方面，编写 Scala 程序完成了数据去重、缺失值填充、异常值修正与结构化"
              "解析，保证了分析数据的质量；在数据分析方面，从地区、学历、经验、薪资、技能和行业六个"
              "维度开展了系统的聚合分析，挖掘出一批有价值的结论。")
    para(doc, "分析结果表明：计算机类岗位在一线城市薪资优势明显，本科是主流学历要求且学历与薪资正相关，"
              "工作经验对薪资有显著提升作用，岗位薪资主要集中在 5-20k 区间，Java 与 Python 是最热门的"
              "技能，而人工智能相关技能具有较高的薪资溢价，软件与互联网行业提供了最多岗位。这些结论"
              "对求职者择业和高校人才培养具有一定的参考价值。")
    para(doc, "通过本次实践，进一步加深了对 Hadoop 分布式存储机制和 Spark 内存计算原理的理解，熟练"
              "掌握了 Spark DataFrame API、SQL 聚合函数、分位数近似计算以及 split+explode 展开等实用"
              "技巧，也积累了中文列名反引号转义、YARN 任务调试等工程经验。后续可在现有基础上引入 Hive "
              "数仓实现增量数据管理，利用 Spark MLlib 构建薪资预测模型，或接入 Kafka 与 Structured "
              "Streaming 实现准实时分析，并进一步扩大数据规模以验证集群的水平扩展能力。")

    # ================= 参考文献 =================
    doc.add_page_break()
    heading(doc, "参考文献", 1)
    refs = [
        "[1] 周志鹏. Hadoop 技术大全[M]. 北京: 人民邮电出版社, 2020.",
        "[2] 林子雨. 大数据技术原理与应用：概念、存储、处理、分析与应用[M]. 北京: 人民邮电出版社, 2023.",
        "[3] 张安勤, 等. Spark 大数据分析实战[M]. 北京: 清华大学出版社, 2022.",
        "[4] Apache Software Foundation. Apache Spark 3.3.1 Documentation[EB/OL]. https://spark.apache.org/docs/3.3.1/, 2023.",
        "[5] Apache Software Foundation. Apache Hadoop 3.3.4 Documentation[EB/OL]. https://hadoop.apache.org/docs/r3.3.4/, 2022.",
        "[6] 百度 ECharts 团队. Apache ECharts 5.5.0 使用手册[EB/OL]. https://echarts.apache.org/zh/index.html, 2024.",
        "[7] 韩宇. 《大数据系统开发技术》课程讲义[Z]. 青岛: 青岛滨海学院, 2026.",
    ]
    for r in refs:
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_before = p.paragraph_format.space_after = Pt(0)
        set_indent(p, 0)
        set_font(p.add_run(r), SONG, 10.5)

    # ================= 附录 =================
    doc.add_page_break()
    heading(doc, "附录  核心程序清单", 1)
    para(doc, "本附录给出 Spark 分析程序 BossJobAnalysis.scala 的主流程框架，展示从参数解析到结果导出的"
              "完整执行过程。", first_indent=2)
    code_block(doc, [
        "object BossJobAnalysis {",
        "  def main(args: Array[String]): Unit = {",
        "    val spark = SparkSession.builder()",
        "      .appName(\"BossJobAnalysis\").getOrCreate()",
        "    val raw = spark.read.option(\"header\", true)",
        "      .option(\"inferSchema\", true).csv(inputPath)",
        "    val cleaned = cleanData(raw)          // 去重、缺失值、异常值、字段解析",
        "    regionAnalysis(cleaned)               // 地区维度",
        "    educationAnalysis(cleaned)            // 学历维度",
        "    experienceAnalysis(cleaned)           // 经验维度",
        "    skillAnalysis(cleaned)                // 技能维度（split+explode）",
        "    industryAnalysis(cleaned)             // 行业维度",
        "    salaryAnalysis(cleaned)               // 薪资维度（分箱）",
        "    exportChartData()                     // 导出 ECharts JSON 数据",
        "    spark.stop()",
        "  }",
        "}",
    ])

    doc.save(OUT)
    print("文档已生成:", OUT)
    print("段落数:", len(doc.paragraphs), "表格数:", len(doc.tables))


if __name__ == "__main__":
    main()

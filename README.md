# 基于 Spark 的 Boss 直聘求职岗位大数据分析

> **课程**：《大数据系统开发技术》实践考核
>
> **项目**：对 Boss 直聘计算机类岗位数据（20,004 条）进行多维度统计分析，使用 Hadoop HA 集群 + Spark 3.3.1 完成从数据上传、Maven 构建、IDEA 远程运行到结果可视化的完整流程。

***

## 核对与验证（先看这里）

本节集中列出考核核对所需的**数据来源、统计口径、运行证据**，便于逐项核验。

### 数据来源与规模

| 项目 | 说明 |
|---|---|
| 原始数据 | Boss 直聘计算机类岗位**爬虫采集**数据 `boss_clean.csv`（20004 条、27 列），采集时间 2026-12-15 |
| 项目内副本 | `output/raw/boss_clean.csv`（20004 条、27 列，MD5 与原文件一致，可直接核对） |
| 本地路径 | `E:\code\python\Hadoop+Spark\boss\data\boss_clean.csv` |
| HDFS 路径 | `hdfs://mycluster/user/hadoop/boss/data/boss_clean_upload.csv` |
| 数据画像 | `output/data_profile.json`（含字段清单、城市数、有效薪资行数、源文件 MD5 与大小，便于核实来源） |
| 数据样本 | `output/data_sample_200rows.csv`（前 200 条带表头样本，便于快速核对字段与取值） |
| 复核日志 | `output/verify_stats.log`（`python scripts/verify_stats.py` 的真实执行输出：24 城市、157 行业，0 处差异） |
| 清洗口径 | 按岗位 ID 去重；学历/经验/薪资空值填“未知”；月薪中位数 <0 或 >500000 判为异常置空 |

### 统计口径（已修正并复核）

六个维度输出字段与统计口径一一对应，已通过 `python scripts/verify_stats.py` 校验为 **0 处差异**：

- **平均月薪** = 该组有效月薪中位数之和 ÷ 有效样本数；
- **最低 / 最高月薪** = 该组有效月薪中位数的**真实 min / max**（早期版本误写为平均值，现已修正）；
- **中位月薪 / P90 月薪** = 月薪序列排序后按**线性插值分位数**计算；
- **行业公司数** = 去重后的公司数量（早期版本写死为 1，现已修正）。

> 源码 `BossJobAnalysis.scala` 与本地 `output/chart_*.json` 使用同一套口径。若集群重跑，结果应与本地 JSON 一致。
> `python scripts/regen_charts.py` 可从 `boss_clean.csv` 重算全部 JSON 与离线快照，便于复核。

### 技术路线说明

设计说明书记录的是**基于 Spark SQL / DataFrame API** 的完整运行版本（含 percentile_approx 分位数、split+explode 技能展开），对应 `output/screenshots/` 中的真实集群运行截图；本项目源码 `BossJobAnalysis.scala` 是同一分析目标的 **Spark RDD 等价实现**，便于不依赖 SQL 上下文直接提交。两者分析维度与统计口径一致。

### 运行证据索引

`output/screenshots/` 中 18 张截图均提取自设计说明书（原始运行画面的真实留档），按考核项分类：

| 考核项 | 证据文件 |
|---|---|
| 环境搭建 | `shot01_jps_cluster.png`（集群进程）、`shot02_hdfs_data.png`（HDFS 数据）、`shot03_hadoop_config.png`（核心配置）、`shot04_yarn_web.png`（YARN Web） |
| 数据清洗 | `shot05_spark_clean_output.png`（清洗输出） |
| 多维分析 | `shot06_spark_analysis_console.png`、`shot07_spark_dimensions.png`、`shot08_city_result.png`～`shot14_industry_result.png`、`shot11_edu_exp_console.png` |
| 汇总与存储 | `shot15_summary_report.png`、`shot16_hdfs_output.png` |
| 可视化 | `shot17_visualization.png`、`fig00_framework.png`（总体框架） |

> 说明：以上为历史真实运行截图。集群当前可能处于关闭状态；若要现场复跑，按本文“一、环境准备”启动 ZooKeeper/HDFS/YARN 后执行“四、提交到 YARN 集群”。

***

## 目录

- [核对与验证](#核对与验证先看这里)
- [集群与环境信息](#集群与环境信息)
- [项目目录结构](#项目目录结构)
- [数据字段说明](#数据字段说明)
- [〇、IDEA + Maven 快速开始](#零idea--maven-快速开始)
- [一、环境准备](#一环境准备)
- [二、数据上传](#二数据上传)
- [三、Scala 代码编译（Maven）](#三scala-代码编译maven)
- [四、提交到 YARN 集群](#四提交到-yarn-集群)
- [五、查看结果](#五查看结果)
- [六、ECharts 可视化](#六echarts-可视化)
- [七·附、设计说明书素材生成（scripts/）](#七附设计说明书素材生成scripts)
- [七、常见问题](#七常见问题)

***

## 〇、IDEA + Maven 快速开始

本项目是标准 **Maven Scala 工程**，用 IntelliJ IDEA 打开 `F:\专业课\Spark\scala\` 即可识别 Maven 项目：

1. **IDEA 打开项目**：`File → Open → 选择 scala 文件夹`。IDEA 检测到 `pom.xml` 后自动导入 Maven 依赖。
2. **JDK**：项目使用 JDK 8，在 `File → Project Structure → Project` 里设置。
3. **连接虚拟机 Hadoop 集群**（IDEA 直跑的关键，配置一次即可）：
   - **Windows hosts 映射**：以管理员身份编辑 `C:\Windows\System32\drivers\etc\hosts`，追加：
     ```
     192.168.10.102 hadoop102
     192.168.10.103 hadoop103
     192.168.10.104 hadoop104
     ```
   - **Hadoop 客户端配置已就位**：`src/main/resources/` 下已包含虚拟机的
     `core-site.xml` 与 `hdfs-site.xml`（HDFS HA，`fs.defaultFS=hdfs://mycluster`）。
     IDEA 运行时自动从 classpath 加载，程序直接读写虚拟机 HDFS，**Windows 上无需安装 Hadoop**。
   - **虚拟机集群需处于启动状态**：按"一、环境准备"启动 ZooKeeper + HDFS，
     运行前用 `jps` 确认 hadoop102 上有 NameNode 进程。
4. **运行方式（IDEA 直接运行，主推）**：
   - `Run → Edit Configurations → + → Application`
   - Main class：`com.boss.BossJobAnalysis`
   - **勾选 Include dependencies with "provided" scope**（Modify options 里勾选），
     否则运行时找不到 Spark 依赖
   - VM options：`-DHADOOP_USER_NAME=hadoop -Dspark.master=local[*]`
     （以 hadoop 用户身份读写 HDFS；计算在本地 JVM 并行执行，数据读写直连虚拟机 HDFS）
   - Program arguments 留空 = 使用默认路径（读 `/user/hadoop/boss/data/boss_clean_upload.csv`，
     写 `/user/hadoop/boss/output`）
   - 点 Run：控制台输出 `执行模式: local[*]` 与六维统计结果，结果写回虚拟机 HDFS。
     注意 local 模式作业不经 YARN（8088 页面看不到），HDFS 结果按"五、查看结果"核对。
5. **运行方式（备选：打包提交 YARN，正式考核运行）**：
   ```bash
   mvn clean package -DskipTests
   # 产出 target/boss-job-analysis.jar，上传 hadoop102 后提交（详见"四、提交到 YARN 集群"）：
   /opt/module/spark/bin/spark-submit \
     --master yarn --deploy-mode cluster \
     --num-executors 3 --driver-memory 1g --executor-memory 1g \
     --executor-cores 1 --class com.boss.BossJobAnalysis \
     /home/hadoop/boss-job-analysis.jar
   ```
6. **远程调试（可选）**：`Run → Edit Configurations → + → Remote JVM Debug`，
   主机填 `hadoop102`，端口 `5005`，可对集群上运行的 Driver 断点调试。
7. **依赖说明**：`pom.xml` 中 Spark / Hadoop / scala-library 均声明为 `provided`——
   IDEA 运行时靠"Include provided"纳入 classpath；集群 spark-submit 时由集群自带 jar 提供，
   最终产物不含这些依赖。

***

## 集群与环境信息

| 角色                 | 节点          | IP             | 说明                |
| ------------------ | ----------- | -------------- | ----------------- |
| NameNode (Active)  | hadoop103   | 192.168.10.103 | HDFS 主节点          |
| NameNode (Standby) | hadoop104   | 192.168.10.104 | HDFS 备节点          |
| ResourceManager    | hadoop102   | 192.168.10.102 | YARN 资源管理器        |
| NodeManager        | 102/103/104 | —              | YARN 计算节点         |
| DataNode           | 102/103/104 | —              | HDFS 数据节点         |
| ZooKeeper          | 102/103/104 | —              | 集群协调              |
| Spark              | 102/103/104 | —              | /opt/module/spark |

**软件版本**：

| 软件        | 版本                    | 路径                        |
| --------- | --------------------- | ------------------------- |
| Hadoop    | 3.3.4                 | /opt/module/hadoop-3.3.4  |
| Spark     | 3.3.1 (Scala 2.12.15) | /opt/module/spark         |
| ZooKeeper | —                     | /opt/module/zookeeper     |
| JDK       | 8                     | /opt/module/jdk1.8.0\_301 |

**HDFS HA 配置**：

- `nameservice = mycluster`
- Active NameNode 位于 hadoop103，Standby 位于 hadoop104
- YARN ResourceManager 位于 hadoop102（端口 8088）

***

## 项目目录结构

```
F:\专业课\Spark\
├── scala\                        # ← Maven 项目根目录（用 IDEA 打开这里）
│   ├── pom.xml                  # Maven 构建（Scala 2.12 + Spark 3.3.1 provided 依赖）
│   ├── src\main\
│   │   ├── resources\            # 虚拟机 Hadoop 客户端配置（core-site.xml / hdfs-site.xml，IDEA 直跑用）
│   │   └── scala\com\boss\
│   │       └── BossJobAnalysis.scala # 唯一的 Spark 计算程序（6 维度分析 + ECharts 导出 + 汇总报告）
│   ├── target\                   # mvn package 产物（boss-job-analysis.jar）
│   ├── visualization.html        # 交互式联动看板（筛选/图表联动/下钻/明细，双模加载）
│   ├── start_server.py           # 本地静态服务启动器（8765，幂等、无黑框）
│   ├── 启动可视化服务.vbs           # 双击无黑框启动服务（调 start_server.py；可放 Startup 自启）
│   ├── Boss岗位可视化看板.url       # 快捷方式 → http://localhost:8765/visualization.html
│   ├── lib\echarts.min.js        # 离线版 ECharts 5.5
│   ├── output\                   # 本地结果副本（从 HDFS 下载 / 本地复核生成）
│   │   ├── records.json          #   交互看板行级数据（make_records.py 生成）
│   │   ├── records_data.js       #   同上，file:// 双击模式读取
│   │   ├── chart_*.json × 6      #   六维聚合统计（口径已修正，与源码一致）
│   │   ├── chart_data.js         #   file:// 离线数据快照
│   │   ├── data_profile.json     #   数据来源画像（规模/字段/MD5）
│   │   ├── data_sample_200rows.csv # 数据样本（200 条，便于核验）
│   │   ├── verify_stats.log      #   统计口径复核日志（0 处差异）
│   │   ├── raw\                  #   完整原始数据副本 boss_clean.csv（20004 条/27 列）
│   │   ├── figures\              #   6 张统计插图 + 系统框架图
│   │   └── screenshots\          #   18 张真实运行截图（集群/HDFS/YARN/分析/可视化）
│   ├── scripts\                  # 数据复核与说明书素材生成脚本（Python）
│   │   ├── verify_stats.py       #   校验 chart_*.json 统计口径 + 生成数据画像
│   │   ├── regen_charts.py       #   按统一口径从 CSV 重算全部 chart_*.json
│   │   ├── make_records.py       #   boss_clean.csv → records.json/records_data.js
│   │   ├── make_figures.py       #   chart_*.json → 6 张统计插图
│   │   ├── make_framework.py     #   系统总体框架图 / 数据流程图
│   │   ├── make_chart_data.py    #   chart_*.json → chart_data.js
│   │   └── generate_report.py    #   汇总素材 → 设计说明书 docx
│   ├── 设计说明书_*.docx             # 设计说明书（已含统计口径修正）
│   └── .idea\ / .vscode\          # IDE 工程配置
```

> **服务器端**（hadoop102）：`/home/hadoop/` 下存放上传的 `boss_clean.csv`、编译产物 `boss-analysis.jar` 等。
>
> **HDFS**：输入 `/user/hadoop/boss/data/boss_clean_upload.csv`；输出 `/user/hadoop/boss/output/`（cleaned、6 个 *_stats、6 个 chart_*.json、summary_report.txt）。

***

## 数据字段说明

数据为 Boss 直聘计算机类岗位爬虫数据，CSV 格式，中文列名。

**原始数据 `boss.csv`（17 列）**：

| 字段   | 类型     | 说明                 |
| ---- | ------ | ------------------ |
| 岗位名称 | String | 岗位职位，如 "Android开发" |
| 公司   | String | 公司名称               |
| 规模   | String | 公司规模，如 "100-499人"  |
| 公司领域 | String | 所属行业领域             |
| 学历要求 | String | 学历门槛，如 "本科"        |
| 经验要求 | String | 经验门槛，如 "3-5年"      |
| 技能需求 | String | 以 `\|` 分隔的技能列表     |
| 福利待遇 | String | 以 `\|` 分隔的福利列表     |
| 薪资   | String | 薪资描述文本，可能为 "未知"    |
| 市    | String | 城市                 |
| 区    | String | 区县                 |
| 商圈   | String | 商圈                 |
| 经度   | Double | 地理坐标               |
| 纬度   | Double | 地理坐标               |
| 岗位ID | String | 唯一标识               |
| 关键词  | String | 搜索关键词              |
| 采集时间 | String | 数据爬取时间             |

**清洗后数据 `boss_clean.csv`（27 列，比原始多出 10 列派生字段）**：

| 字段    | 类型     | 说明                    |
| ----- | ------ | --------------------- |
| 月薪下限  | Double | 薪资下界（元）               |
| 月薪上限  | Double | 薪资上界（元）               |
| 月薪中位数 | Double | 月薪中位数，**核心分析字段**      |
| 薪资月数  | String | 薪资对应的月数，如 "13薪"       |
| 计薪方式  | String | 如 "月"                 |
| 学历等级  | String | 学历数值化排序（本科=4, 硕士=5 等） |
| 经验下限  | Double | 经验年限下界（年）             |
| 经验上限  | Double | 经验年限上界（年）             |
| 技能数量  | Int    | 技能项数                  |
| 福利数量  | Int    | 福利项数                  |

**数据规模**：20,004 条（清洗后），覆盖 24 个城市、157 个行业领域。

***

## 一、环境准备

### 1.1 SSH 免密登录配置

确保在 hadoop102 上可以免密 SSH 到 hadoop103 和 hadoop104（反之亦然），这是 Hadoop 集群正常运行的前提。

```bash
# 在 hadoop102 上执行，将本机公钥分发到 102/103/104
ssh hadoop@hadoop102 "cat ~/.ssh/id_rsa.pub >> ~/.ssh/authorized_keys"
scp ~/.ssh/id_rsa.pub hadoop@hadoop103:~/.ssh/
scp ~/.ssh/id_rsa.pub hadoop@hadoop104:~/.ssh/
ssh hadoop@hadoop103 "cat ~/.ssh/id_rsa.pub >> ~/.ssh/authorized_keys"
ssh hadoop@hadoop104 "cat ~/.ssh/id_rsa.pub >> ~/.ssh/authorized_keys"

# 验证免密登录
ssh hadoop@hadoop103 hostname   # 应直接输出 hadoop103，不提示密码
ssh hadoop@hadoop104 hostname   # 应直接输出 hadoop104，不提示密码
```

> 如果之前已经配置过免密登录，可跳过此步。

### 1.2 启动 ZooKeeper

ZooKeeper 是 HDFS HA 和 Hadoop 集群协调的基础，必须最先启动。

```bash
# 依次登录三个节点执行
ssh hadoop@hadoop102
cd /opt/module/zookeeper/bin
./zkServer.sh start
./zkServer.sh status    # 应输出 Mode: leader (或 follower)
exit

ssh hadoop@hadoop103
cd /opt/module/zookeeper/bin
./zkServer.sh start
./zkServer.sh status    # 应输出 Mode: leader (或 follower)
exit

ssh hadoop@hadoop104
cd /opt/module/zookeeper/bin
./zkServer.sh start
./zkServer.sh status    # 应输出 Mode: leader (或 follower)
exit
```

**预期输出**（每个节点）：

```
ZooKeeper server running (port: 2181)
ZooKeeper server started()
Mode: leader
```

### 1.3 启动 Hadoop HDFS

在 hadoop102 上启动 HDFS（`start-dfs.sh` 会同时启动两个 NameNode、DFSZKFailoverController 和三个 DataNode）：

```bash
ssh hadoop@hadoop102
cd /opt/module/hadoop-3.3.4/sbin
./start-dfs.sh
```

**预期输出**：

```
Starting HDFS
Starting namenodes...
hadoop102: starting namenode, logging to /opt/module/hadoop-3.3.4/logs/hadoop-hadoop-namenode-hadoop102.out
hadoop103: starting namenode, logging to /opt/module/hadoop-3.3.4/logs/hadoop-hadoop-namenode-hadoop103.out
Starting datanodes...
hadoop102: starting datanode, ...
hadoop103: starting datanode, ...
hadoop104: starting datanode, ...
Starting secondary namenodes...
hadoop104: starting secondarynamenode, ...
```

### 1.4 确认 HDFS HA 状态

```bash
ssh hadoop@hadoop102
/opt/module/hadoop-3.3.4/bin/hdfs haadmin -getServiceState nn1
/opt/module/hadoop-3.3.4/bin/hdfs haadmin -getServiceState nn2
/opt/module/hadoop-3.3.4/bin/hdfs haadmin -getAllServiceState
```

**预期输出**：

```
active
standby
Active: nn1 (hadoop103:8020)
Standby: nn2 (hadoop104:8020)
```

> 如果两个 NameNode 都显示 `standby`，说明 ZooKeeper 未在线或集群脑裂，需检查 ZooKeeper 状态并重启。

### 1.5 启动 YARN

```bash
ssh hadoop@hadoop102
cd /opt/module/hadoop-3.3.4/sbin
./start-yarn.sh
```

**预期输出**：

```
Starting yarns
Starting resourcemanager...
hadoop102: starting resourcemanager, logging to /opt/module/hadoop-3.3.4/logs/yarn-hadoop-resourcemanager-hadoop102.out
Starting nodemanagers...
hadoop102: starting nodemanager, ...
hadoop103: starting nodemanager, ...
hadoop104: starting nodemanager, ...
```

### 1.6 确认 YARN 状态

在任意节点上执行 `jps` 确认进程：

```bash
ssh hadoop@hadoop102
jps
# 应看到：QuorumPeerMain, HDFSClient (可选), JindoSDK, YarnClient, ...

ssh hadoop@hadoop103
jps
# 应看到：HDFSClient, QuorumPeerMain, NameNode, DataNode, NodeManager

ssh hadoop@hadoop104
jps
# 应看到：HDFSClient, QuorumPeerMain, NameNode, DataNode, NodeManager, SecondaryNameNode
```

> 在 hadoop102 上确认 ResourceManager 和 NodeManager 都在线；在 103/104 上确认 NameNode、DataNode、NodeManager 都在线。

### 1.7 （可选）启动 Spark History Server

如果需要查看 Spark 作业的历史执行信息：

```bash
ssh hadoop@hadoop102
# 确保 spark-defaults 或 spark-env 中设置了 history-logs 目录
mkdir -p /opt/module/spark/history-logs
/opt/module/spark/sbin/start-history-server.sh
jps
# 应看到：SparkHistoryServer (端口 18080 或 1080)
```

***

## 二、数据上传

### 2.1 本地准备数据文件

确保本地有数据文件：

```
# 原始数据（未清洗，17 列）
E:\code\python\hadoop+spark\boss\data\boss.csv

# 清洗后数据（27 列，20004 条）—— 本项目使用此文件
E:\code\python\hadoop+spark\boss\data\boss_clean.csv
```

### 2.2 上传数据到 hadoop102

在 **Windows 本地** 打开 PowerShell 或 CMD，执行 scp 上传：

```powershell
# 在 Windows 上执行（路径为本地绝对路径）
scp "E:\code\python\hadoop+spark\boss\data\boss_clean.csv" hadoop@hadoop102:/home/hadoop/
```

**预期输出**：

```
boss_clean.csv  100%  ...  2.3MB/s   00:01
```

### 2.3 上传到 HDFS

登录 hadoop102，将数据上传到 HDFS 指定路径：

```bash
ssh hadoop@hadoop102

# 创建 HDFS 目录
/opt/module/hadoop-3.3.4/bin/hdfs dfs -mkdir -p /user/hadoop/boss/data

# 上传数据文件
/opt/module/hadoop-3.3.4/bin/hdfs dfs -put /home/hadoop/boss_clean.csv /user/hadoop/boss/data/boss_clean_upload.csv

# 验证上传
/opt/module/hadoop-3.3.4/bin/hdfs dfs -ls /user/hadoop/boss/data/
```

**预期输出**：

```
-rw-r--r--  ... hadoop supergroup  1420000 2026-12-15 09:45 /user/hadoop/boss/data/boss_clean_upload.csv
```

> 程序默认读取 `hdfs://mycluster/user/hadoop/boss/data/boss_clean_upload.csv`，请确保文件名与代码中 `INPUT_HDFS` 一致。

### 2.4 上传 Scala 源码到服务器

```bash
# 在 Windows 上执行
scp "F:\专业课\Spark\scala\src\main\scala\com\boss\BossJobAnalysis.scala" hadoop@hadoop102:/home/hadoop/

# 验证
ssh hadoop@hadoop102
ls -l /home/hadoop/BossJobAnalysis.scala
```

***

## 三、Scala 代码编译

登录 hadoop102，使用 Spark 自带的 scala-compiler jar 编译（无需额外安装 sbt/maven）：

```bash
ssh hadoop@hadoop102
cd /home/hadoop

# 定义路径变量
SPARK_HOME=/opt/module/spark
HADOOP_HOME=/opt/module/hadoop-3.3.4

# 构建 classpath
SCALA_CP="$SPARK_HOME/jars/scala-library-2.12.15.jar:$SPARK_HOME/jars/scala-compiler-2.12.15.jar:$SPARK_HOME/jars/scala-reflect-2.12.15.jar"
SPARK_JARS="$SPARK_HOME/jars/spark-core_2.12-3.3.1.jar:$SPARK_HOME/jars/spark-sql_2.12-3.3.1.jar:$SPARK_HOME/jars/spark-catalyst_2.12-3.3.1.jar:$SPARK_HOME/jars/spark-unsafe_2.12-3.3.1.jar"
HADOOP_JARS="$HADOOP_HOME/share/hadoop/common/hadoop-common-3.3.4.jar:$HADOOP_HOME/share/hadoop/hdfs/hadoop-hdfs-client-3.3.4.jar"

# 清理旧编译目录并重新编译
rm -rf boss_classes && mkdir -p boss_classes
java -cp "$SCALA_CP" scala.tools.nsc.Main \
  -usejavacp \
  -classpath "$SPARK_JARS:$HADOOP_JARS" \
  -d boss_classes BossJobAnalysis.scala

# 打包为 jar
cd boss_classes
jar cf /home/hadoop/boss-analysis.jar .

# 验证
ls -lh /home/hadoop/boss-analysis.jar
```

**预期输出**（最后一行）：

```
-rw-r--r-- 1 hadoop hadoop  25K 12月 15 10:00 /home/hadoop/boss-analysis.jar
```

> 编译过程中无报错输出即为成功。如果报错 "object hadoop is not a member of package org.apache"，说明 classpath 缺少 Hadoop jars，请确认 `HADOOP_JARS` 路径正确且文件存在。

***

## 四、提交到 YARN 集群

### 4.1 集群模式提交（正式运行）

在 hadoop102 上执行，以 YARN cluster 模式提交，Driver 由 YARN 管理，不占用本地资源：

```bash
ssh hadoop@hadoop102
cd /home/hadoop

/opt/module/spark/bin/spark-submit \
  --master yarn --deploy-mode cluster \
  --num-executors 3 \
  --driver-memory 1g \
  --executor-memory 1g \
  --executor-cores 1 \
  --class com.boss.BossJobAnalysis \
  /home/hadoop/boss-analysis.jar
```

**预期输出**：

```
26/12/15 10:05:23 INFO SparkContext: Running Spark version 3.3.1
...
26/12/15 10:06:00 INFO yarn.YarnClientImpl: Submitted application application_...
26/12/15 10:06:00 INFO spark.SparkContext: Starting Spark server
26/12/15 10:06:00 INFO spark.SparkContext: ...

Spark job completed successfully.
```

> 提交后，YARN 会分配 3 个 Executor，每个 1 核 1G 内存，Driver 1G 内存。

### 4.2 运行模式说明

本项目支持两种运行模式，分析逻辑与统计口径完全一致：

- **IDEA 本地运行（开发调试）**：`spark.master=local[*]`，计算在 Windows 本机 JVM 执行，
  输入输出直连虚拟机 HDFS（`hdfs://mycluster`）。作业不经 YARN，适合日常开发与结果核对。
- **YARN 集群模式（正式运行）**：`--master yarn --deploy-mode cluster`，Driver 与 Executor
  均由 YARN 调度到集群节点。考核验收与运行截图采用该模式。

### 4.3 监控 YARN 作业

提交后，通过浏览器访问 YARN ResourceManager 监控页面：

```
http://hadoop102:8088
```

- 在 **Running Applications** 或 **Completed Applications** 中查看作业状态
- 点击 Application ID 可查看每个 Task 的执行详情
- 在 **Allocated Resources** 中确认集群资源分配情况

### 4.4 查看 Spark 执行详情（可选）

如果已启动 Spark History Server：

```
http://hadoop102:18080
```

- 在作业列表中点击对应应用，查看 DAG、SQL 执行计划、Stage/Task 详情
- 如果未启动 History Server，可在提交时加 `--conf spark.history.enabled=true` 并配置 `spark.history.fs.logDirectory`

***

## 五、查看结果

### 5.1 查看输出目录结构

```bash
ssh hadoop@hadoop102
/opt/module/hadoop-3.3.4/bin/hdfs dfs -ls /user/hadoop/boss/output/
```

**预期输出**：

```
drwxr-xr-x  - hadoop supergroup          0 2026-12-15 10:08 /user/hadoop/boss/output/cleaned
drwxr-xr-x  - hadoop supergroup          0 2026-12-15 10:08 /user/hadoop/boss/output/region_stats
drwxr-xr-x  - hadoop supergroup          0 2026-12-15 10:08 /user/hadoop/boss/output/edu_stats
drwxr-xr-x  - hadoop supergroup          0 2026-12-15 10:08 /user/hadoop/boss/output/exp_stats
drwxr-xr-x  - hadoop supergroup          0 2026-12-15 10:08 /user/hadoop/boss/output/skill_stats
drwxr-xr-x  - hadoop supergroup          0 2026-12-15 10:08 /user/hadoop/boss/output/industry_stats
drwxr-xr-x  - hadoop supergroup          0 2026-12-15 10:08 /user/hadoop/boss/output/salary_stats
-rw-r--r--  3 hadoop supergroup  12345   2026-12-15 10:08 /user/hadoop/boss/output/chart_city.json
-rw-r--r--  3 hadoop supergroup   2345   2026-12-15 10:08 /user/hadoop/boss/output/chart_education.json
-rw-r--r--  3 hadoop supergroup   1890   2026-12-15 10:08 /user/hadoop/boss/output/chart_experience.json
-rw-r--r--  3 hadoop supergroup   3456   2026-12-15 10:08 /user/hadoop/boss/output/chart_skill.json
-rw-r--r--  3 hadoop supergroup   2890   2026-12-15 10:08 /user/hadoop/boss/output/chart_industry.json
-rw-r--r--  3 hadoop supergroup   1234   2026-12-15 10:08 /user/hadoop/boss/output/chart_salary.json
-rw-r--r--  3 hadoop supergroup    987   2026-12-15 10:08 /user/hadoop/boss/output/summary_report.txt
```

### 5.2 查看汇总报告

```bash
/opt/module/hadoop-3.3.4/bin/hdfs dfs -cat /user/hadoop/boss/output/summary_report.txt/part-*
```

**预期输出**：

```
==========================================================
  Boss 直聘求职岗位大数据分析 - 汇总报告
==========================================================
分析日期: 2026-12-15 10:08:00
数据总量: 20004 条

--- 地区分析 ---
覆盖城市数: 24
Top5城市: 天津(1270), 西安(1232), 杭州(1143), 厦门(1127), 宁波(1104)

--- 学历分析 ---
学历层次数: 8
最常见学历: 本科(12147), 大专(5265), 学历不限(1246)

--- 经验分析 ---
经验档次数: 6
最常见经验: 3-5年(6232), 1-3年(4777), 5-10年(3173)

--- 技能分析 ---
去重技能数: 1692
Top5技能: Java(2696), Python(2597), MySQL(1617), 计算机相关专业(1241), Spring(1030)

--- 行业分析 ---
领域数: 157
Top5领域: 计算机软件(3583), 互联网(3080), 人工智能(901), 电子商务(832), 游戏(639)

--- 薪资分布 ---
薪资区间: 5k及以下:1554, 5-10k:6840, 10-15k:5086, 15-20k:2768, 20-30k:2521, 30-50k:866, 50k以上:298
```

### 5.3 查看具体维度结果（下载到本地）

```bash
# 下载地区统计
/opt/module/hadoop-3.3.4/bin/hdfs dfs -get /user/hadoop/boss/output/region_stats/ /home/hadoop/region/

# 查看内容
cat /home/hadoop/region/part-*
```

**预期输出**（region\_stats）：

```
市,岗位数,平均月薪中位数,最低月薪,最高月薪,中位月薪,P90月薪
天津,1270,11390.74,1196.25,108750.0,9500.0,20000.0
西安,1232,13150.17,2000.0,247950.0,10500.0,22500.0
杭州,1143,19486.45,1250.0,155000.0,15500.0,35000.0
...
```

### 5.4 下载到 Windows 本地（用于可视化）

将 ECharts JSON 文件下载到本地，供 `visualization.html` 使用：

```bash
# 在 Windows 上执行（将输出目录下载到本地）
scp hadoop@hadoop102:/home/hadoop/chart_city.json "F:\专业课\Spark\scala\output\"
scp hadoop@hadoop102:/home/hadoop/chart_education.json "F:\专业课\Spark\scala\output\"
scp hadoop@hadoop102:/home/hadoop/chart_experience.json "F:\专业课\Spark\scala\output\"
scp hadoop@hadoop102:/home/hadoop/chart_skill.json "F:\专业课\Spark\scala\output\"
scp hadoop@hadoop102:/home/hadoop/chart_industry.json "F:\专业课\Spark\scala\output\"
scp hadoop@hadoop102:/home/hadoop/chart_salary.json "F:\专业课\Spark\scala\output\"
```

> 也可以直接在服务器上执行 `hdfs dfs -get /user/hadoop/boss/output/ /home/hadoop/boss_output/`，再 scp 整个目录。

***

## 六、ECharts 可视化

### 6.1 打开可视化页面

页面采用**满屏大屏布局**：自动铺满整个浏览器视口，8 个图表按 4×2 网格均匀排布并随窗口尺寸自适应缩放；右上角有「全屏显示」按钮（进入浏览器全屏后按 `Esc` 退出）。图表设有 240px 的最小行高——窗口足够大时铺满一屏无滚动，窗口偏小/偏矮时宁可出现纵向滚动也不压缩图表，避免坐标轴标签挤成一团。当窗口宽度小于 1300px 时自动回退为 2 列可滚动布局（图表固定 260px 高、行高按内容撑开，避免图表与明细表重叠）。

数据采用**双模加载**：`http://` 打开时实时读取行级数据；`file://` 双击打开时退回内嵌的 `output/records_data.js`（离线可看、同样支持筛选联动）。两种方式功能完全一致。

**方式一（推荐）：双击桌面快捷方式 / 直接访问网址**

`scala/` 目录下的 `Boss岗位可视化看板.url`（可复制到桌面），双击即可用浏览器打开：

```
http://localhost:8765/visualization.html
```

该地址由本机静态服务提供（端口 8765）。服务已配置为**开机自动、无黑框启动**：登录 Windows 后自动运行，无需手动敲命令、无需 bat。状态栏显示“数据已是最新”，并每 10 秒轮询一次，Spark 重跑后写入新的 `output/chart_*.json` 会自动重绘。

> 首次配置或换机器时，双击 `scala` 目录下的 `启动可视化服务.vbs`（无黑框）即可启动；它调用同目录的 `start_server.py`。该脚本**带端口检测、幂等**：8765 已有服务时直接跳过，不会重复启动、不会堆叠多个进程。开机自启项位于：
> `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\BossVisualization.vbs`（不需要时删除该文件即可取消自启）。

> **“网址打不开”的两种原因**：
> 1. 没有服务在监听——`http://` 必须有服务在后台跑，双击 HTML 用的是 `file://` 协议不需要服务但浏览器禁止 `fetch` 本地 JSON。之前删掉 bat 又没有自启服务，网址方式连接被拒（`ERR_CONNECTION_REFUSED`），现已常驻解决。
> 2. 多个服务抢占同一端口——若曾重复启动（多个 pythonw 抢 8765），反而会使页面无响应。现在统一走 `start_server.py` 的端口检测，登录时重复触发也只保留一个进程。排查命令：`netstat -ano | findstr :8765`，正常应只有 **1 条 LISTENING**；若有多条，结束多余 PID（`taskkill /PID <pid> /F`）后重新双击 `启动可视化服务.vbs`。

**方式二：双击 HTML 文件（免服务、离线）**

双击 `visualization.html`（或资源管理器地址栏粘贴）：

```
F:\专业课\Spark\scala\visualization.html
```

页面读取内嵌 `output/records_data.js`（20,004 条行级记录的紧凑编码），8 个图表与全部交互功能均可用，状态栏显示"全量数据 20,004 条"。

> 看板已从"静态 6 图"升级为**交互式联动看板**，数据来自行级记录而不是聚合快照，因此筛选/下钻/明细表都是实时计算。两种打开方式功能完全一致。

### 6.2 交互功能说明

看板基于 ECharts 5.5（`lib/echarts.min.js` 本地离线可用），数据来自 20,004 条行级记录，**所有图表随筛选条件实时重算**。

**多条件联动筛选**（顶部筛选栏，可任意组合）：城市、学历、经验、薪资区间、行业、技能包含（关键词）。选中后 KPI 卡片、8 个图表、两个明细表全部同步刷新；已选条件以标签形式展示，点 `×` 或"重置"可清除。

**图表点击联动**：点击城市/学历/经验/薪资/行业/技能的图元，等价于选中对应筛选条件，其余图表立即联动；再次点击同一图元取消。同一份数据，既可"点图筛选"也可"用筛选栏筛选"。

**城市下钻**：「城市下钻 · 区分布」默认展示一个示例城市（当前筛选结果中岗位最多的城市，灰色柱），点开页面即可看到效果；点击「城市分布」的柱条后切换为所选城市的区分布（橙色柱），再次点击该柱条取消并回到示例，实现 城市 → 区 的下钻。

**岗位明细表**：列出筛选后的岗位（岗位名、公司、城市、区、学历、经验、行业、薪资中位数、技能数），点击表头排序，底部分页（每页 30 条）；旁边"技能统计"页签给出技能出现次数与占比。

| 图表 | 类型 | 数据维度 |
| --- | --- | --- |
| 一、城市分布 | 水平条形图 | 各城市岗位数 |
| 二、学历结构 | 环形图 | 各学历层次岗位占比 |
| 三、经验分布 | 柱状图 | 各经验年限岗位数 |
| 四、薪资区间 | 柱状图 | 各薪资区间岗位数 |
| 五、行业 Top10 | 水平条形图 | Top10 行业领域岗位数 |
| 六、热门技能 Top15 | 水平条形图 | Top15 技能出现次数 |
| 七、城市下钻 | 水平条形图 | 所选城市各区岗位数 |
| 八、城市薪资对比 | 柱+线 | 各城市平均月薪与 P90 |

### 6.3 数据来源与更新

看板的核心数据是 `output/records.json`（行级记录紧凑编码，约 2.1 MB）：每条记录用数组存储城市/区/学历/经验/行业/薪资区间/月薪中位数/技能索引/岗位/公司，字典表单独放 `dict`，因此体积远小于原始 CSV（8.4 MB）。页面加载后全部计算在浏览器本地完成，无需后端。

- 网址模式：`visualization.html` 内嵌 `<script src="output/records_data.js">`，即 `window.RECORDS = {...}`，直接可用；
- 双击模式：同样读 `records_data.js`，功能完全一致；
- 两种模式功能一致，不依赖 `chart_*.json` 做筛选计算（这些 JSON 仍保留，供说明书图表使用）。

### 6.4 更新看板数据

重新运行 Spark 分析后，需要用**清洗后的行级数据** `boss_clean.csv` 重建 `records.json` / `records_data.js`：

```bash
# 1. 从本地清洗数据重新生成（在 Windows 本地执行）
python scripts/make_records.py

# 脚本读取 E:\code\python\Hadoop+Spark\boss\data\boss_clean.csv，
# 写出 output/records.json 与 output/records_data.js
```

> 若集群数据有更新，先下载最新的清洗结果覆盖本地 `boss_clean.csv`，再运行上面的脚本。旧的 `chart_*.json` 只影响说明书插图，不影响看板交互。

***

## 七·附、设计说明书素材生成（scripts/）

`scripts/` 下 7 个 Python 脚本构成"数据复核 → 看板数据 / 文档素材 → docx"的流水线，**与 Spark 计算无关**，只在重跑分析、刷新看板或重新排版文档时使用：

```
boss_clean.csv  ─verify_stats.py──→ output/data_profile.json + 口径复核输出
boss_clean.csv  ─regen_charts.py──→ output/chart_*.json + chart_data.js（统一统计口径）
chart_*.json    ─make_figures.py──→ figures/fig1~6_*.png
框架图需求      ─make_framework.py→ figures/framework.png
boss_clean.csv  ─make_records.py──→ output/records.json + records_data.js（交互看板数据）
以上全部        ─generate_report.py→ 设计说明书_*.docx
```

> `output/screenshots/` 下的终端/YARN/看板截图（shot*.png）为**已生成的真实运行素材**，直接供 `generate_report.py` 引用；如需重新抓取需另行补充截图脚本。

| 脚本 | 输入 | 输出 | 说明 |
|---|---|---|---|
| `verify_stats.py` | `boss_clean.csv` + `chart_*.json` | `data_profile.json` + 复核日志 | 校验统计口径（最低/最高为真实极值、分位数一致、公司数去重） |
| `regen_charts.py` | `boss_clean.csv` | 6 份 `chart_*.json` + `chart_data.js` | 按统一口径重算全部聚合数据 |
| `make_figures.py` | `chart_*.json` | `figures/fig1~6_*.png` | 学术朴素风统计插图 |
| `make_framework.py` | 无（画布绘制） | `figures/framework.png` | 系统总体框架 / 数据流程图 |
| `make_records.py` | `boss_clean.csv` | `records.json` + `records_data.js` | 交互看板行级数据（筛选/下钻/明细） |
| `make_chart_data.py` | `chart_*.json` | `chart_data.js` | 离线数据快照（备用） |
| `generate_report.py` | 以上图 + 文本 | `设计说明书_*.docx` | 最终文档（支持 `REPORT_OUT` 环境变量指定输出） |

> 注意：`generate_report.py` 内有硬编码的本地路径与字体配置，换机器需自行修改。


***

## 七、常见问题

### Q1：HDFS 两个 NameNode 都显示 standby

**原因**：ZooKeeper 未在线或集群状态异常。

**解决**：

```bash
# 确认 ZooKeeper 在三个节点上都在运行
ssh hadoop@hadoop102 "cd /opt/module/zookeeper/bin && ./zkServer.sh status"
ssh hadoop@hadoop103 "cd /opt/module/zookeeper/bin && ./zkServer.sh status"
ssh hadoop@hadoop104 "cd /opt/module/zookeeper/bin && ./zkServer.sh status"

# 如果某个节点 ZK 没启动，先启动它
ssh hadoop@hadoop102 "cd /opt/module/zookeeper/bin && ./zkServer.sh start"

# 重启 HDFS
ssh hadoop@hadoop102 "cd /opt/module/hadoop-3.3.4/sbin && ./stop-dfs.sh"
sleep 5
ssh hadoop@hadoop102 "cd /opt/module/hadoop-3.3.4/sbin && ./start-dfs.sh"

# 再次检查
/opt/module/hadoop-3.3.4/bin/hdfs haadmin -getAllServiceState
```

### Q2：编译报错 "object hadoop is not a member of package org.apache"

**原因**：编译 classpath 缺少 Hadoop client jars。

**解决**：确认编译命令中 `HADOOP_JARS` 包含了 `hadoop-common-3.3.4.jar` 和 `hadoop-hdfs-client-3.3.4.jar`，且路径正确：

```bash
ls -l /opt/module/hadoop-3.3.4/share/hadoop/common/hadoop-common-3.3.4.jar
ls -l /opt/module/hadoop-3.3.4/share/hadoop/hdfs/hadoop-hdfs-client-3.3.4.jar
```

### Q3：运行时报 "Hive classes not found"

**原因**：Spark 尝试加载 Hive 相关类。

**解决**：代码中已去掉 `enableHiveSupport()`，确保使用的是更新后的 `BossJobAnalysis.scala`。如果仍然报错，可在 `spark-submit` 中加 `--conf spark.sql.hive.convertMetastoreCascases=true` 或在 `spark-defaults.conf` 中配置。

### Q4：运行时报 "Output directory already exists"

**原因**：HDFS 输出目录已存在。

**解决**：程序已内置清理逻辑——启动时会检测并删除旧输出目录。如果仍然报错，可手动删除：

```bash
/opt/module/hadoop-3.3.4/bin/hdfs dfs -rm -r /user/hadoop/boss/output
# 然后重新运行
```

### Q5：中文列名在 `expr()` 中报错

**原因**：Spark SQL 中 `expr()` 函数内的中文列名需要用反引号包裹。

**示例**：

```scala
// 错误
expr("percentile_approx(月薪中位数, 0.5, 100)")

// 正确（反引号包裹中文列名）
expr("percentile_approx(`月薪中位数`, 0.5, 100)")
```

### Q6：YARN 作业提交后长时间处于 ACCEPTED / NEW 状态

**原因**：集群资源不足或 YARN 配置问题。

**解决**：

```bash
# 查看 YARN 资源
/opt/module/hadoop-3.3.4/bin/yarn node -list

# 查看作业队列
/opt/module/hadoop-3.3.4/bin/yarn application -list

# 检查各节点 NodeManager 是否正常运行
ssh hadoop@hadoop102 jps
ssh hadoop@hadoop103 jps
ssh hadoop@hadoop104 jps
```

### Q7：浏览器打开 visualization.html 图表空白或提示加载失败

**原因**：直接用 `file://` 双击打开，浏览器禁止 JS 读取本地 JSON；或 `output/` 下缺少 JSON。

**解决**：

- 双击桌面 `Boss岗位可视化看板.url`（走 `http://localhost:8765/visualization.html`，实时刷新）。若提示打不开/连接被拒：双击 `scala/启动可视化服务.vbs`（无黑框、幂等）即可拉起，开机后本应自动运行；再用 `netstat -ano | findstr :8765` 确认只有 1 条 LISTENING，多余进程用 `taskkill /PID <pid> /F` 清掉
- 或双击 `visualization.html` 走离线模式（读内嵌 `output/chart_data.js`）；离线模式重跑 Spark 后需重新生成 `chart_data.js` 才能看到新数据，网址模式无需此步
- 确认 `output/` 下有 6 个 `chart_*.json`；网址模式报 `Failed to fetch` 时检查服务是否监听 8765（`netstat -ano | findstr :8765`）
- ECharts 在 `lib/echarts.min.js`，无需联网；缺失可重新下载 ECharts 5.5 放到该目录
- 取消开机自启：删除 `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\BossVisualization.vbs`

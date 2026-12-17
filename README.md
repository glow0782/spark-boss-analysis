# Boss 直聘岗位大数据分析（Spark）

对 Boss 直聘计算机类岗位数据（20004 条）做 **Spark RDD 清洗 + 六维统计分析**，
并提供一个可筛选、可下钻、可点击联动的 **ECharts 可视化看板**。

分析维度：城市分布 / 学历要求 / 经验要求 / 薪资区间 / 热门技能 / 行业分布。

```
数据流向：CSV → 上传 HDFS → Spark RDD 清洗聚合 → 结果写回 HDFS
        → 本地脚本生成看板数据 → ECharts 看板展示
```

---

## 项目结构

```
├── pom.xml                                # Maven 构建配置（Scala 2.12 / Spark 3.3.1 / Hadoop 3.3.4）
├── src/main/scala/com/boss/
│   └── BossJobAnalysis.scala              # Spark 分析程序（唯一的计算代码，约 540 行）
├── src/main/resources/
│   ├── core-site.xml                      # Hadoop 集群配置（从虚拟机拷出，IDEA 本地跑靠它连集群）
│   └── hdfs-site.xml                      # HDFS HA 配置（nn1/nn2 地址、自动切换）
├── data/boss_clean.csv                    # 分析数据（20004 行、27 列）
├── output/                                # 看板数据（程序结果 + 脚本生成）
├── scripts/                               # 看板数据生成与统计复核脚本
├── visualization.html + lib/              # ECharts 可视化看板
├── start_server.py                        # 本地静态服务（端口 8765）
├── 启动可视化服务.vbs                      # 双击：静默启动服务 + 打开浏览器
└── Boss岗位可视化看板.url                  # 双击：直接打开看板
```

## 环境要求

| 软件 | 版本 | 用途 |
|---|---|---|
| JDK | 8 | IDEA 编译运行 |
| Scala | 2.12.15 | 源码语言（IDEA 装 Scala 插件即可，无需单独安装） |
| Spark | 3.3.1 | 分布式计算（集群虚拟机自带） |
| Hadoop | 3.3.4 | HDFS 存储（集群虚拟机自带） |
| IDEA | 任意较新版本 | 开发工具 |
| Python 3 | 任意版本 | 仅重新生成看板数据时需要 |

**Windows 本机不需要安装 Hadoop 和 Spark**——它们跑在虚拟机集群里，
本机 IDEA 只通过 `src/main/resources` 里的两个配置文件远程连接。

---

## 第一步：配置 Windows hosts 映射

用**管理员身份**打开记事本，编辑 `C:\Windows\System32\drivers\etc\hosts`，
在末尾追加三行（IP 换成你自己虚拟机的）：

```
192.168.10.102 hadoop102
192.168.10.103 hadoop103
192.168.10.104 hadoop104
```

> 没有这一步，程序会报"未知主机 mycluster"，后面全部跑不起来。

保存后验证：`ping hadoop102` 能通即可。

## 第二步：启动虚拟机集群

三台虚拟机开机，在 hadoop102 上依次执行：

```bash
start-dfs.sh          # HDFS（含 NameNode HA、DataNode、JournalNode）
start-yarn.sh         # YARN
```

验证：`jps` 能看到 NameNode、DataNode、ResourceManager、NodeManager；
浏览器打开 `http://hadoop102:9870` 能看到 HDFS 页面。

## 第三步：上传数据到 HDFS

在 hadoop102 上执行（路径必须一致，程序默认从这里读）：

```bash
hdfs dfs -mkdir -p /user/hadoop/boss/data
hdfs dfs -put boss_clean.csv /user/hadoop/boss/data/boss_clean_upload.csv
```

> 数据文件在本项目的 `data/` 目录里，先想办法传到虚拟机（scp / 共享文件夹均可）。

## 第四步：IDEA 打开项目并编译打包

1. **打开**：IDEA → `File → Open` → 选择本项目的 `scala` 文件夹（选含 `pom.xml` 的根目录）。
   首次打开 IDEA 会自动下载 Maven 依赖，右下角进度条走完即可。
2. **JDK**：`File → Project Structure → Project`，SDK 选 JDK 8，Language level 选 8。
3. **编译检查**：打开 `src/main/scala/com/boss/BossJobAnalysis.scala`，无红色报错即依赖正常
   （若 IDEA 未识别 Scala 文件，右键 `src/main/scala` → Mark Directory as → Sources Root）。
4. **打包**：IDEA 右侧 Maven 面板 → `boss-job-analysis → Lifecycle → package` 双击；
   或命令行执行 `mvn clean package -DskipTests`。
   成功后 `target/` 下出现 **`boss-job-analysis.jar`**。
5. **上传 jar 到虚拟机**（scp 或共享文件夹均可）：

```bash
scp target/boss-job-analysis.jar hadoop@hadoop102:/home/hadoop/
```

## 第五步：提交 YARN 集群运行

在 hadoop102 上执行（先删掉旧输出，输出目录已存在会报错）：

```bash
hdfs dfs -rm -r /user/hadoop/boss/output
/opt/module/spark/bin/spark-submit \
  --master yarn --deploy-mode cluster \
  --num-executors 3 --driver-memory 1g --executor-memory 1g \
  --executor-cores 1 --class com.boss.BossJobAnalysis \
  /home/hadoop/boss-job-analysis.jar
```

控制台开始滚动日志，浏览器打开 **`http://hadoop102:8088`** 能看到一条
`Boss Job Big Data Analysis` 作业，状态从 ACCEPTED → RUNNING；
运行结束（约 1~2 分钟）变成 **FINISHED**。

## 第六步：查看运行结果

- **HDFS 结果文件**：`http://hadoop102:9870` → Utilities → Browse the directory →
  `/user/hadoop/boss/output`，里面有城市/学历/经验/薪资/技能/行业六维分析结果。
- **命令行**：`hdfs dfs -cat /user/hadoop/boss/output/summary_report.json/* | head -40`

## 第七步：查看可视化看板

**方式 A（推荐）**：双击 `启动可视化服务.vbs`，浏览器自动打开看板；
以后想看直接双击 `Boss岗位可视化看板.url`。

**方式 B（零依赖）**：直接双击 `visualization.html`，加载的是内嵌离线数据，
功能一样，不需要启动服务。

看板玩法：
- 顶部筛选栏选城市/学历/经验，全部图表联动刷新；
- **点击任意图表元素**（柱条/扇区）可把该项加入筛选；
- 点击「城市分布」柱条可下钻查看该城市的区级分布；
- 右上角「全屏显示」适合演示。

## 备选：IDEA 本地调试（改代码时快速验证用）

不想每次打包上传，可以在 IDEA 里本地跑：`Run → Edit Configurations → + → Application`：

| 项 | 值 |
|---|---|
| Main class | `com.boss.BossJobAnalysis` |
| Include dependencies with "provided" scope | **必须勾选**（否则报 ClassNotFoundException） |
| VM options | `-DHADOOP_USER_NAME=hadoop -Dspark.master=local[*]` |

控制台出现 `所有分析完成！结果已写回 HDFS: ...` 即成功。
注意：local 模式下计算在本机 JVM 多线程执行、读写仍是集群 HDFS，
**不经 YARN**（8088 页面看不到作业），适合调试；正式运行请用第五步的 YARN 模式。

## 常见问题

| 报错/现象 | 原因 | 解决 |
|---|---|---|
| `UnknownHostException: mycluster` | hosts 没配 | 回到第一步 |
| `Connection refused ... 8020` | 集群没启动 | 第二步 `start-dfs.sh`，jps 检查进程 |
| `Output directory already exists` | HDFS 里已有上次输出 | `hdfs dfs -rm -r /user/hadoop/boss/output` 后重跑 |
| IDEA 本地调试报 `ClassNotFoundException: SparkContext` | 运行配置没勾 provided | 备选章节里勾选 |
| IDEA 本地调试报 `Permission denied /user/hadoop` | 没设 HADOOP_USER_NAME | VM options 加 `-DHADOOP_USER_NAME=hadoop` |
| YARN 提交后一直 ACCEPTED 不动 | 集群资源不足或 NodeManager 掉线 | `yarn node -list` 检查，8088 页面看诊断 |
| 看板打不开/图表空白 | 8765 端口被占或服务没起 | 任务管理器结束旧 python 进程，再双击 .vbs |
| 看板显示"数据加载失败" | 用 http 打开但服务没启动 | 启动服务，或直接双击 html 用离线模式 |

## 自定义输入输出路径

程序接受两个可选参数：`<输入路径> <输出路径>`，两种方式传入：

- **spark-submit**：直接追加在 jar 后面
  `spark-submit ... --class com.boss.BossJobAnalysis boss-job-analysis.jar <输入> <输出>`
- **IDEA 本地调试**：运行配置的 **Program arguments** 里填，例如：

```
hdfs://mycluster/user/hadoop/boss/data/my_data.csv hdfs://mycluster/user/hadoop/boss/output2
```

## 重新生成看板数据（改了数据/分析逻辑后）

```bash
python scripts/make_records.py       # data/boss_clean.csv → output/records*.json（看板明细）
python scripts/regen_charts.py       # 重算六维统计 output/chart_*.json
python scripts/make_chart_data.py    # 六份统计 → output/chart_data.js（离线快照）
python scripts/verify_stats.py       # 复核：统计口径与程序比对，报告差异
```

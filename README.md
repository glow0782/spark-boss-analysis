# Spark Boss 直聘岗位分析项目

## 项目内容
基于 Scala、Spark RDD、Hadoop HDFS/YARN 与 ECharts，分析 Boss 直聘岗位数据。

## 环境
- JDK 8、Scala 2.12.15、Spark 3.3.1、Hadoop 3.3.4
- Maven 项目，入口：`com.boss.BossJobAnalysis`

## 目录
- `src/main/scala`：Spark 分析源码
- `src/main/resources`：Hadoop 配置样例
- `data/boss_clean.csv`：项目分析数据
- `output`：统计 JSON、看板数据与统计复核日志
- `scripts`：看板数据生成与统计复核脚本

## 构建与运行
在配置好 Hadoop/Spark 的环境运行：
```bash
mvn clean package -DskipTests
spark-submit --master yarn --deploy-mode cluster --class com.boss.BossJobAnalysis target/boss-job-analysis.jar
```
默认输入输出 HDFS 路径见源码；可用程序参数覆盖。

## 查看看板
运行 `启动可视化服务.vbs` 后打开 `http://localhost:8765/visualization.html`，也可直接打开 `visualization.html` 查看离线数据。

数据文件约 8 MB；提交前请核对数据来源授权与报告中的个人信息。

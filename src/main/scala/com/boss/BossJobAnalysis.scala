package com.boss

import org.apache.spark.{SparkConf, SparkContext}
import org.apache.spark.rdd.RDD
import org.apache.hadoop.fs.{FileSystem, Path}
import org.apache.hadoop.conf.Configuration

/**
 * 基于 Spark RDD 的 Boss 直聘求职岗位大数据分析
 *
 * 使用 SparkContext.textFile() 读取 HDFS 数据并并行化为分布式 RDD，
 * 通过 Hadoop 集群（YARN）执行数据清洗、六个维度聚合分析和结果导出。
 *
 * 数据流向：
 *   HDFS CSV → sc.textFile() → RDD[String]
 *   → 清洗/聚合 (RDD API)
 *   → saveAsTextFile() → HDFS
 *
 * 运行方式（YARN 集群模式）：
 *   /opt/module/spark/bin/spark-submit \
 *     --master yarn --deploy-mode cluster \
 *     --num-executors 3 --driver-memory 1g --executor-memory 1g \
 *     --executor-cores 1 --class com.boss.BossJobAnalysis \
 *     target/boss-job-analysis.jar
 *
 * 运行方式（本地测试）：
 *   /opt/module/spark/bin/spark-submit \
 *     --master local[4] \
 *     --class com.boss.BossJobAnalysis \
 *     target/boss-job-analysis.jar
 */
object BossJobAnalysis {

  def main(args: Array[String]): Unit = {
    val inputPath = if (args.length > 0) args(0)
    else "hdfs://mycluster/user/hadoop/boss/data/boss_clean_upload.csv"
    val outputPath = if (args.length > 1) args(1)
    else "hdfs://mycluster/user/hadoop/boss/output"

    // ======================== 0. 构建 SparkContext ========================
    val conf = new SparkConf()
      .setAppName("Boss Job Big Data Analysis")
      .set("spark.default.parallelism", "50")

    val sc = new SparkContext(conf)
    sc.setLogLevel("WARN")

    println("=" * 80)
    println("Boss 直聘岗位大数据分析 (RDD 版) - 开始")
    println(s"输入: $inputPath")
    println(s"输出: $outputPath")
    println(s"执行模式: ${sc.master}")
    println("=" * 80)

    try {
      // 清理旧的输出目录
      val hadoopConf = new Configuration()
      val hadoopFs = FileSystem.get(hadoopConf)
      val outPath = new Path(outputPath)
      if (hadoopFs.exists(outPath)) {
        hadoopFs.delete(outPath, true)
        println(s"已清理旧输出目录: $outputPath")
      }

      // ======================== 1. 读取 HDFS 数据并转为 RDD ========================
      println("\n[1/7] 读取 HDFS 上的清洗后数据...")
      val lines: RDD[String] = sc.textFile(inputPath)
      val totalLines = lines.count()
      println(s"总行数: $totalLines")

      val header = lines.first()
      val columns = header.split(",").map(_.trim)
      println(s"列数: ${columns.length}")

      // 列名 → 索引
      val colIdx: Map[String, Int] = columns.zipWithIndex.toMap
      def idx(colName: String): Int = colIdx(colName)

      // 数据行（去掉表头）；按 CSV 规则切分（尊重双引号字段内的逗号）
      val data: RDD[Array[String]] = lines
        .filter(_ != header)
        .map(splitCsvLine)

      // ======================== 2. 数据清洗 (RDD) ========================
      println("\n[2/7] 数据清洗...")
      val clean = cleanData(data, idx)
      val cleanCount = clean.count()
      println(s"清洗后记录数: $cleanCount")

      // 清洗结果写回 HDFS
      clean.map(_.mkString(",")).coalesce(1)
        .saveAsTextFile(s"$outputPath/cleaned")
      println("清洗后数据已写回 HDFS: " + s"$outputPath/cleaned")

      // ======================== 3. 多维度分析 (RDD) ========================
      println("\n[3/7] 执行多维度分析...")

      val regionStats = regionAnalysis(clean, idx)
      writeCSV(regionStats, regionColumns, sc, s"$outputPath/region_stats")
      println("  地区分析完成:")
      regionStats.collect().take(10).foreach(r => println("    " + r.mkString(" | ")))

      val eduStats = educationAnalysis(clean, idx)
      writeCSV(eduStats, eduColumns, sc, s"$outputPath/edu_stats")
      println("  学历分析完成:")
      eduStats.collect().take(10).foreach(r => println("    " + r.mkString(" | ")))

      val expStats = experienceAnalysis(clean, idx)
      writeCSV(expStats, expColumns, sc, s"$outputPath/exp_stats")
      println("  经验分析完成:")
      expStats.collect().take(15).foreach(r => println("    " + r.mkString(" | ")))

      val skillStats = skillAnalysis(clean, idx, cleanCount)
      writeCSV(skillStats, skillColumns, sc, s"$outputPath/skill_stats")
      println("  技能分析完成:")
      skillStats.collect().take(20).foreach(r => println("    " + r.mkString(" | ")))

      val industryStats = industryAnalysis(clean, idx)
      writeCSV(industryStats, industryColumns, sc, s"$outputPath/industry_stats")
      println("  行业分析完成:")
      industryStats.collect().take(15).foreach(r => println("    " + r.mkString(" | ")))

      val salaryStats = salaryAnalysis(clean, idx)
      writeCSV(salaryStats, salaryColumns, sc, s"$outputPath/salary_stats")
      println("  薪资分析完成:")
      salaryStats.collect().foreach(r => println("    " + r.mkString(" | ")))

      // ======================== 4. ECharts 可视化数据导出 ========================
      println("\n[4/7] 导出 ECharts 可视化数据...")
      exportChart(regionStats, "chart_city.json", sc, outputPath, regionColumns)
      exportChart(eduStats, "chart_education.json", sc, outputPath, eduColumns)
      exportChart(expStats, "chart_experience.json", sc, outputPath, expColumns)
      exportChart(skillStats, "chart_skill.json", sc, outputPath, skillColumns)
      exportChart(industryStats, "chart_industry.json", sc, outputPath, industryColumns)
      exportChart(salaryStats, "chart_salary.json", sc, outputPath, salaryColumns)

      // ======================== 5. 汇总报告 ========================
      println("\n[5/7] 生成汇总报告...")
      generateSummaryReport(
        cleanCount, regionStats, eduStats, expStats, skillStats, industryStats,
        salaryStats, sc, outputPath
      )

      println("\n" + "=" * 80)
      println(s"所有分析完成！结果已写回 HDFS: $outputPath")
      println("=" * 80)
    } finally {
      sc.stop()
    }
  }

  // ======================== 列名定义 ========================
  // 每个维度的输出列须与 chart_*.json 的字段一一对应，且统计口径一致：
  //   平均月薪 = 有效月薪中位数之和 / 有效样本数
  //   最低/最高月薪 = 有效月薪中位数的真实 min / max（不是平均值）
  //   中位月薪 / P90 = 对有效月薪中位数排序后取 50% / 90% 分位
  val regionColumns = Array("市", "岗位数", "平均月薪中位数", "最低月薪", "最高月薪", "中位月薪", "P90月薪")
  val eduColumns = Array("学历要求", "学历等级", "岗位数", "平均月薪中位数", "最低月薪", "最高月薪", "中位月薪")
  val expColumns = Array("经验要求", "岗位数", "平均月薪中位数", "最低月薪", "最高月薪", "中位月薪", "经验下限均值", "经验上限均值")
  val skillColumns = Array("skill", "岗位数", "平均月薪", "占比")
  val industryColumns = Array("公司领域", "岗位数", "平均月薪", "中位月薪", "公司数量")
  val salaryColumns = Array("薪资区间", "岗位数", "平均月薪")

  /** 分位数：对已升序排序的 Double 序列取 p 分位（线性插值，与 Python/numpy 一致） */
  def percentile(sorted: Array[Double], p: Double): Double = {
    if (sorted.isEmpty) return 0.0
    if (sorted.length == 1) return sorted(0)
    val pos = (sorted.length - 1) * p
    val lo = math.floor(pos).toInt
    val hi = math.ceil(pos).toInt
    if (lo == hi) sorted(lo) else sorted(lo) + (sorted(hi) - sorted(lo)) * (pos - lo)
  }

  /** 聚合容器：(月薪之和, 有效月薪样本数, 月薪数组缓冲, 岗位总数) */
  type MedAgg = (Double, Long, scala.collection.mutable.ArrayBuffer[Double], Long)

  /** 合并两个聚合容器 */
  def mergeMed(a: MedAgg, b: MedAgg): MedAgg = {
    a._3 ++= b._3
    (a._1 + b._1, a._2 + b._2, a._3, a._4 + b._4)
  }

  /** 从聚合容器生成 [平均, 最低, 最高, 中位] 四个薪资统计量 */
  def salaryStatsOf(agg: MedAgg): Array[String] = {
    val sorted = agg._3.sorted.toArray
    if (agg._2 == 0) Array("0.00", "0.00", "0.00", "0.00")
    else Array(
      f"${agg._1 / agg._2}%.2f", // 平均月薪
      f"${sorted.head}%.2f",     // 最低月薪（真实 min）
      f"${sorted.last}%.2f",     // 最高月薪（真实 max）
      f"${percentile(sorted, 0.5)}%.2f" // 中位月薪
    )
  }

  // ======================== 工具方法 ========================

  /** CSV 行切分：尊重双引号字段，字段内部的逗号与转义的 "" 不作为分隔符 */
  def splitCsvLine(line: String): Array[String] = {
    val out = scala.collection.mutable.ArrayBuffer[String]()
    val sb = new StringBuilder
    var inQuotes = false
    var i = 0
    while (i < line.length) {
      val c = line.charAt(i)
      if (inQuotes) {
        if (c == '"') {
          if (i + 1 < line.length && line.charAt(i + 1) == '"') { sb.append('"'); i += 1 }
          else inQuotes = false
        } else sb.append(c)
      } else {
        if (c == '"') inQuotes = true
        else if (c == ',') { out += sb.toString; sb.clear() }
        else sb.append(c)
      }
      i += 1
    }
    out += sb.toString
    out.toArray
  }

  /** 安全解析 Double */
  def safeDouble(row: Array[String], i: Int): Double = {
    if (i >= row.length) 0.0
    else {
      val v = row(i).trim
      if (v.isEmpty || v == "未知") 0.0
      else try v.toDouble catch { case _: NumberFormatException => 0.0 }
    }
  }

  /** 去除首尾所有 Unicode 空白（含 U+2002 等全角/特殊空格，String.trim 只清 <=0x20 的字符） */
  def trimAll(s: String): String = {
    val start = s.indexWhere(!Character.isWhitespace(_)) match {
      case -1 => s.length
      case x  => x
    }
    val end = s.lastIndexWhere(!Character.isWhitespace(_))
    if (end < start) "" else s.substring(start, end + 1)
  }

  /** 是否为有效值（非空非"未知"） */
  def isValid(s: String): Boolean = s != null && s.trim.nonEmpty && s.trim != "未知"

  /** 写 CSV 文件到 HDFS */
  def writeCSV(
    rdd: RDD[Array[String]],
    header: Array[String],
    sc: SparkContext,
    outputPath: String
  ): Unit = {
    val withHeader = sc.parallelize(Seq(header.mkString(",")))
      .union(rdd.map(_.mkString(",")))
    withHeader.coalesce(1).saveAsTextFile(outputPath)
  }

  // ======================== 数据清洗 ========================
  def cleanData(data: RDD[Array[String]], idx: String => Int): RDD[Array[String]] = {
    val iEdu = idx("学历要求")
    val iExp = idx("经验要求")
    val iSal = idx("薪资")
    val iSkill = idx("技能需求")
    val iWelfare = idx("福利待遇")
    val iMed = idx("月薪中位数")

    data
      .map(_.mkString("\u0001"))
      .distinct()
      .map(_.split("\u0001", -1))
      .map { row =>
        val cleaned = row.clone()
        if (cleaned(iEdu).trim == "" || cleaned(iEdu).trim == "未知") cleaned(iEdu) = "未知"
        if (cleaned(iExp).trim == "" || cleaned(iExp).trim == "未知") cleaned(iExp) = "未知"
        if (cleaned(iSal).trim == "" || cleaned(iSal).trim == "未知") cleaned(iSal) = "未知"
        if (cleaned(iSkill).trim == "" || cleaned(iSkill).trim == "未知") cleaned(iSkill) = ""
        if (cleaned(iWelfare).trim == "" || cleaned(iWelfare).trim == "未知") cleaned(iWelfare) = ""
        val med = safeDouble(cleaned, iMed)
        if (med < 0 || med > 500000) cleaned(iMed) = ""
        cleaned
      }
  }

  // ======================== 维度一：地区分析 ========================
  def regionAnalysis(data: RDD[Array[String]], idx: String => Int): RDD[Array[String]] = {
    val iCity = idx("市")
    val iMed = idx("月薪中位数")

    data
      .filter(row => isValid(row(iCity)))
      .map { row =>
        val med = safeDouble(row, iMed)
        val valid = med > 0
        (row(iCity).trim, (if (valid) med else 0.0, if (valid) 1L else 0L,
          if (valid) scala.collection.mutable.ArrayBuffer(med)
          else scala.collection.mutable.ArrayBuffer[Double](), 1L))
      }
      .reduceByKey(mergeMed)
      .map { case (city, agg) =>
        val s = salaryStatsOf(agg)
        val sorted = agg._3.sorted.toArray
        Array(city, agg._4.toString, s(0), s(1), s(2), s(3),
          f"${percentile(sorted, 0.9)}%.2f")
      }
      .sortBy(_(1).toLong, ascending = false)
  }

  // ======================== 维度二：学历分析 ========================
  def educationAnalysis(data: RDD[Array[String]], idx: String => Int): RDD[Array[String]] = {
    val iEdu = idx("学历要求")
    val iLevel = idx("学历等级")
    val iMed = idx("月薪中位数")

    data
      .filter(row => isValid(row(iEdu)))
      .map { row =>
        val level = if (row(iLevel).trim.isEmpty) "未知" else row(iLevel).trim
        val med = safeDouble(row, iMed)
        val valid = med > 0
        (row(iEdu).trim + "|" + level,
          (if (valid) med else 0.0, if (valid) 1L else 0L,
            if (valid) scala.collection.mutable.ArrayBuffer(med)
            else scala.collection.mutable.ArrayBuffer[Double](), 1L))
      }
      .reduceByKey(mergeMed)
      .map { case (key, agg) =>
        val parts = key.split("\\|", 2)
        val s = salaryStatsOf(agg)
        Array(parts(0), if (parts.length > 1) parts(1) else "未知",
          agg._4.toString, s(0), s(1), s(2), s(3))
      }
      .sortBy(_(2).toLong, ascending = false)
  }

  // ======================== 维度三：经验分析 ========================
  def experienceAnalysis(data: RDD[Array[String]], idx: String => Int): RDD[Array[String]] = {
    val iExp = idx("经验要求")
    val iMed = idx("月薪中位数")
    val iLow = idx("经验下限")
    val iHigh = idx("经验上限")

    // 聚合容器：(月薪之和, 有效月薪数, 月薪数组, 岗位总数, 经验下限之和, 经验上限之和, 经验样本数)
    type ExpAgg = (Double, Long, scala.collection.mutable.ArrayBuffer[Double], Long, Double, Double, Long)
    def merge(a: ExpAgg, b: ExpAgg): ExpAgg = {
      a._3 ++= b._3
      (a._1 + b._1, a._2 + b._2, a._3, a._4 + b._4,
        a._5 + b._5, a._6 + b._6, a._7 + b._7)
    }

    data
      .filter(row => isValid(row(iExp)))
      .map { row =>
        val med = safeDouble(row, iMed)
        val low = safeDouble(row, iLow)
        val high = safeDouble(row, iHigh)
        val hasMed = med > 0
        val hasExp = low > 0 || high > 0
        (row(iExp).trim, (
          if (hasMed) med else 0.0, if (hasMed) 1L else 0L,
          if (hasMed) scala.collection.mutable.ArrayBuffer(med)
          else scala.collection.mutable.ArrayBuffer[Double](), 1L,
          if (hasExp) low else 0.0, if (hasExp) high else 0.0,
          if (hasExp) 1L else 0L
        ))
      }
      .reduceByKey(merge)
      .map { case (exp, a) =>
        val sorted = a._3.sorted.toArray
        val avgMed = if (a._2 > 0) a._1 / a._2 else 0.0
        val minMed = if (a._2 > 0) sorted.head else 0.0
        val maxMed = if (a._2 > 0) sorted.last else 0.0
        val medMed = percentile(sorted, 0.5)
        val avgLow = if (a._7 > 0) a._5 / a._7 else 0.0
        val avgHigh = if (a._7 > 0) a._6 / a._7 else 0.0
        Array(exp, a._4.toString, f"$avgMed%.2f", f"$minMed%.2f", f"$maxMed%.2f",
          f"$medMed%.2f", f"$avgLow%.2f", f"$avgHigh%.2f")
      }
      .sortBy(_(6).toDouble, ascending = true)
  }

  // ======================== 维度四：技能分析 ========================
  def skillAnalysis(
    data: RDD[Array[String]],
    idx: String => Int,
    total: Long
  ): RDD[Array[String]] = {
    val iSkill = idx("技能需求")
    val iMed = idx("月薪中位数")

    data
      .filter(row => isValid(row(iSkill)))
      .map { row =>
        val skills = row(iSkill).split("\\|").map(trimAll).filter(_.length > 1)
        val med = safeDouble(row, iMed)
        // 聚合三元组：(有效月薪之和, 有效月薪数, 岗位总数)——平均只对有效薪资求
        skills.map(s => (s, (if (med > 0) med else 0.0, if (med > 0) 1L else 0L, 1L)))
      }
      .flatMap(a => a)
      .reduceByKey { (a, b) => (a._1 + b._1, a._2 + b._2, a._3 + b._3) }
      .map { case (skill, agg) =>
        Array(
          skill,
          agg._3.toString,
          if (agg._2 > 0) f"${agg._1 / agg._2}%.2f" else "0.00",
          f"${agg._3.toDouble / total * 100}%.2f"
        )
      }
      .sortBy(_(1).toLong, ascending = false)
  }

  // ======================== 维度五：行业分析 ========================
  def industryAnalysis(data: RDD[Array[String]], idx: String => Int): RDD[Array[String]] = {
    val iIndustry = idx("公司领域")
    val iMed = idx("月薪中位数")
    val iCompany = idx("公司")

    // 聚合容器：(月薪之和, 有效月薪数, 月薪数组, 岗位总数, 公司集合)
    type IndAgg = (Double, Long, scala.collection.mutable.ArrayBuffer[Double], Long,
      scala.collection.mutable.HashSet[String])
    def merge(a: IndAgg, b: IndAgg): IndAgg = {
      a._3 ++= b._3
      a._5 ++= b._5
      (a._1 + b._1, a._2 + b._2, a._3, a._4 + b._4, a._5)
    }

    data
      .filter(row => isValid(row(iIndustry)))
      .map { row =>
        val med = safeDouble(row, iMed)
        val hasMed = med > 0
        val comp = row(iCompany).trim
        val compSet = scala.collection.mutable.HashSet[String]()
        if (isValid(comp)) compSet += comp
        (row(iIndustry).trim, (
          if (hasMed) med else 0.0, if (hasMed) 1L else 0L,
          if (hasMed) scala.collection.mutable.ArrayBuffer(med)
          else scala.collection.mutable.ArrayBuffer[Double](),
          1L, compSet
        ))
      }
      .reduceByKey(merge)
      .map { case (industry, a) =>
        val sorted = a._3.sorted.toArray
        val avgMed = if (a._2 > 0) a._1 / a._2 else 0.0
        val medMed = percentile(sorted, 0.5)
        Array(
          industry,
          a._4.toString,
          f"$avgMed%.2f",
          f"$medMed%.2f",
          a._5.size.toString // 去重后的公司数量
        )
      }
      .sortBy(_(1).toLong, ascending = false)
  }

  // ======================== 维度六：薪资分析 ========================
  def salaryAnalysis(data: RDD[Array[String]], idx: String => Int): RDD[Array[String]] = {
    val iMed = idx("月薪中位数")

    data
      .map { row =>
        val med = safeDouble(row, iMed)
        val bucket =
          if (med == 0) "未知"
          else if (med <= 5000) "5k及以下"
          else if (med <= 10000) "5-10k"
          else if (med <= 15000) "10-15k"
          else if (med <= 20000) "15-20k"
          else if (med <= 30000) "20-30k"
          else if (med <= 50000) "30-50k"
          else "50k以上"
        (bucket, (med, 1L))
      }
      .reduceByKey { (a, b) => (a._1 + b._1, a._2 + b._2) }
      .map { case (bucket, agg) =>
        Array(
          bucket,
          agg._2.toString,
          if (agg._2 > 0) f"${agg._1 / agg._2}%.2f" else ""
        )
      }
  }

  // ======================== ECharts 可视化数据导出 ========================
  def exportChart(
    rdd: RDD[Array[String]],
    filename: String,
    sc: SparkContext,
    outputPath: String,
    header: Array[String]
  ): Unit = {
    val rows = rdd.collect()

    val sb = new StringBuilder
    sb.append("[")
    for (i <- rows.indices) {
      val row = rows(i)
      sb.append("{")
      for (j <- 0 until row.length) {
        if (j > 0) sb.append(",")
        val colName = if (j < header.length) header(j) else s"col$j"
        val valStr = if (row(j).isEmpty) "null" else {
          try row(j).toDouble.toString
          catch {
            case _: NumberFormatException =>
              // 先转义反斜杠再转义双引号，避免 IC\MOS 这类值产生非法 JSON
              "\"" + row(j).replace("\\", "\\\\").replace("\"", "\\\"") + "\""
          }
        }
        sb.append("\"").append(colName).append("\":").append(valStr)
      }
      sb.append("}")
      if (i < rows.length - 1) sb.append(",")
    }
    sb.append("]")

    val json = sb.toString
    sc.parallelize(Seq(json)).coalesce(1)
      .saveAsTextFile(s"$outputPath/$filename")
    println(s"  $filename 已导出 (${rows.length} 条)")
  }

  // ======================== 汇总报告 ========================
  def generateSummaryReport(
    totalRecords: Long,
    region: RDD[Array[String]],
    edu: RDD[Array[String]],
    exp: RDD[Array[String]],
    skill: RDD[Array[String]],
    industry: RDD[Array[String]],
    salary: RDD[Array[String]],
    sc: SparkContext,
    outputPath: String
  ): Unit = {
    val topCities = region.collect().take(5).map(r => s"${r(0)}(${r(1)})").mkString(", ")
    val topEdu = edu.collect().take(3).map(r => s"${r(0)}(${r(2)})").mkString(", ")
    val topExp = exp.collect().take(3).map(r => s"${r(0)}(${r(1)})").mkString(", ")
    val topSkills = skill.collect().take(5).map(r => s"${r(0)}(${r(1)})").mkString(", ")
    val topIndustry = industry.collect().take(5).map(r => s"${r(0)}(${r(1)})").mkString(", ")
    val salaryDist = salary.map(r => s"${r(0)}:${r(1)}").collect().mkString(", ")

    val report = Seq(
      "==========================================================",
      "  Boss 直聘求职岗位大数据分析 - 汇总报告 (RDD 版)",
      "==========================================================",
      s"分析日期: " + new java.text.SimpleDateFormat("yyyy-MM-dd HH:mm:ss").format(new java.util.Date()),
      s"数据总量: $totalRecords 条",
      "",
      "--- 地区分析 ---",
      s"覆盖城市数: ${region.count()}",
      s"Top5城市: $topCities",
      "",
      "--- 学历分析 ---",
      s"学历层次数: ${edu.count()}",
      s"最常见学历: $topEdu",
      "",
      "--- 经验分析 ---",
      s"经验档次数: ${exp.count()}",
      s"最常见经验: $topExp",
      "",
      "--- 技能分析 ---",
      s"去重技能数: ${skill.count()}",
      s"Top5技能: $topSkills",
      "",
      "--- 行业分析 ---",
      s"领域数: ${industry.count()}",
      s"Top5领域: $topIndustry",
      "",
      "--- 薪资分布 ---",
      s"薪资区间: $salaryDist"
    ).mkString("\n")

    println("\n" + report)
    sc.parallelize(Seq(report)).coalesce(1)
      .saveAsTextFile(s"$outputPath/summary_report.txt")
    println("汇总报告已写回 HDFS: summary_report.txt")
  }
}

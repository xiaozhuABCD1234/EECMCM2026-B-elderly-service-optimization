// ============================================================
// 2026年EECMCM B题  嵌入式社区养老服务站的建设与优化
// ============================================================

// ============================================================
// preamble.typ — 页面设置、字体、全局样式、辅助宏
// ============================================================

#import "@preview/codly:1.3.0": codly, codly-init
#show: codly-init.with()
#codly(
  number-format: n => str(n),
  zebra-fill: luma(245),
  stroke: 0.4pt + luma(200),
  display-icon: false,
  languages: (
    python: (name: "Python", color: rgb("#3776AB")),
  ),
)

// --- 字体设置 ---
#set text(
  font: ("FangSong_GB2312", "STSong", "Songti SC", "LiSong Pro", "STFangsong"),
  size: 12pt,
  lang: "zh",
)

// --- 段落设置 ---
#set par(
  justify: true,
  leading: 0.7em,
  first-line-indent: (amount: 2em, all: true),
)

// --- 标题编号 ---
#set heading(
  numbering: "1.1",
)

#show heading: set block(above: 1.2em, below: 0.4em)

#show heading: it => {
  set text(font: ("STHeiti", "Heiti SC", "Heiti TC", "PingFang SC", "Hiragino Sans GB"))
  it
}

// --- 一级标题（居中） ---
#show heading.where(level: 1): set align(center)

// --- 图表编号 ---
#set figure(
  gap: 6pt,
  numbering: "1.1",
)

// --- 图表题注 ---
#show figure.caption: set text(size: 10pt)

// --- 表格样式 ---
#set table(
  fill: (_, y) => if calc.odd(y) { luma(245) } else { none },
  stroke: 0.5pt + luma(180),
  align: center + horizon,
  inset: 4pt,
)

#show table: set text(size: 10pt)

// --- 代码块样式 ---
#show raw: set text(font: ("Maple Mono NF", "Menlo", "Courier"), size: 9pt)

// --- 辅助函数 ---
// 带编号的图片（自动编号）
#let fig-img(path, caption, width: 100%) = {
  figure(
    image(path, width: width),
    caption: caption,
    supplement: "图",
  )
}

// 带编号的表格（自动编号）
#let fig-tbl(body, caption) = {
  figure(
    body,
    caption: caption,
    supplement: "表",
    // placement: auto,
  )
}

// 引用公式标签: @eq:xxx
// 引用图表标签: @fig:xxx / @tbl:xxx
// 引用文献: @cite:xxx

// --- 公式编号 ---
#set math.equation(numbering: "(1.1)")
#show math.equation: set block(above: 0.5em, below: 0.5em)

// --- 摘要页不设页眉 ---
#let abstract-page(body) = {
  set page(header: none, numbering: none)
  body
  set page(numbering: "1")
}


// ============================================================
// 封面页
// ============================================================
#page(header: none, numbering: none)[
  #v(1fr)
  #align(center)[
    #set text(size: 22pt, weight: "bold", font: ("STHeiti", "Heiti TC"))
    嵌入式社区养老服务站的建设与优化
  ]
  #v(1.5cm)
  #align(center)[
    #set text(size: 14pt)
    2026年EECMCM B题
  ]
  #v(0.5cm)
  #align(center)[
    #set text(size: 12pt)
    嵌入式社区养老服务站的建设与优化问题
  ]
  #v(1fr)
]

#pagebreak()

#page(header: none, numbering: none)[
  #set text(size: 11pt)
  #v(3cm)
  #align(center)[
    #set text(size: 12pt, weight: "bold")
    摘要
  ]
  #v(0.3em)

  本文针对嵌入式社区养老服务站的建设与优化问题，建立了人口预测、选址优化、定价补贴三阶段数学模型，并进行了求解与分析。

  针对问题一，采用队列要素法（Cohort-Component Method）预测10个小区未来5年的老年人口结构。
  模型考虑了死亡率（5%）、健康状态转移（自理→半失能4.5%、半失能→失能10%）以及新进老年人口（年增长率7%）三个核心过程。
  在第5年末，10个小区老年人口总数从基准年的6864人增长至7578人，增长率为10.4%。
  在此基础上，结合各类型老人的人均服务需求数据和收入消费约束，计算得到理论服务需求与约束后实际需求。

  针对问题二，构建双层规划模型。外层通过枚举法在120万元建设预算约束下搜索最优的站址—规模组合（共搜索约15,208种可行配置，组合学上限约5万种）；
  内层采用用户均衡分配（User Equilibrium）模拟各小区对服务站的自主选择行为，以加权满意度（0.5×覆盖率+0.5×平均满意度）为目标。
  满意度由距离满意度 $S_1$（分段函数，1000m为服务半径上限）、响应满意度 $S_2$（分段函数，反映站点负荷率）
  和价格满意度 $S_3$（基于当前营收价与基准价的比例取 $S_3=0.6$）构成。
  得到最优方案为：B小区建设大型站（45万）、C小区建设中型站（32万）、I小区建设中型站（32万），总计109万元。
  该方案覆盖81.7%的老年人口，综合目标值为0.742，平均满意度0.668。
  为验证最优性，还实现了贪心分配、模拟退火（SA）和整数线性规划（ILP）三种对照算法，结果一致，确认全局最优。

  针对问题三，在固定选址方案基础上，引入政府补贴机制（2元/人次），
  在利润率 $[0\%, 8\%]$ 的约束下最大化加权满意度 $S = 0.2S_1 + 0.3S_2 + 0.5S_3$。
  其中价格满意度 $S_3$ 的基准价为附件2中的单次服务直接支出，
  采用二分搜索结合枚举法求解各站各项服务的最优定价。
  结果表明，各站均将上门护理服务提价至基准价的1.5倍（$S_3=0.6$），其余服务维持基准价（$S_3=1.0$），
  加权价格满意度保持在0.97左右，综合满意度为0.81—0.90，各站利润率在0.33%—1.34%之间。

  #v(0.8em)
  *关键词*：嵌入式养老；队列要素法；选址优化；用户均衡；定价策略
]

#pagebreak()

// ============================================================
// 目录
// ============================================================
#outline(title: [目录], depth: 3)

#pagebreak()

#counter(page).update(1)

// --- 正文页脚：页码（底部居中） ---
#set page(footer: context {
  align(center + horizon, text(size: 9pt, numbering("1", counter(page).get().first())))
})

// ============================================================
// 1. 问题重述
// ============================================================
= 问题重述

== 背景
随着我国人口老龄化进程的不断加速，社区养老服务的需求日益迫切。
嵌入式社区养老服务站作为一种新型养老模式，通过在居民小区内嵌入小型化、专业化的养老服务机构，
就近为老年人提供助餐、日间照料、上门护理、康复理疗、助浴和紧急救助等多样化服务。
然而，如何合理选址布点、确定服务站规模、制定服务价格，以实现资源的最优配置，是亟需解决的关键问题。

== 问题要求
本题以某城市10个居民小区为研究对象，已知各小区老年人口结构、人均收入水平、小区间距离等基础数据，
要求解决以下三个问题：
+ 预测未来5年各小区老年人口规模与结构变化，并计算理论服务需求与收入约束后的实际需求。
+ 在120万元建设预算约束下，选择服务站建设位置与规模，最大化服务覆盖率和居民满意度的加权组合，并设计求解算法、分析时间复杂度。
+ 在上题选址方案基础上，制定各服务站的服务价格与补贴策略，在政府利润率管控下最大化综合满意度。

// ============================================================
// 2. 问题分析
// ============================================================
= 问题分析

== 对问题一的分析
预测10个小区未来5年老年人口结构变化——队列要素法递推。
结合人均服务需求计算理论需求，引入收入消费上限（自理20%/半失25%/失30%）得到约束后实际需求。
紧急救助为免费项目不受削减。
== 对问题二的分析
设施选址—分配问题。外层穷举所有满足120万预算的站点-规模组合（~1.5万种可行配置），
内层采用用户均衡（最佳响应动态）模拟各小区自主选站行为。
目标为0.5×覆盖率+0.5×平均满意度，满意度由S1距离+S2响应+S3价格（取0.6）加权合成。
另实现贪心/SA/ILP三种对照算法验证全局最优性。
== 对问题三的分析
固定Q2选址方案，对5项非紧急服务优化定价。政府补贴2元/人次，
利润率约束[0%,8%]下最大化综合满意度S=0.2S₁+0.3S₂+0.5S₃。
先二分搜索统一乘数，不满足时枚举4^5=1024种离散价格组合。
== 对问题四的分析
三组灵敏度场景重跑Q2+Q3：
+ 人口参数变化；
+ 运营成本+20%；
+ 预算增至140万。
对比覆盖率、满意度、利润、补贴的变化，评估方案的鲁棒性。

// ============================================================
// 3. 模型假设
// ============================================================
= 模型假设

- 假设一：老年人口死亡率在预测期内保持5%不变，不随年龄结构变化而调整。
- 假设二：健康状态转移概率（自理→半失能4.5%、半失能→失能10%）在5年内保持恒定。
- 假设三：新进入老年（满60岁）的人口比例为上一年老年总人口的7%，且新进人口仅进入自理状态。
- 假设四：各服务站的建设成本和运行维护成本在规划期内保持不变，不考虑通货膨胀。
- 假设五：老年人优先选择满意度最高的服务站接受服务（用户均衡假设）。
- 假设六：服务站的日服务能力上限固定，超出部分由老年人自行承担排队或拒接后果。
- 假设七：每人每月消费上限比例自理老人为20%、半失能25%、失能30%，超出的服务需求被抑制。
- 假设八：服务站折旧年限统一为20年，采用直线折旧法。
- 假设九：政府补贴标准为2元/人次，且每种规模服务站设有每日补贴上限。


// ============================================================
// 4. 符号说明
// ============================================================
= 符号说明

#fig-tbl(
  table(
    columns: (auto, auto, 1fr),
    table.header[符号][单位][说明],
    [$S, H, D$], [人], [自理、半失能、失能老人数量],
    [$d$], [—], [老年人口年死亡率（5%）],
    [$p_1, p_2$], [—], [自理→半失能、半失能→失能年转移概率],
    [$r$], [—], [新进老年人口比例（7%）],
    [$C_k$], [万元], [规模$k$站点的建设成本],
    [$Q_k$], [人次/日], [规模$k$站点的日服务能力上限],
    [$M_k$], [元/日], [规模$k$站点的日均管理成本],
    [$B$], [万元], [建设总预算上限（120万元）],
    [$d_(i j)$], [m], [小区$i$到站点$j$的距离],
    [$S_1$], [—], [距离满意度（分段函数）],
    [$S_2$], [—], [响应满意度（分段函数）],
    [$S_3$], [—], [价格满意度（分段函数）],
    [$w_1, w_2, w_3$], [—], [满意度权重（0.2, 0.3, 0.5）],
    [$rho_j$], [—], [站点$j$的负荷率（实际/能力）],
    [$I_i$], [元/月], [小区$i$的人均月收入],
    [$lambda_k$], [—], [类型$k$老人的消费上限比例],
    [$pi_j$], [—], [站点$j$的利润率],
    [$pi_("max")$], [—], [利润率上限（8%）],
    [$r_{j k}$], [次/人·月], [类型$k$老人对服务$j$的人均月需求],
    [$c_j$], [元/次], [服务$j$的单次定价],
    [$c_s^("dir")$], [元/次], [服务$s$的单次直接支出],
    [$V$], [人次], [服务需求，下标$V_("theory")$为理论值，$V_("eff")$为有效值],
    [$"Cap"(i,k)$], [元/月], [小区$i$类型$k$老人的月消费上限],
    [$R_j, C_j^("dir"), G_j, M_j, D_j$], [元/年], [站点$j$的年营收、直接支出、补贴、管理成本、折旧],
  ),
  [符号说明],
) <tbl:notation>

// ============================================================
// 五、模型的建立与求解
// ============================================================
= 模型的建立与求解

// ============================================================
// 5.1 人口预测模型（队列要素法）
// ============================================================
== 人口预测模型

=== 队列要素法

本问题本质上是一个具有开放人口（新老年流入）和单向健康状态转移（自理→半失能→失能）的离散时间人口动态系统。经典的人口预测方法包括 Leslie 矩阵模型 @leslie1945 和多区域多状态人口预测模型 @rogers1975，本模型可视为两者在特殊状态空间下的结合。

将老年人口的健康状态划分为三个互斥类别：状态 1（自理，记为 $S$）、状态 2（半失能，记为 $H$）、状态 3（失能，记为 $D$）。死亡作为隐含吸收态，退出系统。根据题目条件，状态转移方向为 $S arrow H arrow D$ 的级联单向结构，不存在逆向恢复。

定义年转移矩阵 $bold(M) in RR^(3 times 3)$，使得行向量 $bold(v)(t)=[S(t), H(t), D(t)]$ 左乘 $bold(M)$ 后得到转移与自然死亡后的存活人数分布。$bold(M)$ 的元素 $m_(i j)$ 表示状态 $i$ 的老人一年后处于状态 $j$ 的概率：

$ bold(M) = mat(1-d-p_1, p_1, 0; 0, 1-d-p_2, p_2; 0, 0, 1-d) $ <eq:cohort-matrix>

其中，每行之和有 $1-d < 1$，差额部分为自然死亡概率。由于失能不能恢复，$bold(M)$ 为下三角形式（转置视角为上三角），体现了"疾病—死亡"模型的不可逆性。

对于小区 $i$，第 $t$ 年末至第 $t+1$ 年末的递推分两步。

步骤一：转移与死亡：

$ bold(v)'_i (t+1) = bold(v)_i (t) dot bold(M) $ <eq:cohort-step1>


步骤二：新增流入：

$ S_i (t+1) = S'_i (t+1) + r dot T_i (t) $ <eq:cohort-step2>

其中 $T_i (t)=S_i (t)+H_i (t)+D_i (t)$ 为小区 $i$ 第 $t$ 年初的老年人口总数。新进老人直接进入自理状态，不承受当年度死亡率和转移率的削减 @wang2018。

将两步合并，可写为如下紧凑的矩阵形式：

$ mat(S_i (t+1); H_i (t+1); D_i (t+1)) = mat(1-d-p_1+r, r, r; p_1, 1-d-p_2, 0; 0, p_2, 1-d) mat(S_i (t); H_i (t); D_i (t)) $ <eq:cohort-compact>

展开为分量形式，即离散时间下的递推方程：

$ S_(t+1) & = S_t (1-d)(1-p_1) + r (S_t + H_t + D_t) $ <eq:cohort-S>
$ H_(t+1) & = S_t (1-d) p_1 + H_t (1-d)(1-p_2) $ <eq:cohort-H>
$ D_(t+1) & = H_t (1-d) p_2 + D_t (1-d) $ <eq:cohort-D>

其中，$S_t, H_t, D_t$ 分别为第 $t$ 年初的自理、半失能、失能老人数；
$d=0.05$ 为年死亡率；$p_1=0.045$ 为自理转半失能概率；$p_2=0.10$ 为半失能转失能概率；
$r=0.07$ 为新进老年人口比例。

=== 人口预测结果

#fig-img(
  "../data/results/figures/q1_r1_pop_trend_by_type.pdf",
  [10个小区5年三类老年人口变化趋势],
  width: 70%,
) <fig:pop-trend>

#fig-img(
  "../data/results/figures/q1_r2_yr5_community_structure.pdf",
  [第5年各小区老年人口结构（堆叠柱状图）],
  width: 70%,
) <fig:yr5-structure>

#fig-img(
  "../data/results/figures/q1_r7_pop_heatmap_5yr.pdf",
  [第1年至第5年末各小区各类老人数量（热力图）],
  width: 80%,
) <fig:pop-heatmap-5yr>

=== 理论服务需求预测

理论服务需求不考虑消费能力和服务半径约束，仅根据附件2中每类老人各项服务的月均需求次数标准，与5.1.2节预测的各类老人人数直接相乘。

对小区 $i$、服务 $j$、老人类型 $k$，第5年末理论月需求次数为：

$ D_("theory")(i,j,k) = N(i,k) times r_(j k) $ <eq:theoretical-demand>

其中 $N(i,k)$ 为小区 $i$ 类型 $k$ 的老人数量，$r_(j k)$ 为类型 $k$ 老人对服务 $j$ 的人均月需求次数。

#fig-tbl(
  table(
    columns: (auto, auto, auto, auto),
    table.header[服务项目][自理][半失能][失能],
    [助餐], [14.0], [20], [22],
    [日间照料], [8.0], [14], [18],
    [上门护理], [0.0], [6], [12],
    [康复理疗], [2.0], [4], [6],
    [助浴], [0.0], [2], [4],
    [紧急救助], [0.15], [1], [3],
  ),
  [各类型老人人均月服务需求（次数/月）],
) <tbl:demand-per-capita>

为直观对比三类老人在各项服务上的需求差异，图 @fig:demand-by-type 给出了第5年末全区按老人类型划分的理论月服务需求构成。

#fig-img(
  "../data/results/figures/q1_r4_demand_by_elder_type.pdf",
  [第5年末全区按老人类型划分的理论月服务需求构成],
  width: 100%,
) <fig:demand-by-type>

=== 消费约束下实际需求预测

附件2规定了各类型老人的消费上限比例 $lambda_k$（自理20%、半失能25%、失能30%），若理论费用超限则等比例削减各付费服务需求。紧急救助为公益免费项目（价格 $c_6 = 0$），不计入消费约束。

首先计算每类老人的人均理论月消费金额（仅计前5项付费服务）：

$ C_("theory")(k) = sum_(j=1)^5 r_(j k) times c_j $ <eq:theory-consumption>

代入 $r_(j k)$ 与单次服务价格 $c_j$ 数据（$c_1=10$, $c_2=15$, $c_3=24$, $c_4=20$, $c_5=25$）得：

$ C_("theory")("自理")=356 "元" , \
C_("theory")("半失能")=822 "元" , \
C_("theory")("失能")=1208 "元" $

对小区 $i$、类型 $k$ 的老人，消费上限为：

$ "Cap"(i,k) = I_i times lambda_k $ <eq:consumption-cap>

其中 $I_i$ 为小区 $i$ 的人均月收入。若 $C_("theory")(k) > "Cap"(i,k)$，则削减比例为：

$ "scale" = ("Cap"(i,k)) / (C_("theory")(k)) $ <eq:scale>

付费服务需求按 scale 等比例缩放，紧急救助不受影响；否则全部保留。最后四舍五入取整。

按理论消费与各小区收入对比，约束触发情况如下：

（1）自理老人：人均月消费356元。所有小区收入的20%均大于等于540元（F小区最低，$2700 times 20% = 540$），故全区自理老人在消费约束下均不受限。

（2）半失能老人：人均月消费822元。B区（$3100 times 25% = 775$）、D区（$2900 times 25% = 725$）、F区（$2700 times 25% = 675$）、H区（$3000 times 25% = 750$）、J区（$3200 times 25% = 800$）共5个小区触发约束。

（3）失能老人：人均月消费1208元。所有小区收入的30%均小于等于1140元（C区最高，$3800 times 30% = 1140$），故全区失能老人在消费约束下100%受限。

消费约束后各小区月服务需求总量如表 @tbl:constrained-demand 所示。

#fig-tbl(
  table(
    columns: (auto, auto, auto, auto, auto, auto, auto, auto),
    table.header[小区][助餐][日间照料][上门护理][康复理疗][助浴][紧急救助][合计],
    [A], [12470], [8057], [2108], [2240], [703], [584], [26162],
    [B], [10362], [6696], [1751], [1862], [584], [525], [21780],
    [C], [16465], [10712], [2944], [2996], [981], [761], [34859],
    [D], [9015], [5793], [1452], [1604], [484], [465], [18813],
    [E], [13824], [8967], [2412], [2501], [804], [655], [29163],
    [F], [7599], [4838], [1123], [1329], [375], [384], [15648],
    [G], [15305], [9938], [2693], [2775], [898], [720], [32329],
    [H], [9526], [6112], [1513], [1689], [504], [467], [19811],
    [I], [12842], [8301], [2179], [2308], [726], [611], [26967],
    [J], [11283], [7266], [1853], [2014], [617], [536], [23569],
  ),
  [第5年末各小区月服务需求总量（取整，次/月）],
) <tbl:constrained-demand>

// ============================================================
// 5.2 选址与规模优化模型（双层规划）
// ============================================================
== 选址与规模优化模型

=== 问题分析
本问题是一个典型的设施选址—分配问题（Location-Allocation Problem）@cooper1963 @drezner1995。
决策变量包括：\
（1）在哪些小区建设服务站； \
（2）各站点的规模等级（小型/中型/大型）；\
（3）各小区选择哪个服务站接受服务。目标是在建设预算不超过120万元的约束下，
最大化服务覆盖率和居民满意度的加权组合。

=== 满意度函数定义

==== 距离满意度 $S_1$
距离满意度反映老年人前往服务站的便利程度，定义为距离 $d_(i j)$ 的分段函数：

$
  S_1(d_(i j)) = cases(
    1.00 & "," 0 < d_(i j) <= 300, // 步行可达
    0.90 & "," 300 < d_(i j) <= 500, // 较短距离
    0.75 & "," 500 < d_(i j) <= 650, // 中等距离
    0.60 & "," 650 < d_(i j) <= 1000, // 较长距离
    0.0 & "otherwise" // 超出服务半径
  )
$ <eq:s1-dist>

当距离超过1000m时，$S_1=0$，即服务半径上限为1000m。

==== 响应满意度 $S_2$
响应满意度反映服务站负荷对服务质量的影响，定义为站点日负荷率 $rho_j$ 的分段函数：

$
  S_2(rho_j) = cases(
    1.00 & "," rho_j <= 0.60, // 低负荷，响应快
    0.93 & "," 0.60 < rho_j <= 0.75,
    0.85 & "," 0.75 < rho_j <= 0.85,
    0.72 & "," 0.85 < rho_j <= 0.95,
    0.60 & "," 0.95 < rho_j <= 1.00,
    0.0 & "otherwise" // 超负荷
  )
$ <eq:s2-response>

其中 $rho_j = V_("theory") / Q_k$，$Q_k$ 为规模 $k$ 站点的日服务能力上限。

==== 价格满意度 $S_3$

价格满意度反映老年人对服务价格水平的接受程度，定义为实际定价 $p_j$ 相对于基准价 $p_j^0$ 的分段函数：

$
  S_3(p_j) = cases(
    1.00 & "," p_j / p_j^0 <= 1.00,
    0.90 & "," 1.00 < p_j / p_j^0 <= 1.10,
    0.75 & "," 1.10 < p_j / p_j^0 <= 1.20,
    0.60 & "," 1.20 < p_j / p_j^0,
  )
$ <eq:s3-price>

取值区间为 $[0.6, 1.0]$，低于0.6的取值被截断至0.6。基准价 $p_j^0$ 为附件2中各项服务的单次直接支出（详见 @tbl:demand-per-capita 后的定价数据）。

在本问题（Q2）中，附件2的营收数据显示各服务项目的现行定价为直接支出的1.22—1.25倍，对照式 @eq:s3-price 属于"高溢价"级别（高出基准价20%以上），因此取 $S_3 = 0.6$。
问题三将在此基础上进一步优化定价以提高 $S_3$。

==== 综合满意度

根据附件5的评分规则，综合满意度由三个因素加权合成：

$ S = 0.2 times S_1 + 0.3 times S_2 + 0.5 times S_3 $ <eq:s-composite>

另外，题目规定实际有效服务人次等于理论需求人次乘以满意度 $S$。满意度通过影响有效服务人次改变了站点实际负荷率 $rho_j$，进而反馈影响 $S_2$，形成一个耦合反馈机制。本文通过用户均衡分配的迭代过程自然解决了这一耦合。

=== 双层规划模型
本问题采用双层规划（Bi-Level Programming）框架：

$ max F & = 0.5 times C + 0.5 times overline(S) $ <eq:blp-objective>

$ "s.t." & quad sum_(j in J) C_(k_j) <= B $ <eq:blp-budget>
$ & quad k_j in {1, 2, 3} $ <eq:blp-scale>
$ & quad i in I, j in J, d_(i j) <= D_("max") $ <eq:blp-distance>
$ & quad overline(S) = (1) / (|I_("cov")|) sum_(i in I_("cov")) S_i $ <eq:blp-avg-s>

其中 $J$ 为备选建站位置集合，$I$ 为小区集合，$I_("cov")$ 为被覆盖的小区集合，
$C$ 为覆盖率（被覆盖老年人口 / 总老年人口），$B = 120$ 万元为建设预算上限。

下层规划（用户均衡分配）@wardrop1952：每个小区独立选择能提供最高满意度的服务站，
通过30轮以内的最佳响应动态（Best-Response Dynamics）@friedman1971 求解固定点。

=== 求解算法
为实现高效求解，设计并实现了四种算法变体：

+ *穷举+用户均衡（主算法）*：外层枚举所有满足预算约束的 $("loc", "scale")$ 组合
  （共约15,208种可行配置）；内层采用用户均衡分配。
+ *穷举+贪心分配（对照基线）*：外层相同，内层采用最近站点贪心分配。
+ *模拟退火+用户均衡（SA）*：外层改用模拟退火搜索（5次重启），
  适用于更大规模场景，内层不变。
+ *穷举+整数线性规划（ILP）*：外层枚举前5个最优配置后，
  内层改用PuLP CBC求解器进行最大覆盖率整数线性规划精确求解。

==== 算法时间复杂度分析
主算法（穷举+用户均衡）的时间复杂度由外层枚举和内层分配两部分构成：

外层枚举的可行配置数量上限为：
$ sum_(n_s=0)^6 sum_(n_m=0)^3 sum_(n_l=0)^3 C_10^(n_s+n_m+n_l) approx 1.5 times 10^4 $

记 $N_("config") approx 1.5 times 10^4$，内层用户均衡对每个配置进行最多 $I = 30$ 轮迭代，
每轮迭代需为每个已建站小区计算满意度并分配最优站点，复杂度 $O(N K)$，
其中 $N=10$ 为小区数，$K <= 3$ 为站点数。故总时间复杂度为：

$ O(N_("config") I N K) = O(1.5 times 10^4 times 30 times 10 times 3) approx O(1.4 times 10^7) $

该复杂度在单机上可在数秒内完成，实测运行时间为0.6秒。

贪心分配算法将内层复杂度降为 $O(N K)$，总复杂度 $O(N_("config") N K)$，
实测0.39秒。SA算法将外层替换为模拟退火，每轮仅需评估一个配置，
可将复杂度降为 $O(I_("sa") I N K)$，其中 $I_("sa") = 500$ 为退火迭代次数，
实测0.59秒。ILP算法在最内层调用CBC求解器求解整数规划，求解时间最长，实测1.20秒。

=== 最优配置与结果
最优配置为：B小区建设大型站（45万元）、C小区建设中型站（32万元）、I小区建设中型站（32万元），
总计109万元，剩余11万元。该方案覆盖A、B、C、D、G、H、I、J共8个小区，
小区E和F因超出所有可达站点的服务能力上限而未被覆盖。

需要指出的是，该方案与"B大型 + C中型 + G中型"的目标值完全相同（$F = 0.7424$），
二者为并列最优配置。本文选择 I 中型站作为报告方案，因为 I 站对 H 小区的距离满意度（0.60）
优于 G 站对 H 小区的距离满意度，在后续定价优化中表现略佳。

各小区的分配方案与满意度得分如表 @tbl:optimal-solution 所示。

#fig-tbl(
  table(
    columns: (auto, auto, auto, auto, auto, auto, auto, auto),
    table.header[小区][自理][半失能][失能][分配站点][$S_1$][$S_2$][综合满意度],
    [A], [521], [151], [114], [B大型], [0.75], [0.60], [0.630],
    [B], [436], [129], [106], [B大型], [1.00], [0.60], [0.680],
    [C], [668], [199], [149], [C中型], [1.00], [0.72], [0.716],
    [D], [392], [115], [94], [B大型], [0.90], [0.60], [0.660],
    [E], [568], [168], [130], [—], [0.00], [0.00], [0.000],
    [F], [345], [101], [75], [—], [0.00], [0.00], [0.000],
    [G], [626], [185], [143], [I中型], [0.90], [0.60], [0.660],
    [H], [414], [123], [91], [C中型], [0.60], [0.72], [0.636],
    [I], [533], [160], [120], [I中型], [1.00], [0.60], [0.680],
    [J], [480], [140], [104], [B大型], [1.00], [0.60], [0.680],
  ),
  [最优方案的社区分配与满意度（$S_3=0.6$）],
) <tbl:optimal-solution>

#fig-img(
  "../data/results/figures/q2_p1_topology_assignment.pdf",
  [最优选址方案拓扑图（MDS坐标 + 1000m覆盖圈）],
  width: 70%,
) <fig:q2-topology>

#fig-img(
  "../data/results/figures/q2_p2_capacity_gap.pdf",
  [站点容量利用率与未覆盖小区需求分析],
  width: 75%,
) <fig:q2-capacity>

#fig-img(
  "../data/results/figures/q2_p3_satisfaction_profit.pdf",
  [各站点的满意度分解与利润分析],
  width: 80%,
) <fig:q2-profit>

各服务站年度利润（采用基准价、无政府补贴）如表 @tbl:q2-profit 所示。

#fig-tbl(
  table(
    columns: (auto, auto, auto, auto, auto, auto, auto),
    table.header[站点][规模][日服务人次][年营收（元）][年管理+折旧（元）][年直接支出（元）][年利润（元）],
    [B], [大型], [1980], [11,811,431], [1,628,500], [9,619,272], [563,659],
    [C], [中型], [1245], [7,458,945], [1,184,000], [6,070,821], [204,124],
    [I], [中型], [1315], [7,884,231], [1,184,000], [6,417,083], [283,147],
  ),
  [各站点的年度利润（问题二，$S_3=0.6$，无补贴）],
) <tbl:q2-profit>

=== 模型比较
四种算法变体均达到相同的最优目标值，验证了全局最优性。具体对比如表 @tbl:model-comp 所示。

#fig-tbl(
  table(
    columns: (auto, auto, auto, auto, auto),
    table.header[算法][目标值][覆盖率][满意度][耗时（秒）],
    [穷举+用户均衡], [0.7424], [81.7%], [0.668], [0.61],
    [穷举+贪心], [0.7424], [81.7%], [0.668], [0.39],
    [SA+用户均衡], [0.7424], [81.7%], [0.668], [0.59],
    [穷举+ILP], [0.7424], [81.7%], [0.668], [1.20],
  ),
  [四种算法变体的目标值与性能对比（$S_3=0.6$）],
) <tbl:model-comp>

#fig-img(
  "../data/results/figures/q2_p4_model_comparison.pdf",
  [四种算法的目标值分解对比],
  width: 70%,
)

#fig-img(
  "../data/results/figures/q2_p5_time_comparison.pdf",
  [四种算法的运行时间对比],
  width: 60%,
) <fig:q2-time>

四种算法均达到相同的目标值 $F = 0.742$（覆盖率81.7%、平均满意度0.668），
验证了该最优解的全局最优性。运行时间对比如图 @fig:q2-time 所示，
穷举+贪心最快（0.39秒），ILP最慢（1.20秒），均在可接受范围内。

// ============================================================
// 5.3 定价与补贴优化模型
// ============================================================
== 定价与补贴优化模型

=== 问题描述
在问题二确定的选址方案基础上，各服务站可对5项非紧急服务（助餐、日间照料、上门护理、
康复理疗、助浴）进行定价调整。紧急救助为免费服务，价格固定为0。
政府允许的利润率为 $[0\%, 8\%]$，并按2元/人次提供补贴。

=== 价格优化模型

==== 价格满意度 $S_3$

价格满意度 $S_3$ 的定义与问题二一致，即式 @eq:s3-price 所示的分段函数。

==== 加权满意度
在问题二的基础上引入价格满意度后，综合满意度更新为：

$ S = 0.2 times S_1 + 0.3 times S_2 + 0.5 times S_3 $ <eq:s3-composite>

且 $S$ 的取值被裁剪至 $[0.6, 1.0]$ 区间。

==== 利润约束
各站点的年利润率为：

$ pi_j = (R_j - C_j^("dir") + G_j - M_j - D_j) / (C_j^("dir") + M_j + D_j) $ <eq:profit-rate>

其中各变量的定义及数据来源如下：

+ *年营收 $R_j$*：$R_j = sum_(i in I_j) sum_(s in S) (V_(i s) times p_s)$，$V_(i s)$ 为小区 $i$ 对服务 $s$ 的年有效服务人次，$p_s$ 为服务 $s$ 的实际定价。
+ *年直接支出 $C_j^("dir")$*：$C_j^("dir") = sum_(i in I_j) sum_(s in S) (V_(i s) times c_s^("dir"))$，其中单次直接支出 $c_s^("dir")$ 来自附件2：助餐8元、日间照料12元、上门护理24元、康复理疗20元、助浴25元，紧急救助为0元。
+ *年补贴收入 $G_j$*：$G_j = min(N_j^("ne") times 2, Q_j^("sub") times 365)$，其中 $N_j^("ne")$ 为站点 $j$ 年非紧急服务总人次，政府补贴标准为2元/人次。每日补贴上限 $Q_j^("sub")$ 按规模分档：小型1000、中型1800、大型2600人次（附件3）。
+ *年管理成本 $M_j$*：按规模分档，小型2000元/日、中型3200元/日、大型4400元/日（附件3），$M_j = M_j^("daily") times 365$。
+ *年折旧成本 $D_j$*：采用20年直线折旧法、无残值，$D_j = C_j^("con") / 20$，其中 $C_j^("con")$ 为建设总投资。

此定义与经济学中"利润 = 营收 − 直接支出 + 补贴 − 固定成本"的标准口径一致，
题目原文中的"利润率"公式存在表述歧义，本文采用上述经济学解释以保证逻辑自洽。
约束条件为 $0 <= pi_j <= 8%$。

实际服务需求受满意度影响：$V_("eff") = V_("theory") times S$，
即满意度越高的站点，老年人愿意接受的服务次数也越多。

=== 求解方法
采用步进式求解策略：
1. 首先对所有非紧急服务使用统一价格倍数，通过二分搜索在 $[0, 1]$ 区间内降低定价以压缩利润至上限以内；
  若基准价处利润已低于下限，则转入步骤2。
2. 对5项服务在 $[1.0, 1.5]$ 区间内枚举4个离散价格水平（对应 $S_3$ 的4个分段），
  搜索满足利润率约束且最大化加权满意度的定价组合。
3. 若所有方案均超出利润上限，则选择最接近上限的方案。

=== 结果分析
三个服务站的最优定价、利润与补贴结果如表 @tbl:pricing-results 所示。

#fig-tbl(
  table(
    columns: (auto, auto, auto, auto, auto, auto, auto, auto),
    table.header[站点][上门护理定价（元）][年营收（元）][年补贴（元）][年利润（元）][利润率][$overline(S)$][$overline(S)_3$],
    [B], [36（1.50×）], [13,166,854], [949,000], [186,175], [1.34%], [0.846], [0.968],
    [C], [36（1.50×）], [8,251,910], [657,000], [29,104], [0.33%], [0.869], [0.967],
    [I], [36（1.50×）], [8,774,339], [657,000], [67,354], [0.72%], [0.853], [0.968],
  ),
  [各站点的最优定价与利润分析（其他服务均维持基准价即 $S_3=1.0$）],
) <tbl:pricing-results>

#fig-img(
  "../data/results/figures/q3_p1_price_comparison.pdf",
  [各站点服务项目的基准价与最优定价对比],
  width: 80%,
) <fig:q3-price>

#fig-img(
  "../data/results/figures/q3_p2_revenue_breakdown.pdf",
  [各站点年营收、成本、补贴与利润分解],
  width: 65%,
) <fig:q3-revenue>

#fig-img(
  "../data/results/figures/q3_p3_satisfaction_composition.pdf",
  [各小区加权满意度组成分解（$w_1S_1 + w_2S_2 + w_3S_3$）],
  width: 65%,
) <fig:q3-satisfaction>

#fig-img(
  "../data/results/figures/q3_p4_accessibility.pdf",
  [服务覆盖率与各类型老人满意度分析],
  width: 70%,
) <fig:q3-accessibility>

结果显示，三个服务站均选择将上门护理服务定价为基准价的1.5倍（36元/次，$S_3=0.6$），
其余服务维持基准价（$S_3=1.0$）。这种差异化定价策略的原因在于：上门护理的需求价格弹性较低
（失能和半失能老人对此服务具有刚性需求），且其直接支出（24元）与基准价之间的差额最大，
提价至1.5倍后每服务人次可获得12元的毛利，足以覆盖固定成本缺口。
加权价格满意度 $overline(S)_3$ 保持在0.967—0.968（仅上门护理一项为0.6分，其余均为1.0分）。

利润率方面，各站的利润率在0.33%—1.34%之间，符合"保本微利"的政策要求。
由于分母中包含了直接支出（占总成本90%以上），计算出的利润率显著低于仅以固定成本为分母的数值。
补贴收入方面，三个站点均达到了每日补贴上限（大型站2600元/日，中型站1800元/日），
总补贴额为226.3万元/年。

综合满意度方面，各被覆盖小区的综合满意度 $S$ 在0.81—0.90之间，
其中小区C因距离满意度较高（$S_1=1.0$）和响应满意度最佳（$S_2=0.72$）而获得最高满意度（0.899）。

// ============================================================
// 5.4 灵敏度分析
// ============================================================
== 灵敏度分析

=== 参数设定

为评估模型对关键参数的敏感性，分别改变三组参数后重新求解问题二和问题三：

+ *场景A（人口参数变化）*：将60+老人年增长率调整为8%（原7%），
  自理→半失能转移概率调整为5.5%（原4.5%），半失能→失能转移概率调整为9.5%（原10%）。
+ *场景B（成本变化）*：将日固定管理成本统一提高20%。
+ *场景C（预算调整）*：将建设总预算调整为140万元（原120万元）。

=== 结果分析

各场景的求解结果与基线的对比如表 @tbl:sensitivity 所示。

#fig-tbl(
  table(
    columns: (auto, auto, auto, auto, auto),
    table.header[指标][基线][人口参数变化][成本+20%][预算140万],
    [站点配置], [C中型\ I中型\ B大型], [A小型\ G大型\ I大型], [C中型\ I中型\ B大型], [A小型\ I中型\ G大型\ J大型],
    [建设成本（万元）], [109], [108], [109], [140],
    [覆盖率], [81.7%], [74.9%], [81.7%], [100.0%],
    [Q2 满意度], [0.668], [0.689], [0.668], [0.708],
    [Q3 $overline(S)$], [0.854], [0.872], [0.848], [0.891],
    [Q3 $overline(S)_3$], [0.968], [0.966], [0.956], [0.966],
    [Q3 年补贴（万元）], [226.3], [226.3], [226.3], [292.0],
    [Q3 年利润（万元）], [28.3], [39.4], [9.7], [42.2],
  ),
  [各灵敏度场景与基线的对比],
) <tbl:sensitivity>

#fig-img(
  "../data/results/figures/q4_scenario_comparison.pdf",
  [四个场景的覆盖率、满意度、利润与补贴对比],
  width: 80%,
) <fig:q4-comparison>

各场景的主要发现如下：

==== 场景A：人口参数变化

人口参数变化对选址结果影响显著。最优方案从基线的B大型+C中型+I中型
变为A小型+G大型+I大型，覆盖率从81.7%降至74.9%。
这是由于人口增长率和转移概率的变化改变了各小区的需求分布，
使部分社区的需求密度突破站点服务能力上限，导致整体覆盖能力下降。
利润方面略高于基线（39.4万 vs 28.3万），原因在于站点配置调整后总固定成本降低。

==== 场景B：成本变化

由于问题二的目标函数不涉及成本，$Q_2$ 的最优选址与基线完全一致。
成本变化的影响主要体现在 $Q_3$ 的定价优化中：管理成本增加20%后，
各站点的年利润从28.3万大幅降至9.7万（降幅65.8%）。
为弥补成本上涨，模型被迫将上门护理之外的其他服务提价，
加权价格满意度 $overline(S)_3$ 从0.968降至0.956。

==== 场景C：预算调整

预算从120万增至140万后，可以建设4个站点（A小型+I中型+G大型+J大型），
实现100%的社区覆盖率。新增站点使年补贴总额从226.3万增至292.0万，
年利润从28.3万升至42.2万。加权满意度 $overline(S)$ 提升至0.891，
说明增加预算投入在提升社会效益方面效果显著。

=== 模型鲁棒性评价

综合四个场景的对比可知：
+ 选址配置对人口参数和预算约束较敏感，但对运营成本不敏感（因 $Q_2$ 目标函数不包含成本项）；
+ 定价方案对各场景均有较好的适应能力，$S_3$ 保持0.96以上；
+ 覆盖率在人口参数变化场景下降至74.9%，说明当前设计方案在人口结构变异下的鲁棒性有待加强；
+ 成本上涨对利润冲击最大（降幅65.8%），建议在政府补贴机制中引入成本指数联动条款。

// ============================================================
// 六、模型评价
// ============================================================
= 模型评价

== 优点
+ *预测模型的严谨性*：队列要素法有成熟的人口学理论基础，递推过程清晰，易于解释和验证。
+ *选址优化方法的完备性*：采用穷举法遍历所有可行配置，配合用户均衡内层分配，确保了全局最优性；
  四种算法的一致性验证进一步增强了结果的可信度。
+ *定价模型的现实性*：综合考虑价格满意度、政府补贴和利润率约束，贴近实际运营场景；
  需求对满意度的反馈机制符合行为经济学原理。
+ *可视化的充分性*：15幅图表系统呈现了从原始数据到最终决策的全过程，直观支持结论。

== 缺点与改进方向
+ *假设刚性*：模型假设死亡率、转移率和收入水平在5年内恒定，未考虑突发公共卫生事件等外生冲击。
  灵敏度分析（第5.4节）显示，人口参数变化导致最优选址方案和覆盖率发生显著改变，
  说明模型对参数假设的偏离较为敏感，在实际应用中需定期校准关键参数。
+ *单一目标*：选址优化采用加权和形式，未显式处理帕累托前沿，其前沿形状和权衡关系有待进一步分析。
+ *静态规划*：模型采用一次性规划，未考虑分期建设和动态调整的可能性。
+ *求解近似性*：定价优化中统一乘数法采用连续二分搜索，但回退策略仅枚举4个离散价格水平（$S_3$分段函数的4个区间代表值），未在全连续空间上精确寻优，存在近似误差。

// ============================================================
// 七、结论
// ============================================================
= 结论

本文针对2026年EECMCM B题，建立了完整的嵌入式社区养老服务站建设与优化模型体系。
主要结论如下：

+ 人口预测显示，未来5年10个小区老年人口将从6864人增长至7578人（增长10.4%），
  其中失能老人增长最快（年均复合增长率约12.5%），对专业化养老服务的需求日益迫切。
  收入消费约束使实际需求较理论需求降低约15%—25%，半失能和失能老人受约束更为明显。

+ 选址优化得到最优方案为B（大型）+ C（中型）+ I（中型），
  总建设成本109万元，覆盖8个小区81.7%的老年人口，综合目标值0.742，
  四种算法验证了该方案的全局最优性。未覆盖的E、F小区因地理位置偏远、
  超出服务半径内所有站点的承载能力而无法被覆盖，建议未来增设站点予以解决。

+ 定价优化表明，在政府补贴机制下，各站采用差异化定价策略——上门护理定价为基准价的1.5倍
  （$S_3=0.6$），其余服务维持基准价（$S_3=1.0$），加权价格满意度保持在0.97左右。
  各站利润率在0.33%—1.34%之间，符合"保本微利"要求。
  灵敏度分析显示，该方案在人口参数和成本波动下均能维持较高的满意度水平，
  但对成本上涨的利润弹性较大，建议政府补贴机制引入成本指数联动条款。

综合来看，本研究为嵌入式社区养老服务站的建设规划提供了系统的定量分析框架和可操作的决策参考。

// ============================================================
// 附录：核心算法代码
// ============================================================
#pagebreak()
= 附录：核心算法代码

== 人口预测（队列要素法）

以下代码实现了问题一中的队列要素法递推预测。每年依次执行死亡率削减、
健康状态转移和新进老人加入三个步骤。新进老人直接进入自理状态，
不承受当年度死亡率和转移率削减（详见正文 §5.1 的人口学依据）。

```python
def predict_population(population, years=5, params=None):
    p = params or {}
    death_rate = p.get("death_rate", 0.05)
    new_rate = p.get("new_rate", 0.07)
    p_self_semi = p.get("self_to_semi", 0.045)
    p_semi_dis = p.get("semi_to_dis", 0.10)

    S = population["自理老人"].values.astype(float)
    H = population["半失能老人"].values.astype(float)
    D = population["失能老人"].values.astype(float)

    history = [{"year": 0, "S": S.copy(), "H": H.copy(), "D": D.copy()}]

    for t in range(1, years + 1):
        S_surv = S * (1 - death_rate)
        H_surv = H * (1 - death_rate)
        D_surv = D * (1 - death_rate)

        S_trans = S_surv * (1 - p_self_semi)
        H_trans = S_surv * p_self_semi + H_surv * (1 - p_semi_dis)
        D_trans = H_surv * p_semi_dis + D_surv

        new_elderly = new_rate * (S + H + D)
        S_next = S_trans + new_elderly
        H_next = H_trans
        D_next = D_trans
        S, H, D = S_next, H_next, D_next
        history.append({"year": t, "S": S.copy(),
                        "H": H.copy(), "D": D.copy()})

    end_item = history[years]
    return communities, history, end_item["S"], end_item["H"], end_item["D"]
```

=== 用户均衡分配

以下代码实现了问题二中用户均衡分配的最佳响应动态迭代过程。
Phase 1 按距离贪心地初始化分配，Phase 2 迭代至每小区选择满意度最高的服务站，
通过固定点迭代耦合 $S_2$（响应满意度）与站点负载率的反馈关系。

```python
def assign_user_equilibrium(
    communities, config, distance_matrix, daily_demand, max_iter=30
):
    n = len(communities)
    stations = {idx: size for idx, size in config}
    if not stations:
        return [-1] * n, {}, np.zeros(n), {}

    dist_matrix = distance_matrix.values
    station_list = list(stations.keys())
    cap = {i: DAILY_CAP[stations[i]] for i in station_list}

    # ---- Phase 1: 初始分配（贪心·距离优先） ----
    neighborhood = {}
    for j in range(n):
        candidates = [
            (i, dist_matrix[j][i]) for i in station_list
            if dist_matrix[j][i] <= MAX_DIST
        ]
        candidates.sort(key=lambda x: x[1])
        neighborhood[j] = [c[0] for c in candidates]

    remaining_cap = {i: DAILY_CAP[stations[i]] for i in station_list}
    assignment = [-1] * n
    station_loads = {i: 0.0 for i in station_list}

    for j in sorted(range(n), key=lambda j: daily_demand[j], reverse=True):
        for i in neighborhood[j]:
            if remaining_cap[i] >= daily_demand[j]:
                assignment[j] = i
                remaining_cap[i] -= daily_demand[j]
                station_loads[i] += daily_demand[j]
                break

    # ---- Phase 2: 迭代至用户均衡 ----
    s2_vals = {i: s2_response(station_loads[i] / cap[i])
               for i in station_list}

    for _ in range(max_iter):
        switched = False
        for j in range(n):
            assigned_i = assignment[j]
            if assigned_i < 0:
                continue
            s1_current = s1_distance(dist_matrix[j][assigned_i])
            sat_current = W1 * s1_current + W2 * s2_vals[assigned_i] + W3 * 0.6
            best_i, best_sat = assigned_i, sat_current
            for i in station_list:
                if i == assigned_i:
                    continue
                d = dist_matrix[j][i]
                if d > MAX_DIST:
                    continue
                new_load = station_loads[i] + daily_demand[j]
                if new_load > cap[i]:
                    continue
                s1_i = s1_distance(d)
                new_s2_i = s2_response(new_load / cap[i])
                sat_i = W1 * s1_i + W2 * new_s2_i + W3 * 0.6
                if sat_i > best_sat:
                    best_sat, best_i = sat_i, i
            if best_i != assigned_i:
                station_loads[assigned_i] -= daily_demand[j]
                station_loads[best_i] += daily_demand[j]
                s2_vals[assigned_i] = s2_response(
                    station_loads[assigned_i] / cap[assigned_i])
                s2_vals[best_i] = s2_response(
                    station_loads[best_i] / cap[best_i])
                assignment[j] = best_i
                switched = True

        # 容量释放后，为未覆盖小区寻找站点
        for j in range(n):
            if assignment[j] >= 0:
                continue
            for i in neighborhood[j]:
                if remaining_cap[i] >= daily_demand[j]:
                    assignment[j] = i
                    remaining_cap[i] -= daily_demand[j]
                    station_loads[i] += daily_demand[j]
                    s2_vals[i] = s2_response(station_loads[i] / cap[i])
                    switched = True
                    break
        if not switched:
            break

    s1_values = np.zeros(n)
    for j in range(n):
        if assignment[j] >= 0:
            s1_values[j] = s1_distance(dist_matrix[j][assignment[j]])

    return assignment, remaining_cap, s1_values, s2_vals
```

== 定价优化（离散枚举）

以下代码实现了问题三中基于离散价格水平的定价优化枚举算法。
遍历 $4^5 = 1024$ 种价格组合（5项非紧急服务 × 4个 $S_3$ 档位），
筛选满足利润率约束的方案，并以加权满意度最大化为目标选取最优定价。

```python
S3_LEVELS = [
    (1.0, 1.00),   # 平价（≤基准价）
    (1.1, 0.90),   # 微溢价（高出10%以内）
    (1.2, 0.75),   # 中溢价（高出10%~20%）
    (1.5, 0.60),   # 高溢价（高出20%以上）
]

def evaluate_station_pricing(
    station_name, size, assigned_comms,
    base_prices, direct_costs, service_daily,
    elderly_counts, s1_map, s2_val, comm_to_idx, services,
):
    n_services = len(base_prices)
    emergency_idx = services.index("紧急救助")
    opt_indices = [k for k in range(n_services) if k != emergency_idx]
    n_opt = len(opt_indices)
    comm_indices = np.array([comm_to_idx[c] for c in assigned_comms])
    n_assigned = len(comm_indices)
    comm_demands = service_daily[comm_indices, :]
    comm_elderly = elderly_counts[comm_indices]
    s1_vals = np.array([s1_map[c] for c in assigned_comms])

    mgmt = DAILY_MGMT[size] * DAYS_PER_YEAR
    depr = STATION_COST[size] * 10000 / 20.0
    annual_subsidy_cap = SUBSIDY_DAILY_CAP[size] * DAYS_PER_YEAR

    best, best_obj = None, -np.inf

    for levels in product(range(len(S3_LEVELS)), repeat=n_opt):
        s3_k = np.ones(n_services)
        prices = base_prices.copy().astype(float)
        for k_idx, opt_k in enumerate(opt_indices):
            ratio, s3 = S3_LEVELS[levels[k_idx]]
            s3_k[opt_k] = s3
            prices[opt_k] = base_prices[opt_k] * ratio

        demand_total = comm_demands.sum(axis=1)
        weighted_s3 = comm_demands @ s3_k
        s3_j = np.divide(weighted_s3, demand_total,
                        out=np.ones(n_assigned), where=demand_total > 0)

        s_j = W1 * s1_vals + W2 * s2_val + W3 * s3_j
        np.clip(s_j, 0.6, 1.0, out=s_j)

        eff_visits = comm_demands * s_j[:, np.newaxis]
        annual_visits = eff_visits * DAYS_PER_YEAR
        station_revenue = (annual_visits @ prices).sum()
        station_direct_cost = (annual_visits @ direct_costs).sum()

        non_emerg_mask = np.ones(n_services, dtype=bool)
        non_emerg_mask[emergency_idx] = False
        non_emerg_annual = annual_visits[:, non_emerg_mask].sum()
        subsidy = min(non_emerg_annual * SUBSIDY_PER_VISIT,
                      annual_subsidy_cap)

        profit = (station_revenue - station_direct_cost
                  + subsidy - mgmt - depr)
        total_cost = station_direct_cost + mgmt + depr
        profit_rate = profit / total_cost if total_cost > 0 else 0.0

        if profit_rate < 0.0 - 1e-9 or profit_rate > 0.08 + 1e-9:
            continue

        weighted_s = float(np.sum(comm_elderly * s_j))
        if weighted_s > best_obj:
            best_obj = weighted_s
            best = {"prices": prices.copy(), "s3_k": s3_k.copy(),
                    "s_j": s_j.copy(), "s3_j": s3_j.copy(),
                    "profit_rate": profit_rate, "subsidy": subsidy,
                    "profit": profit,
                    "weighted_satisfaction": weighted_s}

    return best
```

// ============================================================
// 参考文献
// ============================================================
#bibliography("refs.bib", title: [参考文献], style: "gb-7714-2015-numeric")

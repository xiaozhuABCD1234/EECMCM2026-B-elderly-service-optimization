# AGENTS.md

## 项目概述

2026年EECMCM B题：嵌入式社区养老服务站的建设与优化问题。Python >= 3.9，包管理器 `uv`，依赖见 `pyproject.toml`。纯过程式风格（无class、无类型标注、无logging，所有输出用 `print()`）。无测试基础设施。

## 执行命令

完整流水线（5步顺序执行）：
```
uv run python main.py
```

各环节独立运行（注意依赖：model_3 需要 model_2 输出，可视化在模型之后）：
```
uv run python -m code.data_preprocessing.clean_data       # 数据清洗
uv run python -m code.models.model_1_prediction          # 人口预测+需求估算
uv run python -m code.models.model_2_optimization        # 选址与规模优化（穷举+用户均衡）
uv run python -m code.models.model_2_greedy              # 选址与规模优化（穷举+贪心，对照基线）
uv run python -m code.models.model_2_sa                  # 选址与规模优化（模拟退火+用户均衡）
uv run python -m code.models.model_2_exact               # 选址与规模优化（穷举+ILP内层，论文用）
uv run python -m code.models.model_3_pricing             # 定价与补贴优化（依赖2.1_optimal_solution.csv）
uv run python -m code.models.model_4_sensitivity         # 灵敏度分析（独立重跑P2+P3）
uv run python -m code.analysis.analyze_q1_results        # Q1结果6图
uv run python -m code.analysis.visualize_distance        # 距离热力图+覆盖范围
uv run python -m code.analysis.visualize_distance_map    # MDS拓扑地图
uv run python -m code.analysis.visualize_q3_results      # Q3结果4图（定价对比+利润+满意度+可及性）
```

## 字体系统

| 层级 | 规格 | 色彩 | 用途 |
|------|------|------|------|
| 图表标题 | 10pt · Regular | 默认黑 | `ax.set_title()` / `fig.suptitle()` |
| 子图面板标题 | 9pt · Regular | 默认黑 | R4 三栏面板标题、R6 三面板 |
| 轴标签 | 9pt · Regular | 默认黑 | `ax.set_xlabel()` / `set_ylabel()` |
| 刻度标签 | 7.5–8pt · Regular | `#888888` | x/y 轴刻度 |
| 图例 | 7.5pt · Regular | 默认黑 | `legend(fontsize=7.5)` |
| 数据标注（柱顶） | 6.5pt · Regular | `#666666` | 堆叠柱总和、总数标签 |
| 数据标注（热力图） | 7–7.5pt · Regular | 黑/白自适应 | 单元格内数值 |
| 数据标注（柱内/旁） | 7.5pt · Regular | `#444444` | 值标签 |
| 子图标题 suptitle | 10pt · Regular | 默认黑 | `fig.suptitle(fontsize=10)` |

字体栈（按优先级）：`Maple Mono NF CN → Heiti TC → STHeiti`

## 配色方案

| 常量 | 色值 | 含义 | 使用场景 |
|------|------|------|----------|
| `CS` | `#5B7FB4` | 自理/蓝 | 自理老人、理论需求、已覆盖、蓝色系主色 |
| `CM` | `#CCB35F` | 半失能/金 | 半失能老人、中覆盖（5~6个） |
| `CD` | `#D47171` | 失能/红 | 失能老人、约束后需求、低覆盖（≤4个）、削减率 |
| `CK` | `#3D3D3D` | 深灰 | 总人口、理论消费基准线 |
| `CG` | `#7DB37D` | 柔绿 | 无约束站点（仅 analyze_q1_results） |

10小区分色（多线/多社区区分）：
```python
C10 = ["#5B7FB4","#D47171","#CCB35F","#7DB37D","#B078B0",
       "#E8915E","#5FB5B3","#C77FA3","#8C8C8C","#C9A558"]
```

自定义渐变色（`visualize_distance.py` 热力图专用）：
```python
LinearSegmentedColormap.from_list("dist", ["#5B7FB4", "#F0F0F0", "#D47171"])
# 蓝(0) → 白(1000m) → 红(1800m)，三段线性插值
```

## rcParams 完整清单

```python
plt.rcParams.update({
    "font.sans-serif":    ["Maple Mono NF CN", "Heiti TC", "STHeiti"],
    "axes.unicode_minus": False,

    # 输出
    "figure.dpi":         150,
    "savefig.dpi":        300,
    "savefig.bbox":       "tight",
    "savefig.pad_inches": 0.05,

    # 字号
    "axes.labelsize":     9,
    "axes.titlesize":     10,
    "xtick.labelsize":    8,
    "ytick.labelsize":    8,

    # 图例
    "legend.fontsize":     7.5,
    "legend.frameon":      False,
    "legend.handlelength": 1.0,
    "legend.handleheight": 0.6,
    "legend.labelspacing": 0.3,

    # 网格
    "grid.alpha":     0.12,
    "grid.linestyle": "-",
    "grid.linewidth": 0.4,

    # 轴线：四面全去
    "axes.spines.top":    False,
    "axes.spines.right":  False,
    "axes.spines.left":   False,
    "axes.spines.bottom": False,

    # 刻度
    "xtick.major.size":  2.5,
    "ytick.major.size":  2.5,
    "xtick.major.width": 0.4,
    "ytick.major.width": 0.4,
    "xtick.color":       "#888888",
    "ytick.color":       "#888888",

    # 折线
    "lines.linewidth":    1.3,      # ← 仅 analyze_q1_results.py
    "lines.markersize":   3.5,      # ← 仅 analyze_q1_results.py
})
```

**注意**：`lines.linewidth` 和 `lines.markersize` **仅在 `analyze_q1_results.py` 中设置**，`visualize_distance.py` 和 `visualize_distance_map.py` 缺少这两项（使用系统默认值约 1.5/6.0）。

## 布局参数

| 图表类型 | figsize (w×h, in) | 关键布局参数 |
|----------|-------------------|-------------|
| 单轴折线图 (R1) | 5.2 × 3.0 | `tight_layout(pad=0.6)` |
| 单轴柱状图 (R2, R4) | 5.5 × 3.2 | `tight_layout(pad=0.6)` |
| 热力图 (R3) | 5.8 × 4.0 | `tight_layout(pad=0.6)`，spine 恢复 `#cccccc` |
| 双面板上下 (R5) | 5.5 × 4.5 | `subplots_adjust(hspace=0.06, left=0.12, right=0.94)` |
| 三面板水平 (R6) | 7.0 × 3.0 | `subplots_adjust(wspace=0.10, left=0.16, right=0.96, top=0.85)` |
| 距离热力图 | 5.5 × 4.2 | `tight_layout(pad=0.6)`，spine 恢复 `#cccccc` |
| 覆盖范围柱状图 | 5.5 × 3.2 | `tight_layout(pad=0.6)` |
| MDS 拓扑地图 | 5.5 × 4.5 | `tight_layout(pad=0.6)`，`set_aspect("equal")` |

## 通用模式速查

| 模式 | 实现 |
|------|------|
| 刻度显示 | 每个 ax 调用 `ax.tick_params(bottom=True, left=True)` |
| 网格 | 柱/线图：`ax.grid(True, axis="y")`；水平柱：`axis="x"`；热力图：不调用 |
| 图例位置 | 统一 `loc="upper left", bbox_to_anchor=(1.02, 1), borderaxespad=0`（右侧外置） |
| y轴格式 | `ax.yaxis.set_major_formatter(FuncFormatter(lambda x,_: f"{int(x):,}"))` 整数千分位 |
| 输出保存 | `fig.savefig(path.pdf)` + `fig.savefig(path.png)`，自动 `mkdir` 创建目录 |
| 数据清洗 | 所有 CSV 列名和字符串列调用 `.str.strip()` 去空格 |
| heatmap spine | 热力图四边脊柱恢复 `set_visible(True)`, `color="#cccccc"`, `linewidth=0.4` |
| 误差保护 | MDS 算法用 `np.errstate(divide="ignore", invalid="ignore", over="ignore")` 包裹矩阵乘法 |

## 图表分类模式

| 模式 | 参数 | 使用图表 |
|------|------|----------|
| 堆叠柱状图 | `w=0.52`, `bottom=` 累加 | R2（第5年人口结构） |
| 分组柱状图 | `w=0.25~0.35`, `x ± w/2` 偏移 | R4, R5（服务需求、约束对比） |
| 水平柱状图 | `barh()`, `height=0.55`, `edgecolor="white"` | R6（人均需求） |
| 折线图 | `linewidth=1.2~1.6`, `marker="."`, `ms=3.5~4.5` | R1（人口趋势） |
| 热力图 | `imshow()`, `aspect="auto"` | R3, 距离热力图 |
| 散点图 | `scatter(s=280)`, `edgecolors="white"` | 拓扑地图 |
| 覆盖圈 | `plt.Circle(radius, facecolor, alpha=0.08, edgecolor, linestyle="--")` | 拓扑地图 |

## 三个分析脚本差异

| 特性 | analyze_q1_results | visualize_distance | visualize_distance_map |
|------|-------------------|-------------------|------------------------|
| `lines.linewidth` rcParam | ✅ 1.3 | ❌ 缺 | ❌ 缺 |
| `lines.markersize` rcParam | ✅ 3.5 | ❌ 缺 | ❌ 缺 |
| 终端统计摘要 | ✅ `print_analysis()` | ✅ 覆盖统计 | ✅ MDS 误差 |
| `matplotlib.ticker` 格式化 | ✅ | ❌ | ❌ |
| 特殊 spine 处理 | R3 热力图恢复 spine | 热力图恢复 spine | ❌ |
| colorbar | ❌ | ✅ 带 1000m 分界线 | ❌ |
| 自定义 colormap | ❌ | ✅ `LinearSegmented` | ❌ |
| MDS 坐标重建 | ❌ | ❌ | ✅ `classical_mds()` |
| `set_aspect("equal")` | ❌ | ❌ | ✅ |
| `np.errstate` 抑制 | ❌ | ❌ | ✅ |

## 架构要点

- **`code/common.py`**（268行）是核心共享库：所有模型参数常量、`predict_population()`（队列要素法）、`load_base_data()`、`enumerate_feasible_configs()`、三个满意度函数（`s1_distance`, `s2_response`, `s3_price`）
- **`model_2_optimization.py`**：`assign_communities`（贪心分配）、`evaluate_config`、`compute_annual_profit` 被 `model_2_sa.py` 和 `model_2_exact.py` 复用
- **`model_2_exact.py`**：内层用 `pulp`（CBC求解器）作 ILP 最大覆盖率优化，外层仍用 `enumerate_feasible_configs`；对最优 5 个配置运行 ILP 二次改进
- **代码重复**：`model_4_sensitivity.py` 重复了 `model_2_optimization.py` 的 `assign_communities` 和 `evaluate_config`，以及 `model_3_pricing.py` 的定价逻辑。修改这些函数时需要三处同步改动
- **数据流**：
  ```
  data/raw/*.xlsx → clean_data.py → data/processed/*.csv
    → model_1/2/3/4 → data/results/*.csv
    → analyze_q1_results / visualize_* → data/*/figures/*.{pdf,png}
  ```
- 所有图片同时输出 `.pdf` 和 `.png`，自动创建输出目录
- `.venv/` 由 `uv` 管理，`uv sync` 或 `uv run` 自动处理虚拟环境和依赖安装

# 淘宝用户行为数据分析

基于阿里天池 UserBehavior 数据集，使用 DuckDB + pandas + scikit-learn 构建的完整电商用户行为分析管线，覆盖流量诊断、漏斗转化、用户价值、RF 分层、留存分析与品类四象限六大模块。

---

## 数据集

| 属性 | 说明 |
|------|------|
| 来源 | [阿里天池 UserBehavior 2017](https://tianchi.aliyun.com/dataset/649) |
| 规模 | ~1 亿条行为记录 |
| 用户数 | ~987,994 |
| 商品数 | ~416 万 |
| 时间范围 | 2017-11-25 ~ 2017-12-03（9 天） |

**字段说明：**

| 字段 | 类型 | 含义 |
|------|------|------|
| `user_id` | int | 用户唯一标识 |
| `item_id` | int | 商品 ID |
| `item_category` | int | 商品类目 ID |
| `behavior_type` | str | 行为类型：`pv` 浏览 / `fav` 收藏 / `cart` 加购 / `buy` 购买 |
| `timestamp` | int | Unix 时间戳，清洗后衍生 `date`、`hour` |

---

## 技术栈

- **DuckDB**：多线程并行扫描 CSV，SQL 层完成聚合与清洗，全程内存 < 2 GB
- **pandas**：承接 DuckDB 输出的汇总结果，做轻量二次处理
- **scikit-learn**：StandardScaler 标准化 + KMeans 用户聚类 + Silhouette 系数选 K
- **matplotlib / seaborn**：全模块可视化

---

## 分析思路

分析遵循"**宏观流量 → 转化诊断 → 用户价值 → 精细分层 → 留存 → 品类**"的完整链路，逐层回答"用户在哪里，在做什么，哪里有问题，该怎么改"。

```
原始数据
    │
    ▼
Module 0  数据清洗        去重 · 时间过滤 · 字段衍生 · 建索引
    │
    ├──► Module 1  流量分析        日/小时 PV · UV 趋势
    │
    ├──► Module 2  漏斗转化        浏览→加购→购买 · 峰值 vs 普通日对比
    │
    ▼
Module 3  用户价值指标    ARPU · ARPPU · 下单率 · 复购率 · 复购周期
    │
    ▼
Module 4  RF 用户分层     Recency + Frequency → NTILE 打分 → K-Means 聚类
    │
    ├──► Module 5  Cohort 留存     日粒度留存矩阵 · 热力图
    │
    └──► Module 6  品类四象限      点击量 × 转化率 → 四象限散点图
```

---

## 模块说明

### Module 0 — 数据读取与清洗

使用 DuckDB 多线程扫描原始 CSV，在 SQL 层完成时间范围过滤、行为类型白名单过滤、重复记录去除，并衍生 `date`、`hour` 字段。结果落盘为 DuckDB 文件并建立索引，后续所有查询直接复用。

### Module 1 — 流量分析

按日期和小时两个维度聚合 PV（总浏览次数）与 UV（独立访客数），绘制双轴折线图，识别流量高峰时段与大促日效应。

### Module 2 — 漏斗转化分析

统计"浏览 → 收藏/加购 → 购买"各环节的行为量，计算逐层转化率。同时取 PV 最高日（峰值日）与中位数日（普通日）做对比，判断大促对转化率的实际拉动效果。

### Module 3 — 用户价值指标

| 指标 | 计算方式 |
|------|----------|
| ARPU | 当日购买次数 / 当日活跃用户数 |
| ARPPU | 当日购买次数 / 当日有购买行为的用户数 |
| 复购率 | 在多个不同日期有过购买的用户占全体购买用户的比例 |
| 复购周期 | 同一用户相邻两次购买间隔天数的分布 |

### Module 4 — RF 用户价值分层（K-Means）

1. DuckDB SQL 提取每位购买用户的 **R**（距末次购买天数，越小越活跃）和 **F**（购买天数数，越多越忠诚）
2. 用 `NTILE(5)` 百分位打分替代 qcut，避免极端值干扰分箱，得到 R_score / F_score（均为 1–5 分）
3. `StandardScaler` 标准化消除量纲差异，K-Means 聚类（K=2~5），Silhouette 系数自动选最优 K
4. 为各聚类群命名（高价值 / 潜力 / 沉睡 / 流失），输出用户画像与运营建议

### Module 5 — Cohort 用户留存分析

以用户首次出现日期为"入队日"，通过 DuckDB JOIN 计算每位用户在此后各天的活跃情况，汇总为留存率矩阵（行 = 入队日，列 = day offset），用 seaborn 热力图展示。因数据仅覆盖 9 天，采用日粒度而非周粒度。

### Module 6 — 品类转化四象限分析

对每个品类计算 `pv_cnt`（曝光量）与 `buy_rate`（购买转化率），以各自中位数为轴线划分四个象限：

| 象限 | 含义 | 运营策略 |
|------|------|----------|
| 高曝光·高转化 | 明星品类 | 维持投放，防守竞争对手 |
| 高曝光·低转化 | 重点优化 | 审查详情页质量、定价、评价 |
| 低曝光·高转化 | 潜力品类 | 加大曝光，复制成功逻辑 |
| 低曝光·低转化 | 边缘品类 | 收缩资源，评估是否保留 |

---

## 核心结论

| 模块 | 发现 | 建议 |
|------|------|------|
| 流量 | 晚间 20–22 点为高峰，大促日 PV 显著飙升 | 黄金时段集中推送；大促提前备足资源 |
| 漏斗 | 整体转化率 ~1%，最大漏斗损失在首层（浏览→加购 ~5%） | 优先优化商品详情页质量与价格展示 |
| 用户价值 | ARPU ≈ 0.5，复购率较高，复购周期集中在 1–3 天 | 购买后次日推送召回；捆绑推荐促多件下单 |
| RF 分层 | K-Means 自动识别高价值、沉睡、流失用户群 | 差异化运营：高价值保留，沉睡唤醒，流失放弃 |
| 留存 | 日粒度次日留存是核心观测指标 | 关注首日激活质量，提升次日留存率 |
| 品类 | 存在大量高曝光·低转化品类，资源错配明显 | 将流量向高转化品类倾斜 |

---

## 快速开始

```bash
# 克隆仓库
git clone https://github.com/your-username/taobao-behavior-analysis.git
cd taobao-behavior-analysis

# 安装依赖
pip install duckdb pandas numpy scikit-learn matplotlib seaborn

# 下载数据集并放置到项目根目录
# 数据集地址：https://tianchi.aliyun.com/dataset/649
# 解压后得到 UserBehavior.csv

# 启动 notebook
jupyter notebook taobao_duckdb_final.ipynb
```

> 建议机器内存 ≥ 8 GB，DuckDB 线程数可在 `Module 0` 中按实际 CPU 核数调整。

---

## 目录结构

```
.
├── taobao_duckdb_final.ipynb   # 主分析 notebook
├── README.md
└── UserBehavior.csv            # 原始数据（需自行下载，不随仓库提交）
```

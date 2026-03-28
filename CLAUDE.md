# ins-picker-spec

保险产品智能推荐系统 — 基于 spec-kit 规范驱动开发

## 项目概述

根据用户个人情况（年龄、性别、职业、收入、家庭结构等），智能推荐保险配置方案，匹配华泰人寿及泰康在线具体产品。

## 技术栈

- Python 3.11+ / FastAPI / SQLite / pydantic v2
- 数据源：华泰人寿 + 泰康在线官网公开信息披露（122 个产品）

## 开发流程

使用 spec-kit 规范驱动开发，文档位于 `.specify/` 目录。

## 项目结构

```
app/
├── models/       # pydantic 数据模型
├── routers/      # FastAPI 路由
├── services/     # 核心业务逻辑
└── data/         # SQLite 数据层
scripts/          # 数据导入脚本
tests/            # pytest 测试（89个）
.specify/          # spec-kit 规范文档
```

## 核心模块说明

### services/matcher.py — 个性化评分与精选
- `ScoringContext`: 评分上下文，携带用户画像和预算信息
- `ScoredProduct`: 带评分的产品，含 7 维评分和对比说明
- `select_top_products()`: 精选 top N，每家公司至少取 1 个
- `score_product()`: 多维度评分（满分 100）
- `generate_personalized_reason/pros/cons()`: 个性化推荐理由

### services/recommender.py — 推荐引擎编排
- `generate_recommendation()`: 主入口，编排过滤→评分→输出
- 低收入场景自动补充投保建议
- 按险种优先级排序（医疗 > 重疾 > 意外 > 寿险 > 年金）

### services/budget.py — 预算计算
- 根据收入等级（极低/低/中/高/超高）动态调整险种分配比例
- 低收入优先医疗+意外+重疾，降低寿险和年金

### services/premium.py — 保费估算
- 三级优先级：rate_data → premium_range → 行业参考值
- `estimate_premium()`: 通用估算入口
- `estimate_product_premium()`: 对单个产品估算（可传入 product 对象）

### services/advisor.py — 智能问答引导
- 对话式收集用户信息，自动推断性别和职业类别
- 信息收集完毕后自动调用推荐引擎

## 关键约束

- 一期只支持华泰人寿和泰康在线产品
- API 无需认证（工具性质）
- 推荐结果必须包含免责声明
- 产品数据库 122 个，仅 7 个有精确费率数据

# ins-picker-spec

保险产品智能推荐系统 — 基于 spec-kit 规范驱动开发

> 根据用户画像（年龄、性别、职业、收入、家庭角色等），智能推荐保险配置方案，匹配华泰人寿及泰康在线具体产品。

## ✨ 特性

- **7 维个性化评分体系**：预算适配、保障全面性、产品灵活性、续保稳定性、投保便利性、产品丰富度、人群匹配度
- **收入水平动态预算调整**：根据收入等级（极低/低/中/高/超高）自动优化险种分配比例
- **三级保费估算**：rate_data 精确查找 → premium_range 区间估算 → 行业参考值兜底
- **智能问答引导**：对话式收集用户信息，自动生成推荐方案
- **产品对比分析**：备选产品自动生成与首选的差异说明
- **健康告知适配**：根据健康状况过滤不适宜产品并提示

## 🚀 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 初始化数据库（导入华泰+泰康共 122 个产品）
python3 scripts/seed_db.py

# 启动服务
uvicorn app:app --host 0.0.0.0 --port 8000 --reload

# 访问 Swagger 文档
open http://localhost:8000/docs
```

## 📡 API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/v1/recommend` | 获取保险配置方案（核心接口） |
| POST | `/api/v1/chat` | 智能问答引导（收集信息→生成方案） |
| GET | `/api/v1/products` | 查询产品列表 |
| GET | `/api/v1/products/{id}` | 产品详情 |
| GET | `/api/v1/insurance-types` | 险种说明 |
| GET | `/api/v1/budget-calc` | 保费预算计算 |
| GET | `/api/v1/plan/timeline` | 投保时间线建议 |
| GET | `/health` | 健康检查 |

### 核心接口示例

```bash
curl -X POST http://localhost:8000/api/v1/recommend \
  -H "Content-Type: application/json" \
  -d '{
    "age": 24,
    "gender": "male",
    "occupation_class": 1,
    "annual_income": 2.4,
    "family_role": "single",
    "dependents": 0
  }'
```

## 🏗️ 技术架构

```
app/
├── __init__.py              # FastAPI 应用入口
├── config.py               # 配置管理（pydantic-settings）
├── models/                 # 数据模型
│   ├── user.py             # 用户画像输入
│   ├── product.py          # 保险产品
│   ├── recommendation.py   # 推荐方案输出（含对比说明）
│   ├── advisor.py          # 智能问答模型
│   ├── compare.py          # 产品对比模型
│   └── enums.py            # 枚举定义
├── routers/                # API 路由
│   ├── recommend.py        # 推荐接口
│   ├── advisor.py          # 问答引导接口
│   ├── products.py         # 产品查询接口
│   ├── insurance_types.py  # 险种说明接口
│   ├── plan.py             # 投保时间线
│   ├── compare.py          # 产品对比接口
│   └── budget_calc.py      # 预算计算接口
├── services/               # 业务逻辑
│   ├── recommender.py      # 推荐引擎（编排）
│   ├── matcher.py          # 个性化评分 & 精选（7维评分体系）
│   ├── budget.py           # 预算计算（收入水平动态调整）
│   ├── premium.py          # 保费估算（三级优先级）
│   ├── filter.py           # 产品过滤（年龄/职业/险种）
│   └── advisor.py          # 智能问答引导
└── data/                   # 数据层
    └── database.py         # SQLite 连接管理
```

## 🧠 推荐算法

### 评分体系（满分 100）

| 维度 | 分值 | 说明 |
|------|------|------|
| 预算适配度 | 25 | 保费是否在用户预算范围内 |
| 保障全面性 | 20 | 保障责任覆盖是否全面 |
| 产品灵活性 | 15 | 缴费期/保障期选择丰富度 |
| 续保稳定性 | 15 | 保证续保/终身保障加分 |
| 投保便利性 | 10 | 可独立投保/等待期/互联网专属 |
| 产品丰富度 | 10 | 有费率数据/亮点/适合人群 |
| 人群匹配度 | 5 | 适合人群标签匹配 |

### 预算动态调整

| 收入等级 | 年收入范围 | 调整策略 |
|----------|----------|----------|
| 极低 | < 5万 | 医疗30% 意外20% 重疾30% 寿险10% 年金5% |
| 低 | < 10万 | 同上 |
| 中 | < 30万 | 使用数据库规则 |
| 高 | < 100万 | 增加年金/养老金比例 |
| 超高 | ≥ 100万 | 年金30% 养老金15% |

### 保费估算优先级

1. **rate_data 精确查找**：从产品费率表按年龄精确匹配
2. **premium_range 区间估算**：P1-P4 等级 × 年龄系数插值
3. **行业参考值兜底**：按险种+年龄+收入的通用估算

## 📊 数据

- **华泰人寿**：官网在售个人产品
- **泰康在线**：互联网专属产品
- **总计**：122 个产品（医疗63、重疾21、意外9、寿险11、年金5、其他13）
- **有费率数据**：7 个产品（5医疗+2重疾）

## 🧪 测试

```bash
# 运行全部测试（89个）
python3 -m pytest tests/ -v

# 单独测试推荐引擎
python3 -m pytest tests/test_matcher.py -v
python3 -m pytest tests/test_budget.py -v

# 测试 API
python3 -m pytest tests/test_api.py -v
```

## 🛠 技术栈

- Python 3.11+ / FastAPI / SQLite / pydantic v2
- 数据源：华泰人寿 + 泰康在线官网公开信息披露

## 📋 项目规范

使用 [spec-kit](https://github.com/xxx/spec-kit) 规范驱动开发，文档位于 `.specify/` 目录。

- Constitution: `.specify/memory/constitution.md`
- Spec: `.specify/specs/insurance-recommendation.md`
- Plan: `.specify/plans/insurance-recommendation.md`
- Tasks: `.specify/tasks/insurance-recommendation.md`

## 📄 License

MIT

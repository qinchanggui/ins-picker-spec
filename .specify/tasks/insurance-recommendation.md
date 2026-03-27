# Tasks: 保险产品智能推荐系统

**Input**: Design documents from `.specify/specs/insurance-recommendation.md`
**Prerequisites**: plan.md, spec.md

## Phase 1: 项目初始化

- [ ] T001 创建项目目录结构（app/、tests/、scripts/、data/）
- [ ] T002 初始化 Python 项目，创建 pyproject.toml 和 requirements.txt
- [ ] T003 [P] 配置 .gitignore（排除 data/*.db、__pycache__、.env）
- [ ] T004 [P] 创建 app/config.py 配置管理（pydantic-settings）

---

## Phase 2: 基础设施（阻塞后续所有开发）

**⚠️ CRITICAL**: 以下任务完成后才能开始用户故事开发

- [ ] T005 创建数据库连接管理 app/data/database.py（SQLite + 参数化查询）
- [ ] T006 [P] 创建枚举定义 app/models/enums.py（险种、职业、家庭角色、城市等级）
- [ ] T007 [P] 创建用户输入模型 app/models/user.py（UserProfile pydantic model）
- [ ] T008 [P] 创建产品模型 app/models/product.py（InsuranceProduct pydantic model）
- [ ] T009 创建推荐结果模型 app/models/recommendation.py（RecommendationPlan pydantic model）
- [ ] T010 创建 FastAPI 入口 app/main.py（注册路由、CORS、Swagger）
- [ ] T011 创建数据库建表脚本，导入华泰 49 个产品数据

**Checkpoint**: 数据库有 49 个产品，FastAPI 启动可访问 /docs

---

## Phase 3: User Story 1 - 一键获取保险配置方案 (P1) 🎯 MVP

**Goal**: 输入用户画像 → 输出完整保险配置方案

**Independent Test**: POST /api/v1/recommend 返回预算+产品推荐

### 测试先行

- [ ] T012 [P] [US1] 预算计算测试 tests/test_budget.py（5个年龄段×5个家庭角色的预算比例）
- [ ] T013 [P] [US1] 产品匹配测试 tests/test_matcher.py（年龄过滤、职业过滤、险种匹配）
- [ ] T014 [P] [US1] 推荐接口集成测试 tests/test_api.py（POST /api/v1/recommend 3个场景）

### 实现

- [ ] T015 [US1] 实现预算计算服务 app/services/budget.py
  - 年保费预算 = 年收入 × 比例（按家庭角色 5%-12%）
  - 各险种分配比例矩阵（年龄段×险种）
  - 各年龄段预算微调
- [ ] T016 [US1] 实现产品过滤服务 app/services/filter.py
  - 年龄范围过滤（target_age_min ≤ age ≤ target_age_max）
  - 职业类别过滤（occupation_class ≤ 产品职业上限）
  - 按险种分组
- [ ] T017 [US1] 实现推荐引擎 app/services/recommender.py
  - 编排：用户画像 → 预算计算 → 产品过滤 → 排序 → 生成理由
  - 推荐理由生成（匹配原因+核心亮点+关键数据）
- [ ] T018 [US1] 实现推荐接口 app/routers/recommend.py
  - POST /api/v1/recommend
  - 请求校验（pydantic）
  - 响应：用户画像摘要 + 预算分配 + 产品推荐 + 免责声明
- [ ] T019 [US1] 运行测试，确保 T012-T014 全部通过

**Checkpoint**: 调用推荐接口，输入 30 岁男性信息，返回完整方案

---

## Phase 4: User Story 2 - 按条件筛选产品 (P1)

**Goal**: 按险种、年龄、职业筛选产品列表

**Independent Test**: GET /api/v1/products?insurance_type=medical&age=30

- [ ] T020 [P] [US2] 产品列表测试 tests/test_filter.py（险种过滤、年龄过滤、组合过滤）
- [ ] T021 [US2] 实现产品查询接口 app/routers/products.py
  - GET /api/v1/products（支持 insurance_type, age, occupation_class 查询参数）
  - GET /api/v1/products/{id}（单个产品详情）
- [ ] T022 [US2] 运行测试通过

**Checkpoint**: 可独立查询和筛选产品

---

## Phase 5: User Story 3 - 预算计算器 (P2)

**Goal**: 独立的预算计算接口

**Independent Test**: GET /api/v1/budget-calc 返回预算分配

- [ ] T023 [P] [US3] 预算计算测试 tests/test_budget.py（补充边界用例）
- [ ] T024 [US3] 实现预算接口 app/routers/insurance_types.py
  - GET /api/v1/budget-calc?annual_income=20&family_role=single
  - GET /api/v1/insurance-types（返回所有险种说明）
- [ ] T025 [US3] 运行测试通过

---

## Phase 6: User Story 4 - 产品详情 (P2)

**Goal**: 查看产品详细信息（保障责任、责任免除、费率表）

- [ ] T026 [US4] 增强 GET /api/v1/products/{id} 返回保障责任、责任免除、费率表

---

## Phase 7: User Story 5 - 已有保障抵扣 (P3)

**Goal**: 用户输入已有保险，方案中标注已有状态

- [ ] T027 [US5] 扩展 UserProfile 模型，添加 existing_insurance 字段
- [ ] T028 [US5] 在推荐引擎中实现抵扣逻辑（已有→标注保留，不足→标注补充）
- [ ] T029 [US5] 推荐接口支持已有保障输入

---

## Phase 8: 收尾

- [ ] T030 [P] 创建 README.md（项目说明、快速开始、API 文档链接）
- [ ] T031 [P] 创建 scripts/seed_db.py（数据库初始化脚本）
- [ ] T032 运行全部测试，确保通过
- [ ] T033 验证 /docs Swagger 文档完整

---

## Dependencies & Execution Order

```
Phase 1 (T001-T004) → Phase 2 (T005-T011) → Phase 3 (T012-T019) 🎯 MVP
                                              → Phase 4 (T020-T022) [可与 Phase 3 并行]
                                              → Phase 5 (T023-T025) [可与 Phase 3 并行]
                                              → Phase 6 (T026) [依赖 Phase 4]
                                              → Phase 7 (T027-T029) [依赖 Phase 3]
                                              → Phase 8 (T030-T033) [所有完成后]
```

## Notes

- [P] 标记的任务可并行执行
- Phase 3 完成即为 MVP，可部署演示
- 所有核心业务逻辑 MUST 有测试
- 产品数据复用已有 ins-picker 项目的 49 个华泰产品（直接拷贝 ins_picker.db）

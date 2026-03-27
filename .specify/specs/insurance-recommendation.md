# Feature Specification: 保险产品智能推荐系统

**Feature Branch**: `main`  
**Created**: 2026-03-27  
**Status**: Draft  
**Input**: 根据用户个人情况（年龄、性别、职业、收入、家庭结构等），智能推荐保险配置方案，匹配华泰人寿具体产品。

## User Scenarios & Testing

### User Story 1 - 一键获取保险配置方案 (Priority: P1)

用户输入个人基本信息（年龄、性别、职业类别、年收入、家庭角色），系统自动计算保费预算、分配各险种预算比例，并推荐华泰人寿具体产品。

**Why this priority**: 这是产品核心价值——输入简单信息，输出完整方案

**Independent Test**: 调用 POST /api/v1/recommend 接口，传入用户画像，返回包含预算分配和产品推荐的完整方案

**Acceptance Scenarios**:

1. **Given** 30岁男性、一类职业、年入20万、单身, **When** 请求推荐, **Then** 返回保费预算1.0-1.6万/年，按医疗15%+重疾30%+意外10%+寿险30%+年金15%分配，每个险种推荐1-2个华泰产品
2. **Given** 45岁男性、三类职业、年入50万、已婚有子女, **When** 请求推荐, **Then** 返回家庭支柱方案，寿险保额=房贷+年收入×10，重疾50-100万
3. **Given** 55岁女性、一类职业、年入15万、退休, **When** 请求推荐, **Then** 返回老年方案，以医疗+意外为主，无寿险和重疾

---

### User Story 2 - 按条件筛选产品 (Priority: P1)

用户可按险种、年龄、职业类别筛选华泰人寿在售产品列表。

**Why this priority**: 用户可能只想看某个险种的产品，不一定要完整方案

**Independent Test**: 调用 GET /api/v1/products?insurance_type=medical&age=30 接口，返回匹配产品列表

**Acceptance Scenarios**:

1. **Given** 用户想看所有医疗险, **When** 传入 insurance_type=medical, **Then** 返回华泰在售医疗险列表（含保障期限、等待期、免赔额、费率等）
2. **Given** 用户35岁、三类职业, **When** 传入 age=35&occupation_class=3, **Then** 返回所有35岁可投保的产品，排除职业不匹配的

---

### User Story 3 - 预算计算器 (Priority: P2)

用户输入年收入和家庭角色，计算年度保费预算和各险种分配建议。

**Why this priority**: 预算是推荐的基础，独立使用也有价值

**Independent Test**: 调用 GET /api/v1/budget-calc?annual_income=20&family_role=single

**Acceptance Scenarios**:

1. **Given** 年入20万、单身, **When** 计算预算, **Then** 年预算1.0-1.6万（5%-8%）
2. **Given** 年入50万、已婚有子女, **When** 计算预算, **Then** 年预算4.0-5.0万（8%-10%）

---

### User Story 4 - 产品详情查看 (Priority: P2)

用户查看单个产品的详细信息（保障责任、责任免除、费率表等）。

**Why this priority**: 用户需要了解产品细节才能做决策

**Independent Test**: 调用 GET /api/v1/products/{id}，返回产品完整信息

**Acceptance Scenarios**:

1. **Given** 产品有费率表数据, **When** 查看详情, **Then** 返回按年龄/性别/缴费期的保费明细
2. **Given** 产品有保障责任和责任免除, **When** 查看详情, **Then** 返回结构化的责任列表

---

### User Story 5 - 已有保障抵扣 (Priority: P3)

用户可输入已有保险，系统在推荐方案中标注"已有"或"保额不足，建议补充"。

**Why this priority**: 完善体验，但不影响核心流程

**Independent Test**: 请求中包含 existing_insurance 字段，方案中对应险种标注已有状态

**Acceptance Scenarios**:

1. **Given** 用户已有50万重疾险, **When** 请求推荐, **Then** 重疾险标注"已有，建议保留"
2. **Given** 用户已有20万重疾但建议50万, **When** 请求推荐, **Then** 重疾险标注"保额不足，建议补充30万"

---

### Edge Cases

- 年龄超过所有产品的投保范围（0岁以下或100岁以上）→ 返回"暂无匹配产品"
- 职业类别6类 → 大部分险种不可投，只返回意外险中不限职业的产品
- 年收入为0或负数 → 返回参数校验错误
- 已有保障保额远超建议 → 标注"保障充足，预算可分配到其他险种"

## Requirements

### Functional Requirements

- **FR-001**: 系统 MUST 接受用户画像输入（年龄、性别、职业类别1-6、年收入万元、家庭角色、需赡养/抚养人数、城市等级）
- **FR-002**: 系统 MUST 按行业标准计算年度保费预算（年收入的5%-12%，按家庭角色动态调整）
- **FR-003**: 系统 MUST 按年龄段动态分配各险种预算比例（5个年龄段×6个险种的分配矩阵）
- **FR-004**: 系统 MUST 按年龄、职业、险种筛选华泰人寿在售产品（49个个人产品）
- **FR-005**: 系统 MUST 为每个推荐产品生成推荐理由（匹配原因+核心亮点+关键数据+对比优势+注意事项）
- **FR-006**: 系统 MUST 返回结构化 JSON 响应，包含用户画像摘要、预算分配、产品推荐、免责声明
- **FR-007**: 系统 MUST 支持已有保障的抵扣逻辑
- **FR-008**: 产品数据 MUST 从华泰人寿官网采集，通过条款 PDF 提取保障责任、责任免除、等待期、免赔额等

### Key Entities

- **UserProfile**: 年龄、性别、职业类别、年收入、家庭角色、被抚养人数、已有保障、城市等级
- **InsuranceProduct**: 名称、公司、险种、投保年龄范围、职业限制、保障期限、等待期、免赔额、保障责任、责任免除、费率表、适合人群
- **RecommendationPlan**: 用户画像摘要、年度预算、各险种预算分配、推荐产品列表（含理由）、免责声明
- **BudgetAllocation**: 险种→预算比例→预算金额→推荐保额的映射

## Success Criteria

- **SC-001**: API 响应时间 < 500ms
- **SC-002**: 49个华泰产品数据完整度：保障期限100%、投保年龄>90%、等待期>80%（有等待期的险种）、费率表>70%
- **SC-003**: 推荐理由 MUST 包含匹配原因、核心亮点、关键数据三个要素
- **SC-004**: 预算计算结果与行业通用标准偏差 < 5%

## Assumptions

- 一期只支持华泰人寿产品，不考虑其他保险公司
- 用户输入的信息是真实的，不做交叉验证
- 产品数据需要人工定期更新，不实现实时爬取
- API 无需认证（一期为工具性质）
- 费率表数据来自条款 PDF，可能存在解析误差，需人工抽检

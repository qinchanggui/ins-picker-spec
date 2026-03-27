# ins-picker-spec Constitution

## Core Principles

### I. 规范驱动开发
- 所有功能开发 MUST 先编写规格说明（spec），再生成实施计划，最后实现代码
- 规格说明是项目唯一"真相源"，代码实现 MUST 与 spec 保持一致
- 任何对 spec 的变更 MUST 经过评审并同步更新相关实现

### II. 数据优先
- 产品数据（保险产品信息）是核心资产，数据质量直接影响推荐质量
- 数据采集 MUST 有验证机制，确保数据完整性和准确性
- 数据模型变更 MUST 向后兼容，提供迁移路径

### III. Python + FastAPI
- 后端语言 MUST 使用 Python 3.11+
- Web 框架 MUST 使用 FastAPI
- 数据库 MUST 使用 SQLite（一期），数据访问 MUST 使用参数化查询防止 SQL 注入
- 数据校验 MUST 使用 pydantic v2

### IV. 测试驱动
- 核心业务逻辑（预算计算、产品匹配、推荐算法）MUST 有单元测试
- API 接口 MUST 有集成测试
- 新功能 MUST 先写测试，测试通过后才算完成

### V. 保险行业合规
- 推荐结果 MUST 包含免责声明："本建议基于行业通用标准生成，不构成具体保险产品的销售推荐"
- 产品信息 MUST 来自保险公司官方渠道
- 不存储用户个人隐私数据（一期为工具性质，无需认证）

## 技术约束

| 约束 | 要求 |
|------|------|
| 语言 | Python 3.11+ |
| Web 框架 | FastAPI |
| 数据库 | SQLite |
| 数据采集 | httpx + BeautifulSoup4 |
| 配置管理 | pydantic-settings |
| 数据校验 | pydantic v2 |
| API 文档 | FastAPI 自动生成（Swagger/OpenAPI） |
| 首期形态 | 纯 API（JSON），无前端 |
| 后续扩展 | 飞书机器人接入、Web 前端 |

## 数据源约束

- 数据来源：华泰人寿官网 https://life.ehuatai.com 公开信息披露
- 不考虑其他保险公司产品（一期）
- 产品数据存储在 SQLite，字段结构见 spec

## 开发流程

1. 编写/更新 spec（`.specify/specs/`）
2. 生成实施计划（`.specify/plans/`）
3. 分解任务（`.specify/tasks/`）
4. 实现 + 测试
5. 代码审查
6. 合并

## Governance

- Constitution 是项目最高指导文件，所有开发决策 MUST 符合 Core Principles
- 修改 Constitution MUST 记录版本变更原因
- Constitution 变更 MUST 同步检查所有 templates 和 commands 的一致性

**Version**: 1.0.0 | **Ratified**: 2026-03-27 | **Last Amended**: 2026-03-27

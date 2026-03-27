# ins-picker-spec

保险产品智能推荐系统 — 基于 spec-kit 规范驱动开发

## 项目概述

根据用户个人情况（年龄、性别、职业、收入、家庭结构等），智能推荐保险配置方案，匹配华泰人寿具体产品。

## 技术栈

- Python 3.11+ / FastAPI / SQLite / pydantic v2
- 数据源：华泰人寿官网公开信息披露（49 个在售个人产品）

## 开发流程

使用 spec-kit 规范驱动开发，按以下顺序执行斜杠命令：

1. `/speckit.constitution` — 建立项目原则（已完成 → `.specify/memory/constitution.md`）
2. `/speckit.specify` — 创建功能规格说明（已完成 → `.specify/specs/insurance-recommendation.md`）
3. `/speckit.clarify` — (可选) 消除模糊点
4. `/speckit.plan` — 生成实施计划（已完成 → `.specify/plans/insurance-recommendation.md`）
5. `/speckit.tasks` — 分解可执行任务（已完成 → `.specify/tasks/insurance-recommendation.md`）
6. `/speckit.analyze` — (可选) 一致性分析
7. `/speckit.checklist` — (可选) 质量检查
8. `/speckit.implement` — 执行实施

## 项目规范

- Constitution: `.specify/memory/constitution.md`
- Spec: `.specify/specs/insurance-recommendation.md`
- Plan: `.specify/plans/insurance-recommendation.md`
- Tasks: `.specify/tasks/insurance-recommendation.md`

## 约束

- 一期只支持华泰人寿产品
- API 无需认证（工具性质）
- 推荐结果必须包含免责声明

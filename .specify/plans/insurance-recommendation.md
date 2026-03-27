# Implementation Plan: 保险产品智能推荐系统

**Branch**: `main` | **Date**: 2026-03-27 | **Spec**: [.specify/specs/insurance-recommendation.md](specs/insurance-recommendation.md)

## Summary

构建一个基于 Python + FastAPI 的保险产品智能推荐 API。用户输入个人画像，系统按行业标准计算保费预算，匹配华泰人寿 49 个在售个人产品，输出完整保险配置方案（含预算分配、产品推荐、推荐理由）。

## Technical Context

**Language/Version**: Python 3.11+  
**Primary Dependencies**: FastAPI, httpx, beautifulsoup4, pydantic v2, pdftotext  
**Storage**: SQLite（单文件数据库，一期）  
**Testing**: pytest  
**Target Platform**: Linux 服务器  
**Project Type**: web-service（纯 API，JSON 输出）  
**Performance Goals**: API 响应 < 500ms  
**Constraints**: 无认证、单机部署、SQLite 单文件可迁移  
**Scale/Scope**: 49 个产品、6 个险种、5 个年龄段

## Constitution Check

| Principle | Status | Notes |
|-----------|--------|-------|
| I. 规范驱动开发 | ✅ | 本 spec 即规范 |
| II. 数据优先 | ✅ | 49 个产品数据已从华泰官网采集，字段覆盖 70%+ |
| III. Python + FastAPI | ✅ | 技术栈一致 |
| IV. 测试驱动 | ✅ | 核心逻辑有单元测试 |
| V. 保险行业合规 | ✅ | 推荐结果含免责声明，数据来自官方 |

## Project Structure

```text
ins-picker-spec/
├── CLAUDE.md                    # Claude Code 入口
├── README.md                    # 项目说明
├── requirements.txt             # Python 依赖
├── pyproject.toml               # 项目配置
├── .specify/
│   ├── memory/
│   │   └── constitution.md      # 项目宪法
│   ├── specs/
│   │   └── insurance-recommendation.md  # 功能规格
│   ├── plans/
│   │   └── insurance-recommendation.md  # 实施计划（本文件）
│   ├── tasks/
│   │   └── insurance-recommendation.md  # 任务分解
│   ├── templates/               # spec-kit 模板
│   ├── scripts/bash/            # 辅助脚本
│   └── memory/conventions/      # 编码规范
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI 入口
│   ├── config.py                # 配置管理
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py              # 用户输入模型 (UserProfile)
│   │   ├── product.py           # 产品模型 (InsuranceProduct)
│   │   ├── recommendation.py    # 推荐结果模型 (RecommendationPlan)
│   │   └── enums.py             # 枚举（险种、职业、家庭角色）
│   ├── services/
│   │   ├── __init__.py
│   │   ├── budget.py            # 预算计算服务
│   │   ├── matcher.py           # 产品匹配服务
│   │   ├── filter.py            # 用户画像过滤（年龄/职业）
│   │   └── recommender.py       # 推荐引擎（编排服务）
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── recommend.py         # POST /api/v1/recommend
│   │   ├── products.py          # GET /api/v1/products
│   │   └── insurance_types.py   # GET /api/v1/insurance-types
│   ├── data/
│   │   ├── __init__.py
│   │   └── database.py          # SQLite 连接管理
│   └── scraper/
│       ├── __init__.py
│       └── parser.py            # 条款解析器
├── scripts/
│   ├── scrape.py                # 数据采集入口
│   ├── parse_clauses.py         # 条款 PDF 解析
│   ├── extract_rate_table.py    # 费率表提取
│   └── seed_db.py              # 初始化数据库
├── tests/
│   ├── __init__.py
│   ├── test_budget.py           # 预算计算测试
│   ├── test_filter.py           # 过滤逻辑测试
│   ├── test_matcher.py          # 产品匹配测试
│   └── test_api.py             # API 接口测试
├── data/
│   └── ins_picker.db            # SQLite 数据库（gitignore）
└── .gitignore
```

## Complexity Tracking

无 Constitution 违规，无需额外复杂性论证。

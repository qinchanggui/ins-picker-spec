# ins-picker-spec

保险产品智能推荐系统 — 基于 spec-kit 规范驱动开发

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 初始化数据库（从源数据导入华泰49个产品）
python3 scripts/seed_db.py

# 启动服务
uvicorn app:app --host 0.0.0.0 --port 8000 --reload

# 访问 Swagger 文档
open http://localhost:8000/docs
```

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/v1/recommend | 获取保险配置方案 |
| GET | /api/v1/products | 查询产品列表 |
| GET | /api/v1/products/{id} | 产品详情 |
| GET | /api/v1/insurance-types | 险种说明 |
| GET | /api/v1/budget-calc | 保费预算计算 |
| GET | /health | 健康检查 |

## 技术栈

- Python 3.11+ / FastAPI / SQLite / pydantic v2
- 数据源：华泰人寿官网公开信息披露（49 个在售个人产品）

## 项目规范

使用 spec-kit 规范驱动开发，文档位于 `.specify/` 目录。

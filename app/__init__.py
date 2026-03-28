"""FastAPI 应用入口"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="根据用户个人情况，智能推荐华泰人寿保险配置方案",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    from app.routers import recommend, products, insurance_types, plan, compare, advisor
    app.include_router(recommend.router, prefix="/api/v1", tags=["推荐"])
    app.include_router(products.router, prefix="/api/v1", tags=["产品"])
    app.include_router(insurance_types.router, prefix="/api/v1", tags=["险种与预算"])
    app.include_router(plan.router, prefix="/api/v1", tags=["配置规划"])
    app.include_router(compare.router, prefix="/api/v1", tags=["产品对比"])
    app.include_router(advisor.router, prefix="/api/v1", tags=["智能问答"])

    @app.get("/health")
    def health_check():
        return {"status": "ok", "version": settings.app_version}

    return app


app = create_app()

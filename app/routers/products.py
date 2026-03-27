"""产品查询接口 — GET /api/v1/products, GET /api/v1/products/{id}"""

from fastapi import APIRouter, HTTPException, Query

from app.models.product import ProductListItem, ProductDetail
from app.data.database import execute_query, execute_one

router = APIRouter()


@router.get("/products", response_model=list[ProductListItem], summary="查询产品列表")
def list_products(
    insurance_type: str | None = Query(None, description="险种代码，如 medical"),
    age: int | None = Query(None, ge=0, le=120, description="年龄"),
    occupation_class: int | None = Query(None, ge=1, le=6, description="职业类别"),
):
    """按险种、年龄、职业类别筛选产品"""
    conditions = []
    params: list = []

    if insurance_type:
        conditions.append("insurance_type = ?")
        params.append(insurance_type)
    if age is not None:
        conditions.append("target_age_min <= ?")
        params.append(age)
        conditions.append("target_age_max >= ?")
        params.append(age)
    if occupation_class is not None:
        conditions.append("occupation_limit >= ?")
        params.append(occupation_class)

    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    sql = f"SELECT id, name, insurance_type, target_age_min, target_age_max, occupation_limit, coverage_period, premium_range, highlights FROM insurance_products {where} ORDER BY id"
    rows = execute_query(sql, tuple(params))
    return [ProductListItem(**row) for row in rows]


@router.get("/products/{product_id}", response_model=ProductDetail, summary="产品详情")
def get_product(product_id: int):
    """获取单个产品的详细信息"""
    row = execute_one("SELECT * FROM insurance_products WHERE id = ?", (product_id,))
    if not row:
        raise HTTPException(status_code=404, detail="产品不存在")
    return ProductDetail(**row)

"""产品过滤服务"""

from app.data.database import execute_query
from app.models.product import InsuranceProduct


def filter_products(
    age: int | None = None,
    occupation_class: int | None = None,
    insurance_type: str | None = None,
) -> list[InsuranceProduct]:
    """
    按条件过滤产品。
    - age: 只保留投保年龄范围内的产品
    - occupation_class: 只保留职业限制 >= 该值的产品
    - insurance_type: 只保留指定险种
    """
    conditions = []
    params: list = []

    if age is not None:
        conditions.append("target_age_min <= ?")
        params.append(age)
        conditions.append("target_age_max >= ?")
        params.append(age)

    if occupation_class is not None:
        conditions.append("occupation_limit >= ?")
        params.append(occupation_class)

    if insurance_type:
        conditions.append("insurance_type = ?")
        params.append(insurance_type)

    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    sql = f"SELECT * FROM insurance_products {where} ORDER BY id"

    rows = execute_query(sql, tuple(params))
    return [InsuranceProduct(**row) for row in rows]


def filter_by_occupation_rules(
    products: list[InsuranceProduct],
    occupation_class: int,
) -> list[InsuranceProduct]:
    """
    根据职业规则表过滤产品。
    查询 occupation_rules 获取该职业允许的险种。
    """
    from app.data.database import execute_one

    rule = execute_one(
        "SELECT allowed_types FROM occupation_rules WHERE occupation_class = ?",
        (occupation_class,),
    )
    if not rule:
        return products

    import json
    allowed = set(json.loads(rule["allowed_types"]))
    return [p for p in products if p.insurance_type in allowed]

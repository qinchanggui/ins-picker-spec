"""产品对比接口 — POST /api/v1/compare"""

import json

from fastapi import APIRouter, HTTPException

from app.models.compare import CompareRequest, CompareResult, CompareItem
from app.data.database import execute_query
from app.models.enums import InsuranceType, INSURANCE_TYPE_NAMES

router = APIRouter()


def _parse_json_list(s: str) -> list[str]:
    """安全解析 JSON 列表"""
    if not s or s in ("[]", ""):
        return []
    try:
        result = json.loads(s)
        if isinstance(result, list):
            return [str(item) for item in result]
    except (json.JSONDecodeError, TypeError):
        pass
    return []


def _get_type_name(ins_type: str) -> str:
    """获取险种中文名"""
    try:
        return INSURANCE_TYPE_NAMES.get(InsuranceType(ins_type), ins_type)
    except (ValueError, KeyError):
        return ins_type


def _build_summary(items: list[CompareItem]) -> list[str]:
    """生成对比摘要"""
    if len(items) < 2:
        return []

    summaries = []

    # 按保障丰富度对比
    for item in items:
        if item.highlights or item.coverage_items:
            feature_count = len(item.highlights) + len(item.coverage_items)
            if feature_count >= 5:
                summaries.append(f"{item.product_name}：保障内容丰富，覆盖面广")
                break

    # 按险种适用场景
    type_groups: dict[str, list[CompareItem]] = {}
    for item in items:
        type_groups.setdefault(item.insurance_type, []).append(item)

    for ins_type, group in type_groups.items():
        if len(group) > 1:
            standalone = [i for i in group if i.is_standalone]
            supplementary = [i for i in group if not i.is_standalone]
            if standalone and supplementary:
                names = "、".join(i.product_name for i in standalone)
                summaries.append(f"独立投保推荐：{names}")
            if supplementary:
                summaries.append(f"注意：{'、'.join(i.product_name for i in supplementary)} 为附加险，需搭配主险")

    # 按等待期对比
    def _waiting_days(s: str) -> int:
        try:
            return int(s.replace("天", ""))
        except (ValueError, AttributeError):
            return 999

    waiting_items = [i for i in items if i.waiting_period and i.waiting_period not in ("无", "0天")]
    if len(waiting_items) >= 2:
        shortest = min(waiting_items, key=lambda x: _waiting_days(x.waiting_period))
        summaries.append(f"等待期最短：{shortest.product_name}（{shortest.waiting_period}）")

    return summaries


@router.post("/compare", response_model=CompareResult, summary="产品对比")
def compare_products(request: CompareRequest) -> CompareResult:
    """横向对比多个保险产品的保障内容、投保条件等"""
    ids = request.product_ids
    placeholders = ",".join("?" * len(ids))
    rows = execute_query(
        f"SELECT * FROM insurance_products WHERE id IN ({placeholders})",
        tuple(ids),
    )

    if not rows:
        raise HTTPException(status_code=404, detail="未找到任何匹配产品")

    found_ids = {row["id"] for row in rows}
    missing = set(ids) - found_ids
    if missing:
        raise HTTPException(status_code=404, detail=f"产品不存在：{missing}")

    # 保持请求顺序
    rows.sort(key=lambda r: ids.index(r["id"]))

    items = []
    for row in rows:
        waiting = row.get("waiting_period", 0)
        waiting_str = f"{waiting}天" if waiting and waiting > 0 else "无"

        deductible = row.get("deductible", "") or ""
        suitable_for = _parse_json_list(row.get("suitable_for", ""))
        coverage_items = _parse_json_list(row.get("coverage_items", ""))
        highlights = _parse_json_list(row.get("highlights", ""))
        ins_type = row.get("insurance_type", "")

        items.append(CompareItem(
            product_id=row["id"],
            product_name=row["name"],
            insurance_type=ins_type,
            insurance_type_name=_get_type_name(ins_type),
            target_age_range=f"{row.get('target_age_min', 0)}-{row.get('target_age_max', 100)}岁",
            coverage_period=row.get("coverage_period", "") or "",
            waiting_period=waiting_str,
            deductible=deductible,
            is_standalone="附加" not in row["name"],
            coverage_items=coverage_items,
            suitable_for=suitable_for,
            highlights=highlights,
        ))

    dimensions = [
        "产品名", "险种", "投保年龄", "保障期限", "等待期",
        "免赔额", "是否独立投保", "保障责任", "适合人群",
    ]

    return CompareResult(
        products=items,
        dimensions=dimensions,
        summary=_build_summary(items),
    )

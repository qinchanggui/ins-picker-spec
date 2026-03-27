"""产品匹配服务"""

import json

from app.models.product import InsuranceProduct


def match_products_for_type(
    products: list[InsuranceProduct],
    insurance_type: str,
    top_n: int = 3,
) -> list[InsuranceProduct]:
    """为指定险种从候选产品中选出最佳匹配"""
    typed = [p for p in products if p.insurance_type == insurance_type]
    if not typed:
        return []

    # 按评分排序：有亮点 > 无亮点，有详细数据 > 无详细数据
    def score(p: InsuranceProduct) -> int:
        s = 0
        if p.highlights and p.highlights not in ("[]", '["官网在售产品"]'):
            s += 2
        if p.coverage_items and p.coverage_items != "[]":
            s += 2
        if p.rate_data:
            s += 3
        if p.suitable_for:
            s += 1
        return s

    typed.sort(key=score, reverse=True)
    return typed[:top_n]


def generate_reason(
    product: InsuranceProduct,
    age: int,
    annual_income: float,
) -> str:
    """生成推荐理由（匹配原因+核心亮点+关键数据）"""
    parts = []

    # 匹配原因
    parts.append(f"匹配原因：符合您的年龄范围（{product.target_age_min}-{product.target_age_max}岁）和险种需求")

    # 核心亮点
    highlights = _parse_json_list(product.highlights)
    if highlights:
        parts.append(f"核心亮点：{'、'.join(highlights[:3])}")
    elif product.coverage_items:
        items = _parse_json_list(product.coverage_items)
        if items:
            parts.append(f"核心亮点：{'、'.join(items[:3])}")

    # 关键数据
    data_parts = []
    if product.coverage_period:
        data_parts.append(f"保障期限{product.coverage_period}")
    if product.waiting_period and product.waiting_period > 0:
        data_parts.append(f"等待期{product.waiting_period}天")
    if product.deductible:
        data_parts.append(f"免赔额{product.deductible}")
    if product.payment_period:
        data_parts.append(f"缴费期{product.payment_period}")
    if data_parts:
        parts.append(f"关键数据：{'、'.join(data_parts)}")

    return "；".join(parts)


def generate_pros(product: InsuranceProduct) -> list[str]:
    """生成优点列表"""
    pros = []
    highlights = _parse_json_list(product.highlights)
    for h in highlights[:3]:
        pros.append(h)

    items = _parse_json_list(product.coverage_items)
    for item in items[:2]:
        if item not in pros:
            pros.append(item)

    suitable = _parse_json_list(product.suitable_for)
    if suitable:
        pros.append(f"适合人群：{'、'.join(suitable[:2])}")

    # 独立投保标记为优点
    if "附加" not in product.name:
        pros.append("可独立投保")
    else:
        pros.append("可叠加主险保障")

    return pros


def generate_cons(product: InsuranceProduct) -> list[str]:
    """生成缺点/注意事项列表"""
    cons = []

    # 附加险需标注
    if "附加" in product.name:
        cons.append("需搭配主险购买")

    # 等待期标注
    if product.waiting_period and product.waiting_period > 0:
        cons.append(f"等待期{product.waiting_period}天")

    # 1年期标注续保
    if product.coverage_period and "1年" in product.coverage_period:
        cons.append("需每年续保")

    return cons


def determine_tag(index: int, total: int) -> str:
    """根据排序位置确定标签"""
    if total <= 1:
        return "首选"
    if index == 0:
        return "首选"
    elif index == 1:
        return "备选"
    else:
        return "经济款"


def check_is_standalone(product_name: str) -> bool:
    """检查是否可独立投保"""
    return "附加" not in product_name


def _parse_json_list(s: str) -> list[str]:
    """安全解析 JSON 列表"""
    if not s or s in ("[]", ""):
        return []
    try:
        result = json.loads(s)
        if isinstance(result, list):
            return [str(item) for item in result]
        if isinstance(result, dict):
            return [str(v) for v in result.values()]
    except (json.JSONDecodeError, TypeError):
        pass
    return []

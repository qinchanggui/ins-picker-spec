"""保费估算服务 — 基于费率数据的精确保算 + premium_range 区间估算"""

from __future__ import annotations

import json

# premium_range 到保费区间的大致映射（元/年，基于行业参考值）
# P1 = 低端产品，P2 = 中端，P3 = 高端/高保额，P4 = 顶级
_PREMIUM_RANGE_MAP: dict[str, dict[str, tuple[float, float]]] = {
    "P1": {
        "medical": (150, 500),
        "critical_illness": (300, 800),
        "accident": (50, 200),
        "life": (300, 1500),
        "annuity": (1000, 3000),
    },
    "P2": {
        "medical": (300, 800),
        "critical_illness": (500, 1500),
        "accident": (100, 400),
        "life": (800, 3000),
        "annuity": (2000, 5000),
    },
    "P3": {
        "medical": (500, 1200),
        "critical_illness": (800, 2500),
        "accident": (150, 600),
        "life": (1500, 5000),
        "annuity": (3000, 10000),
    },
    "P4": {
        "medical": (800, 2000),
        "critical_illness": (1500, 4000),
        "accident": (300, 1000),
        "life": (3000, 10000),
        "annuity": (5000, 30000),
    },
}

# 无 premium_range 时按险种的行业参考区间
_DEFAULT_RANGES: dict[str, tuple[float, float]] = {
    "medical": (200, 800),
    "critical_illness": (300, 1500),
    "accident": (80, 300),
    "life": (800, 5000),
    "annuity": (2000, 10000),
    "pension": (12000, 12000),
}


def estimate_premium(
    insurance_type: str,
    age: int,
    annual_income_wan: float,
    budget_amount_wan: float = 0.0,
    product: object | None = None,
) -> float:
    """
    估算单个险种的年保费（元）。

    优先级：
    1. 从产品的 rate_data 精确查找（有社保优先）
    2. 从产品的 premium_range 区间估算（考虑年龄调整系数）
    3. 按险种行业参考值估算（考虑收入和年龄）

    参数:
        insurance_type: 险种代码
        age: 年龄
        annual_income_wan: 年收入（万元）
        budget_amount_wan: 该险种的预算分配金额（万元），可选
        product: InsuranceProduct 对象，可选，用于精确保算

    返回:
        预估年保费（元），-1 表示无法估算
    """
    # 1. 尝试从 rate_data 精确估算
    if product is not None:
        rate_premium = _estimate_from_rate_data(product, age)
        if rate_premium > 0:
            return rate_premium

    # 2. 尝试从 premium_range 区间估算
    if product is not None and hasattr(product, "premium_range") and product.premium_range:
        range_premium = _estimate_from_premium_range(
            insurance_type, age, product.premium_range
        )
        if range_premium > 0:
            return range_premium

    # 3. 回退到通用估算
    return _estimate_generic(insurance_type, age, annual_income_wan, budget_amount_wan)


def estimate_premium_from_rate_data(product: object, age: int) -> float:
    """单独调用：从产品 rate_data 估算保费"""
    return _estimate_from_rate_data(product, age)


def get_premium_range_for_product(product: object) -> tuple[float, float]:
    """获取产品的保费估算区间"""
    if not hasattr(product, "premium_range") or not product.premium_range:
        return _DEFAULT_RANGES.get(product.insurance_type, (200, 2000))
    return _estimate_from_premium_range(
        product.insurance_type,
        25,  # 中间年龄
        product.premium_range,
        return_range=True,  # type: ignore
    )


def estimate_product_premium(
    product: object,
    age: int,
    annual_income_wan: float,
    insurance_type: str = "",
    budget_amount_wan: float = 0.0,
) -> float:
    """
    对单个产品进行保费估算（供 matcher 调用）。

    与 estimate_premium 相同，但参数更灵活。
    """
    it = insurance_type or (product.insurance_type if hasattr(product, "insurance_type") else "")
    return estimate_premium(it, age, annual_income_wan, budget_amount_wan, product)


# ── 内部函数 ──────────────────────────────────────────────

def _estimate_from_rate_data(product: object, age: int) -> float:
    """从产品的 rate_data JSON 中精确查找对应年龄的保费"""
    if not hasattr(product, "rate_data") or not product.rate_data:
        return -1.0

    try:
        data = json.loads(product.rate_data)
    except (json.JSONDecodeError, TypeError):
        return -1.0

    if not isinstance(data, dict):
        return -1.0

    # 遍历年龄段，找到匹配的
    for _key, value in data.items():
        if not isinstance(value, dict):
            continue
        min_age = value.get("min_age", 0)
        max_age = value.get("max_age", 120)
        if min_age <= age <= max_age:
            plans = value.get("plans", {})
            if plans and isinstance(plans, dict):
                # 取第一个计划
                first_plan = next(iter(plans.values()), {})
                if isinstance(first_plan, dict):
                    social = first_plan.get("social", 0)
                    non_social = first_plan.get("non_social", 0)
                    # 优先返回社保价格
                    if social and social > 0:
                        return float(social)
                    if non_social and non_social > 0:
                        return float(non_social)

    return -1.0


def _estimate_from_premium_range(
    insurance_type: str,
    age: int,
    premium_range: str,
    return_range: bool = False,
) -> float | tuple[float, float]:
    """
    根据 premium_range 和年龄估算保费。

    premium_range（P1-P4）对应不同价格区间，
    再根据年龄在该区间内做线性插值。
    """
    range_map = _PREMIUM_RANGE_MAP.get(premium_range, {})
    base_range = range_map.get(insurance_type)
    if not base_range:
        base_range = _DEFAULT_RANGES.get(insurance_type, (200, 2000))

    low, high = base_range

    # 年龄调整系数：在区间内微调
    # 18-30岁取区间较低端，30-50岁取中间，50+取较高端
    if age <= 25:
        age_ratio = 0.2
    elif age <= 30:
        age_ratio = 0.3
    elif age <= 40:
        age_ratio = 0.5
    elif age <= 50:
        age_ratio = 0.7
    elif age <= 60:
        age_ratio = 0.85
    else:
        age_ratio = 0.95

    estimated = low + (high - low) * age_ratio

    if return_range:
        return (low, high)
    return round(estimated, 0)


def _estimate_generic(
    insurance_type: str,
    age: int,
    annual_income_wan: float,
    budget_amount_wan: float = 0.0,
) -> float:
    """
    通用保费估算（兜底方案）。

    比旧版更精细：
    - 意外险：按年龄+收入分档，考虑保额需求
    - 医疗险：基于百万医疗行业费率曲线
    - 重疾险：区分消费型和返还型
    - 寿险：区分定期和终身
    - 年金：按预算比例
    """
    annual_income_yuan = annual_income_wan * 10000

    match insurance_type:
        case "accident":
            # 意外险：主要按年龄，微调收入
            base = 100
            age_add = max(0, (age - 20) * 2)
            # 收入微调：高收入可以配更高保额，保费略高
            income_factor = 1.0 + max(0, min(annual_income_wan - 5, 50)) * 0.005
            return round((base + age_add) * income_factor, 0)

        case "medical":
            # 百万医疗：基于行业费率曲线（更精确）
            if age <= 5:
                premium = 400 + age * 30
            elif age <= 10:
                premium = 550 + (age - 5) * 20
            elif age <= 15:
                premium = 650 + (age - 10) * 15
            elif age <= 20:
                premium = 725 + (age - 15) * 10
            elif age <= 25:
                premium = 775 + (age - 20) * 8
            elif age <= 30:
                premium = 815 + (age - 25) * 12
            elif age <= 35:
                premium = 875 + (age - 30) * 18
            elif age <= 40:
                premium = 965 + (age - 35) * 22
            elif age <= 45:
                premium = 1075 + (age - 40) * 28
            elif age <= 50:
                premium = 1215 + (age - 45) * 35
            elif age <= 55:
                premium = 1390 + (age - 50) * 45
            elif age <= 60:
                premium = 1615 + (age - 55) * 55
            elif age <= 65:
                premium = 1890 + (age - 60) * 70
            else:
                premium = 2240 + (age - 65) * 100
            return round(max(premium, 200), 0)

        case "critical_illness":
            # 重疾险：消费型 vs 返还型
            # 消费型：保费较低
            # 返还型：保费约是消费型的 1.5-2 倍
            base_percent = 0.015  # 消费型重疾约年收入的 1.5%
            if age <= 25:
                age_factor = 0.7
            elif age <= 30:
                age_factor = 0.85
            elif age <= 35:
                age_factor = 1.0
            elif age <= 40:
                age_factor = 1.2
            elif age <= 45:
                age_factor = 1.5
            elif age <= 50:
                age_factor = 1.8
            elif age <= 55:
                age_factor = 2.2
            else:
                age_factor = 2.8

            premium = annual_income_yuan * base_percent * age_factor
            return round(max(premium, 300), 0)

        case "life":
            # 寿险：区分定期和终身
            # 定期寿险：低保费高保额（适合经济支柱）
            # 终身寿险：有储蓄属性，保费较高
            base_percent = 0.008  # 定期寿险约年收入的 0.8%
            if age <= 25:
                age_factor = 0.6
            elif age <= 30:
                age_factor = 0.75
            elif age <= 35:
                age_factor = 0.9
            elif age <= 40:
                age_factor = 1.1
            elif age <= 45:
                age_factor = 1.3
            elif age <= 50:
                age_factor = 1.6
            elif age <= 55:
                age_factor = 2.0
            else:
                age_factor = 2.5

            premium = annual_income_yuan * base_percent * age_factor
            return round(max(premium, 200), 0)

        case "annuity":
            # 年金：按预算分配比例估算
            if budget_amount_wan > 0:
                return round(budget_amount_wan * 10000, 0)
            # 默认年收入的 3-8%，年龄越大比例越高
            if age <= 30:
                percent = 0.03
            elif age <= 40:
                percent = 0.05
            elif age <= 50:
                percent = 0.07
            else:
                percent = 0.08
            return round(annual_income_yuan * percent, 0)

        case "pension":
            return 12000.0

        case _:
            return -1.0

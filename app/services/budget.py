"""预算计算服务 — 支持收入水平动态调整"""

from app.data.database import execute_one
from app.models.enums import (
    FamilyRole,
    InsuranceType,
    INSURANCE_TYPE_NAMES,
    get_age_group,
)
from app.models.recommendation import BudgetAllocation


# 收入等级定义（万元/年）
_INCOME_LEVELS = {
    "very_low": 5,    # < 5万：极低收入
    "low": 10,        # < 10万：低收入
    "medium": 30,     # < 30万：中等收入
    "high": 100,      # < 100万：高收入
    # >= 100万：超高收入
}


def _get_income_level(annual_income: float) -> str:
    """判断收入等级"""
    if annual_income < _INCOME_LEVELS["very_low"]:
        return "very_low"
    if annual_income < _INCOME_LEVELS["low"]:
        return "low"
    if annual_income < _INCOME_LEVELS["medium"]:
        return "medium"
    if annual_income < _INCOME_LEVELS["high"]:
        return "high"
    return "very_high"


# 低收入场景的预算分配覆盖（优先保障型）
_LOW_INCOME_OVERRIDES: dict[str, dict[str, float]] = {
    # 未婚低收入：优先医疗+意外+重疾，大幅降低寿险和年金
    "single": {
        "medical_percent": 30.0,
        "critical_illness_percent": 30.0,
        "accident_percent": 20.0,
        "life_percent": 10.0,
        "annuity_percent": 5.0,
        "pension_percent": 5.0,
        "total_min_percent": 3.0,
        "total_max_percent": 6.0,
    },
    "married_primary": {
        "medical_percent": 25.0,
        "critical_illness_percent": 25.0,
        "accident_percent": 15.0,
        "life_percent": 20.0,
        "annuity_percent": 5.0,
        "pension_percent": 10.0,
        "total_min_percent": 5.0,
        "total_max_percent": 8.0,
    },
    "married_secondary": {
        "medical_percent": 30.0,
        "critical_illness_percent": 30.0,
        "accident_percent": 20.0,
        "life_percent": 10.0,
        "annuity_percent": 5.0,
        "pension_percent": 5.0,
        "total_min_percent": 3.0,
        "total_max_percent": 6.0,
    },
    "parent": {
        "medical_percent": 25.0,
        "critical_illness_percent": 25.0,
        "accident_percent": 15.0,
        "life_percent": 15.0,
        "annuity_percent": 5.0,
        "pension_percent": 15.0,
        "total_min_percent": 5.0,
        "total_max_percent": 8.0,
    },
    "retired": {
        "medical_percent": 40.0,
        "critical_illness_percent": 10.0,
        "accident_percent": 15.0,
        "life_percent": 0.0,
        "annuity_percent": 10.0,
        "pension_percent": 25.0,
        "total_min_percent": 3.0,
        "total_max_percent": 5.0,
    },
}

# 高收入场景的预算分配覆盖（更全面）
_HIGH_INCOME_OVERRIDES: dict[str, dict[str, float]] = {
    "single": {
        "medical_percent": 10.0,
        "critical_illness_percent": 25.0,
        "accident_percent": 5.0,
        "life_percent": 25.0,
        "annuity_percent": 25.0,
        "pension_percent": 10.0,
        "total_min_percent": 8.0,
        "total_max_percent": 12.0,
    },
    "married_primary": {
        "medical_percent": 8.0,
        "critical_illness_percent": 20.0,
        "accident_percent": 5.0,
        "life_percent": 22.0,
        "annuity_percent": 30.0,
        "pension_percent": 15.0,
        "total_min_percent": 10.0,
        "total_max_percent": 15.0,
    },
}


def calculate_budget(
    annual_income: float,
    family_role: FamilyRole,
    age: int,
) -> tuple[float, float, list[BudgetAllocation]]:
    """
    计算保费预算和各险种分配。
    返回 (预算下限, 预算上限, 分配列表)
    """
    age_group = get_age_group(age)
    income_level = _get_income_level(annual_income)
    role_value = family_role.value

    # 1. 从数据库查询基础预算规则
    rule = execute_one(
        "SELECT * FROM budget_rules WHERE age_group = ? AND family_role = ?",
        (age_group.value, role_value),
    )

    if rule:
        total_min = rule["total_min_percent"] / 100 * annual_income
        total_max = rule["total_max_percent"] / 100 * annual_income

        type_percent_map = {
            InsuranceType.MEDICAL: rule["medical_percent"],
            InsuranceType.CRITICAL_ILLNESS: rule["critical_illness_percent"],
            InsuranceType.ACCIDENT: rule["accident_percent"],
            InsuranceType.LIFE: rule["life_percent"],
            InsuranceType.ANNUITY: rule["annuity_percent"],
            InsuranceType.PENSION: rule["pension_percent"],
        }
    else:
        total_min, total_max, type_percent_map = _default_budget(annual_income, age)

    # 2. 根据收入水平动态调整分配
    if income_level in ("very_low", "low"):
        override = _LOW_INCOME_OVERRIDES.get(role_value)
        if override:
            total_min = override["total_min_percent"] / 100 * annual_income
            total_max = override["total_max_percent"] / 100 * annual_income
            type_percent_map = {
                InsuranceType.MEDICAL: override["medical_percent"],
                InsuranceType.CRITICAL_ILLNESS: override["critical_illness_percent"],
                InsuranceType.ACCIDENT: override["accident_percent"],
                InsuranceType.LIFE: override["life_percent"],
                InsuranceType.ANNUITY: override["annuity_percent"],
                InsuranceType.PENSION: override["pension_percent"],
            }
    elif income_level in ("high", "very_high"):
        override = _HIGH_INCOME_OVERRIDES.get(role_value)
        if override:
            total_min = override["total_min_percent"] / 100 * annual_income
            total_max = override["total_max_percent"] / 100 * annual_income
            type_percent_map = {
                InsuranceType.MEDICAL: override["medical_percent"],
                InsuranceType.CRITICAL_ILLNESS: override["critical_illness_percent"],
                InsuranceType.ACCIDENT: override["accident_percent"],
                InsuranceType.LIFE: override["life_percent"],
                InsuranceType.ANNUITY: override["annuity_percent"],
                InsuranceType.PENSION: override["pension_percent"],
            }

    # 3. 生成预算分配列表
    avg_budget = (total_min + total_max) / 2
    allocations = []
    for ins_type, percent in type_percent_map.items():
        if percent <= 0:
            continue
        amount = avg_budget * percent / 100
        suggested = _suggest_coverage(ins_type, annual_income, age)
        allocations.append(
            BudgetAllocation(
                insurance_type=ins_type.value,
                insurance_type_name=INSURANCE_TYPE_NAMES[ins_type],
                percent=round(percent, 1),
                amount=round(amount, 4),
                suggested_coverage=suggested,
            )
        )

    return total_min, total_max, allocations


def get_income_level(annual_income: float) -> str:
    """公开接口：获取收入等级（供其他模块使用）"""
    return _get_income_level(annual_income)


def _default_budget(annual_income: float, age: int) -> tuple[float, float, dict]:
    """默认预算规则"""
    income_level = _get_income_level(annual_income)

    if income_level in ("very_low", "low"):
        total_min = annual_income * 0.03
        total_max = annual_income * 0.06
        defaults = {
            InsuranceType.MEDICAL: 30,
            InsuranceType.CRITICAL_ILLNESS: 30,
            InsuranceType.ACCIDENT: 20,
            InsuranceType.LIFE: 10,
            InsuranceType.ANNUITY: 5,
            InsuranceType.PENSION: 5,
        }
    else:
        total_min = annual_income * 0.05
        total_max = annual_income * 0.10
        avg = (total_min + total_max) / 2
        defaults = {
            InsuranceType.MEDICAL: 25,
            InsuranceType.CRITICAL_ILLNESS: 30,
            InsuranceType.ACCIDENT: 15,
            InsuranceType.LIFE: 20,
            InsuranceType.ANNUITY: 10,
        }

    # 老年人调整
    if age > 55:
        defaults = {
            InsuranceType.MEDICAL: 40,
            InsuranceType.ACCIDENT: 30,
            InsuranceType.ANNUITY: 20,
            InsuranceType.LIFE: 10,
        }

    return total_min, total_max, defaults


def _suggest_coverage(ins_type: InsuranceType, annual_income: float, age: int) -> str:
    """根据险种和收入建议保额"""
    income_wan = annual_income
    match ins_type:
        case InsuranceType.MEDICAL:
            return "200-400万（百万医疗）"
        case InsuranceType.CRITICAL_ILLNESS:
            coverage = max(30, min(income_wan * 3, 100))
            return f"{coverage:.0f}万"
        case InsuranceType.ACCIDENT:
            return f"{income_wan * 5:.0f}-{income_wan * 10:.0f}万"
        case InsuranceType.LIFE:
            return f"{income_wan * 10:.0f}万+（覆盖负债）"
        case InsuranceType.ANNUITY:
            return f"年缴{income_wan * 0.05:.1f}-{income_wan * 0.1:.1f}万"
        case InsuranceType.PENSION:
            return f"年缴1.2万（税优上限）"
        case _:
            return ""

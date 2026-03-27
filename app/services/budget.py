"""预算计算服务"""

from app.data.database import execute_one
from app.models.enums import (
    FamilyRole,
    InsuranceType,
    INSURANCE_TYPE_NAMES,
    get_age_group,
)
from app.models.recommendation import BudgetAllocation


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

    # 从数据库查询预算规则
    rule = execute_one(
        "SELECT * FROM budget_rules WHERE age_group = ? AND family_role = ?",
        (age_group.value, family_role.value),
    )

    if not rule:
        # 默认规则
        return _default_budget(annual_income, age)

    total_min = rule["total_min_percent"] / 100 * annual_income
    total_max = rule["total_max_percent"] / 100 * annual_income

    # 各险种分配
    type_percent_map = {
        InsuranceType.MEDICAL: rule["medical_percent"],
        InsuranceType.CRITICAL_ILLNESS: rule["critical_illness_percent"],
        InsuranceType.ACCIDENT: rule["accident_percent"],
        InsuranceType.LIFE: rule["life_percent"],
        InsuranceType.ANNUITY: rule["annuity_percent"],
        InsuranceType.PENSION: rule["pension_percent"],
    }

    allocations = []
    for ins_type, percent in type_percent_map.items():
        if percent <= 0:
            continue
        avg_budget = (total_min + total_max) / 2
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


def _default_budget(annual_income: float, age: int) -> tuple[float, float, list[BudgetAllocation]]:
    """默认预算规则"""
    total_min = annual_income * 0.05
    total_max = annual_income * 0.10
    avg = (total_min + total_max) / 2

    # 简单默认分配
    defaults = {
        InsuranceType.MEDICAL: 25,
        InsuranceType.CRITICAL_ILLNESS: 30,
        InsuranceType.ACCIDENT: 15,
        InsuranceType.LIFE: 20,
        InsuranceType.ANNUITY: 10,
    }

    # 老年人不推荐寿险和重疾
    if age > 55:
        defaults = {
            InsuranceType.MEDICAL: 40,
            InsuranceType.ACCIDENT: 30,
            InsuranceType.ANNUITY: 20,
            InsuranceType.LIFE: 10,
        }

    allocations = []
    for ins_type, percent in defaults.items():
        if percent <= 0:
            continue
        amount = avg * percent / 100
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


def _suggest_coverage(ins_type: InsuranceType, annual_income: float, age: int) -> str:
    """根据险种和收入建议保额"""
    income_wan = annual_income  # 万元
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

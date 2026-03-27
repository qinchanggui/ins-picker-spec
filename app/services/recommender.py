"""推荐引擎 — 编排服务"""

from app.config import settings
from app.models.enums import FamilyRole, InsuranceType, INSURANCE_TYPE_NAMES, get_age_group
from app.models.product import InsuranceProduct
from app.models.recommendation import (
    BudgetAllocation,
    RecommendedProduct,
    RecommendationPlan,
    UserProfileSummary,
)
from app.models.user import UserProfile
from app.services.budget import calculate_budget
from app.services.filter import filter_products, filter_by_occupation_rules
from app.services.matcher import match_products_for_type, generate_reason


def generate_recommendation(profile: UserProfile) -> RecommendationPlan:
    """生成推荐方案"""
    age = profile.age
    annual_income = profile.annual_income
    occupation_class = profile.occupation_class
    family_role = profile.family_role

    # 1. 用户画像摘要
    age_group = get_age_group(age)
    summary = UserProfileSummary(
        age=age,
        gender=profile.gender,
        occupation_class=occupation_class,
        annual_income=annual_income,
        family_role=family_role.value,
        age_group=age_group.value,
        dependents=profile.dependents,
    )

    # 2. 预算计算
    budget_min, budget_max, allocations = calculate_budget(
        annual_income, family_role, age
    )

    # 3. 产品过滤
    products = filter_products(age=age, occupation_class=occupation_class)
    products = filter_by_occupation_rules(products, occupation_class)

    # 4. 为每个险种推荐产品
    recommended = []
    for alloc in allocations:
        ins_type = alloc.insurance_type
        matched = match_products_for_type(products, ins_type, top_n=2)

        if not matched:
            continue

        for product in matched:
            reason = generate_reason(product, age, annual_income)
            status = ""

            # 已有保障抵扣
            if profile.existing_insurance:
                status = _check_existing(
                    profile.existing_insurance,
                    ins_type,
                    alloc.suggested_coverage,
                )

            recommended.append(
                RecommendedProduct(
                    product_id=product.id,
                    product_name=product.name,
                    insurance_type=ins_type,
                    coverage_period=product.coverage_period,
                    premium_range=product.premium_range,
                    reason=reason,
                    status=status,
                )
            )

    return RecommendationPlan(
        user_profile=summary,
        annual_budget_min=round(budget_min, 4),
        annual_budget_max=round(budget_max, 4),
        budget_allocations=allocations,
        recommended_products=recommended,
        disclaimer=settings.disclaimer,
    )


def _check_existing(
    existing: dict,
    insurance_type: str,
    suggested_coverage: str,
) -> str:
    """检查已有保障状态"""
    # 提取数字部分做比较
    existing_amount = existing.get(insurance_type)
    if existing_amount is None:
        return ""

    import re
    nums = re.findall(r"(\d+)", suggested_coverage)
    suggested_num = float(nums[0]) if nums else 0

    if suggested_num > 0 and existing_amount >= suggested_num:
        return "保障充足，预算可分配到其他险种"
    elif suggested_num > 0 and existing_amount > 0:
        gap = suggested_num - existing_amount
        return f"保额不足，建议补充{gap:.0f}万"
    else:
        return "已有，建议保留"

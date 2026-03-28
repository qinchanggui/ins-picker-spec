"""推荐引擎 — 编排服务（个性化推荐）"""

from app.config import settings
from app.models.enums import FamilyRole, InsuranceType, INSURANCE_TYPE_NAMES, get_age_group
from app.models.recommendation import (
    BudgetAllocation,
    RecommendedProduct,
    RecommendationPlan,
    UserProfileSummary,
)
from app.models.user import UserProfile
from app.services.budget import calculate_budget
from app.services.filter import filter_products, filter_by_occupation_rules
from app.services.matcher import (
    ScoringContext,
    ScoredProduct,
    select_top_products,
    generate_personalized_reason,
    generate_personalized_pros,
    generate_personalized_cons,
    check_is_standalone,
    _estimate_product_premium,
    _parse_json_list,
)


def generate_recommendation(profile: UserProfile) -> RecommendationPlan:
    """生成个性化推荐方案"""
    age = profile.age
    annual_income = profile.annual_income
    occupation_class = profile.occupation_class
    family_role = profile.family_role
    health_status = profile.health_status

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

    # 4. 为每个险种精选推荐（个性化评分）
    recommended: list[RecommendedProduct] = []
    warnings: list[str] = []
    all_scored: list[tuple[str, list[ScoredProduct]]] = []  # (险种, 评分产品列表)

    for alloc in allocations:
        ins_type = alloc.insurance_type
        type_name = INSURANCE_TYPE_NAMES.get(InsuranceType(ins_type), ins_type)

        # 构建评分上下文
        ctx = ScoringContext(
            age=age,
            gender=profile.gender,
            annual_income_wan=annual_income,
            budget_amount_wan=alloc.amount,
            insurance_type=ins_type,
            family_role=family_role.value,
            health_status=health_status,
            has_social_insurance=profile.has_social_insurance,
        )

        # 先按险种过滤，再精选 top 3
        type_products = [p for p in products if p.insurance_type == ins_type]
        scored = select_top_products(type_products, ctx, top_n=3)
        all_scored.append((ins_type, scored))

        if not scored:
            warnings.append(f"{type_name}：暂无匹配产品")
            continue

        # 检查是否全为附加险
        all_supplementary = all(not s.product.name or "附加" in s.product.name for s in scored)
        if all_supplementary:
            warnings.append(f"{type_name}：当前仅有附加险产品，需搭配主险投保")

        for sp in scored:
            reason = generate_personalized_reason(sp, ctx)
            pros = generate_personalized_pros(sp, ctx)
            cons = generate_personalized_cons(sp, ctx)

            # 已有保障抵扣
            status = ""
            if profile.existing_insurance:
                status = _check_existing(
                    profile.existing_insurance,
                    ins_type,
                    alloc.suggested_coverage,
                )

            # 个性化注意事项
            health_note = _check_health_status(health_status, ins_type)

            # 精确保费估算
            from app.services.premium import estimate_premium
            premium = estimate_premium(
                ins_type, age, annual_income, alloc.amount, sp.product,
            )

            # 生成对比说明（备选产品与首选的差异）
            comparison = ""
            if sp.tag == "备选" and len(scored) > 1:
                best = scored[0]
                comparison = _generate_comparison(sp, best, ins_type)

            recommended.append(
                RecommendedProduct(
                    product_id=sp.product.id,
                    product_name=sp.product.name,
                    insurance_type=ins_type,
                    coverage_period=sp.product.coverage_period,
                    premium_range=sp.product.premium_range,
                    reason=reason,
                    status=status,
                    pros=pros,
                    cons=cons,
                    tag=sp.tag,
                    is_standalone=check_is_standalone(sp.product.name),
                    health_note=health_note,
                    estimated_premium=premium,
                    comparison=comparison,
                )
            )

    # 5. 低收入场景补充建议
    if annual_income < 10:
        priority = _generate_low_income_advice(allocations, recommended)
        if priority:
            warnings.append(priority)

    # 6. 健康告知过滤：移除不适宜的产品
    if health_status == "high_risk":
        allowed = {"accident", "medical"}
        recommended = [r for r in recommended if r.insurance_type in allowed]

    # 7. 按险种优先级排序（医疗 > 重疾 > 意外 > 寿险 > 年金）
    type_order = {
        "medical": 0, "critical_illness": 1, "accident": 2,
        "life": 3, "annuity": 4, "pension": 5,
    }
    recommended.sort(key=lambda r: (type_order.get(r.insurance_type, 99),
                                     0 if r.tag == "首选" else 1 if r.tag == "备选" else 2))

    return RecommendationPlan(
        user_profile=summary,
        annual_budget_min=round(budget_min, 4),
        annual_budget_max=round(budget_max, 4),
        budget_allocations=allocations,
        recommended_products=recommended,
        warnings=warnings,
        disclaimer=settings.disclaimer,
    )


def _generate_low_income_advice(
    allocations: list[BudgetAllocation],
    recommended: list[RecommendedProduct],
) -> str:
    """低收入场景的补充建议"""
    if not recommended:
        return ""

    # 计算各险种预估总保费
    premiums = {}
    for r in recommended:
        if r.estimated_premium > 0:
            premiums.setdefault(r.insurance_type, []).append(r.estimated_premium)

    total_est = sum(min(v) for v in premiums.values())
    budget_min = sum(a.amount for a in allocations) / 2 * 10000

    if total_est > budget_min * 1.2:
        parts = ["💡 低收入投保建议："]
        parts.append("① 优先配置「百万医疗险+意外险」（合计约500-800元/年），覆盖最基础的医疗和意外风险")
        parts.append("② 重疾险和寿险可等收入增长后再补充，不必一步到位")
        parts.append("③ 选择消费型产品（非返还型），用最小成本获得最大保障")
        return "\n".join(parts)

    return ""


def _check_health_status(health_status: str, insurance_type: str) -> str:
    """根据健康状况和险种生成健康告知提示"""
    if health_status == "good":
        return ""
    if health_status == "substandard":
        if insurance_type in ("critical_illness", "life"):
            return "健康告知审核较严格，投保前请如实告知健康状况"
        return "投保前请如实告知健康状况"
    if health_status == "high_risk":
        if insurance_type == "accident":
            return ""
        if insurance_type == "medical":
            return "部分医疗险对既往症可能除外，请仔细阅读健康告知"
        return "该险种对健康状况要求较高，建议咨询人工核保"
    return ""


def _check_existing(
    existing: dict,
    insurance_type: str,
    suggested_coverage: str,
) -> str:
    """检查已有保障状态"""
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


def _generate_comparison(
    current: "ScoredProduct",
    best: "ScoredProduct",
    insurance_type: str,
) -> str:
    """
    生成备选产品与首选产品的对比说明。

    对比维度：保费差异、保障差异、公司差异。
    """
    parts = []

    # 1. 保费对比（预算适配分越高 = 越便宜）
    cur_budget = current.dimension_scores.get("预算适配", 0)
    best_budget = best.dimension_scores.get("预算适配", 0)

    if cur_budget > best_budget + 5:
        parts.append("保费相对更低，性价比更高")
    elif cur_budget < best_budget - 5:
        parts.append("保费略高于首选")

    # 2. 保障对比
    cur_coverage = current.dimension_scores.get("保障全面", 0)
    best_coverage = best.dimension_scores.get("保障全面", 0)
    if cur_coverage > best_coverage + 3:
        parts.append("保障责任更全面")
    elif cur_coverage < best_coverage - 3:
        parts.append("保障责任相对精简")

    # 3. 续保/稳定性对比
    cur_stability = current.dimension_scores.get("续保稳定", 0)
    best_stability = best.dimension_scores.get("续保稳定", 0)
    if cur_stability > best_stability + 3:
        parts.append("续保条件更优")
    elif cur_stability < best_stability - 3:
        parts.append("续保条件相对弱")

    # 4. 公司差异
    cur_company = current.product.company or ""
    best_company = best.product.company or ""
    if cur_company and best_company and cur_company != best_company:
        parts.append(f"来自{cur_company}")

    if not parts:
        # 至少说明一个差异点
        if cur_company != best_company:
            parts.append(f"来自{cur_company}")
        else:
            parts.append("保障侧重略有不同")

    return "与首选相比：" + "，".join(parts)

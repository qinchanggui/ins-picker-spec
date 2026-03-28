"""产品匹配服务 — 个性化评分与精选推荐"""

import json
import re
from dataclasses import dataclass, field

from app.models.product import InsuranceProduct


# ── 个性化评分维度 ──────────────────────────────────────────────

@dataclass
class ScoringContext:
    """评分上下文：用户画像 + 预算信息"""
    age: int
    gender: str
    annual_income_wan: float
    budget_amount_wan: float = 0.0
    insurance_type: str = ""
    family_role: str = "single"
    health_status: str = "good"
    has_social_insurance: bool = True
    occupation_class: int = 1


@dataclass
class ScoredProduct:
    """带评分的产品"""
    product: InsuranceProduct
    total_score: float = 0.0
    dimension_scores: dict[str, float] = field(default_factory=dict)
    reasons: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    tag: str = ""
    rank: int = 0


def score_product(
    product: InsuranceProduct,
    ctx: ScoringContext,
) -> ScoredProduct:
    """
    对单个产品进行多维度评分（满分 100）。

    评分维度：
    - 预算适配度 (25分)：保费是否在用户预算范围内
    - 保障全面性 (20分)：保障责任覆盖是否全面
    - 产品灵活性 (15分)：缴费期、保障期选择是否灵活
    - 续保稳定性 (15分)：长期保障、保证续保加分
    - 投保便利性 (10分)：可独立投保、等待期短加分
    - 产品丰富度 (10分)：有费率数据、有亮点加分
    - 人群匹配度 (5分)：适合人群标签匹配加分
    """
    scores: dict[str, float] = {}
    reasons: list[str] = []
    warnings: list[str] = []

    # ── 1. 预算适配度 (25分) ──
    budget_score = _score_budget_fit(product, ctx)
    scores["预算适配"] = budget_score

    # ── 2. 保障全面性 (20分) ──
    coverage_score = _score_coverage_comprehensiveness(product, ctx)
    scores["保障全面"] = coverage_score

    # ── 3. 产品灵活性 (15分) ──
    flexibility_score = _score_flexibility(product)
    scores["灵活性"] = flexibility_score

    # ── 4. 续保稳定性 (15分) ──
    stability_score = _score_renewal_stability(product, ctx)
    scores["续保稳定"] = stability_score

    # ── 5. 投保便利性 (10分) ──
    convenience_score = _score_convenience(product, ctx)
    scores["投保便利"] = convenience_score

    # ── 6. 产品丰富度 (10分) ──
    richness_score = _score_richness(product)
    scores["产品丰富"] = richness_score

    # ── 7. 人群匹配度 (5分) ──
    match_score = _score_audience_match(product, ctx)
    scores["人群匹配"] = match_score

    total = sum(scores.values())
    return ScoredProduct(
        product=product,
        total_score=round(total, 2),
        dimension_scores=scores,
        reasons=reasons,
        warnings=warnings,
    )


def select_top_products(
    products: list[InsuranceProduct],
    ctx: ScoringContext,
    top_n: int = 3,
) -> list[ScoredProduct]:
    """
    从候选产品中精选 top_n 个，确保多公司覆盖。

    策略：
    1. 对所有产品评分
    2. 按公司分组，每组取最高分
    3. 按总分排序，取 top_n
    4. 标注优先级标签
    """
    # 性别过滤
    gender_exclude = {
        "male": ["乳腺", "母婴", "宫颈", "卵巢", "子宫", "孕妇", "产后", "妊娠"],
        "female": ["前列腺", "包皮", "睾丸"],
    }
    exclude_kws = gender_exclude.get(ctx.gender, [])
    products = [p for p in products if not any(kw in p.name for kw in exclude_kws)]

    # 排除特定疾病产品（除非没有其他选择）
    specific_kws = ["恶性肿瘤", "癌症", "乳腺", "前列腺", "甲状腺", "淋巴瘤",
                    "肺部恶性肿瘤", "血液肿瘤", "特定疾病", "特定场景", "特定治疗"]
    general_products = [p for p in products if not any(kw in p.name for kw in specific_kws)]
    if general_products:
        products = general_products

    # 评分
    scored = [score_product(p, ctx) for p in products]
    scored.sort(key=lambda s: s.total_score, reverse=True)

    # 按公司分组，每组取最高分
    by_company: dict[str, list[ScoredProduct]] = {}
    for s in scored:
        company = s.product.company or "unknown"
        by_company.setdefault(company, []).append(s)

    result: list[ScoredProduct] = []
    # 每家公司取第 1 个
    for company_products in by_company.values():
        if len(result) < top_n * 2:  # 先多取一些候选
            result.append(company_products[0])

    # 按总分排序取 top_n
    result.sort(key=lambda s: s.total_score, reverse=True)
    result = result[:top_n]

    # 标注优先级
    tag_map = {0: "首选", 1: "备选", 2: "经济款"}
    for i, s in enumerate(result):
        s.rank = i + 1
        s.tag = tag_map.get(i, "可选")
        # 预算相关的 warning
        if ctx.budget_amount_wan > 0:
            est = _estimate_product_premium(s.product, ctx)
            if est > 0:
                budget_yuan = ctx.budget_amount_wan * 10000
                if est > budget_yuan * 1.5:
                    s.warnings.append(f"预估保费({est:.0f}元/年)超出预算范围，可作为升级方案")
                elif est > budget_yuan:
                    s.warnings.append(f"预估保费({est:.0f}元/年)接近预算上限")

    return result


def generate_personalized_reason(
    sp: ScoredProduct,
    ctx: ScoringContext,
) -> str:
    """生成个性化推荐理由，基于评分维度突出关键优势"""
    p = sp.product
    parts = []

    # 核心匹配原因
    match_reasons = []
    match_reasons.append(f"适合{ctx.age}岁{('男性' if ctx.gender == 'male' else '女性')}投保（{p.target_age_min}-{p.target_age_max}岁）")

    # 根据险种突出不同卖点
    ins_type = ctx.insurance_type
    if ins_type == "medical":
        if p.deductible and "0元" in p.deductible:
            match_reasons.append("0免赔额，理赔门槛低")
        elif p.deductible:
            match_reasons.append(f"免赔额{p.deductible}")
        highlights = _parse_json_list(p.highlights)
        if "保证续保" in str(highlights):
            match_reasons.append("保证续保，长期医疗保障稳定")
        coverage_items = _parse_json_list(p.coverage_items)
        if len(coverage_items) >= 4:
            match_reasons.append(f"保障责任覆盖{len(coverage_items)}项")

    elif ins_type == "critical_illness":
        coverage_items = _parse_json_list(p.coverage_items)
        item_count = len(coverage_items)
        if item_count > 0:
            match_reasons.append(f"覆盖{item_count}项保障责任")
        if "终身" in p.coverage_period:
            match_reasons.append("终身保障，长期安心")

    elif ins_type == "accident":
        if "身故" in str(p.coverage_items) and "伤残" in str(p.coverage_items):
            match_reasons.append("意外身故+伤残双保障")
        if "医疗" in p.name or "医疗" in str(p.coverage_items):
            match_reasons.append("含意外医疗保障")

    elif ins_type == "life":
        if "定期" in p.name:
            match_reasons.append("定期寿险，低保费高保额")
        elif "终身" in p.name or "终身" in p.coverage_period:
            match_reasons.append("终身保障，储蓄+保障兼顾")

    elif ins_type == "annuity":
        if "分红" in p.name or "分红" in str(p.highlights):
            match_reasons.append("分红型，可分享经营成果")
        highlights = _parse_json_list(p.highlights)
        if "官网在售产品" in highlights:
            match_reasons.append("官网在售，投保便捷")

    parts.append("；".join(match_reasons))

    # 关键数据
    data_parts = []
    if p.coverage_period:
        data_parts.append(f"保障期{p.coverage_period}")
    if p.waiting_period and p.waiting_period > 0:
        data_parts.append(f"等待期{p.waiting_period}天")
    if p.payment_period:
        data_parts.append(f"缴费期{p.payment_period}")
    if data_parts:
        parts.append("关键数据：" + "、".join(data_parts))

    # 个性化建议
    est = _estimate_product_premium(p, ctx)
    if est > 0:
        parts.append(f"预估年保费约{est:.0f}元")

    return "；".join(parts)


def generate_personalized_pros(
    sp: ScoredProduct,
    ctx: ScoringContext,
) -> list[str]:
    """基于评分生成个性化优点"""
    p = sp.product
    pros = []

    highlights = _parse_json_list(p.highlights)
    for h in highlights[:3]:
        if h not in ("官网在售产品", "附加险"):
            pros.append(h)

    # 根据高分维度生成优点
    dims = sp.dimension_scores
    if dims.get("续保稳定", 0) >= 12:
        if "保证续保" in str(p.highlights):
            pros.append("保证续保，保障不中断")
        elif "终身" in p.coverage_period:
            pros.append("长期/终身保障")

    if dims.get("投保便利", 0) >= 8:
        if "附加" not in p.name:
            pros.append("可独立投保，无需搭配主险")
        if p.waiting_period and p.waiting_period <= 30:
            pros.append(f"等待期仅{p.waiting_period}天，保障生效快")

    if dims.get("预算适配", 0) >= 20:
        est = _estimate_product_premium(p, ctx)
        if est > 0:
            budget_yuan = ctx.budget_amount_wan * 10000
            if budget_yuan > 0 and est <= budget_yuan:
                pros.append(f"保费在预算范围内（预估{est:.0f}元/年）")

    # 适合人群
    suitable = _parse_json_list(p.suitable_for)
    if suitable:
        filtered = [s for s in suitable if "附加险" not in s][:2]
        if filtered:
            pros.append("适合：" + "、".join(filtered))

    return pros[:6]


def generate_personalized_cons(
    sp: ScoredProduct,
    ctx: ScoringContext,
) -> list[str]:
    """基于评分生成个性化注意事项"""
    p = sp.product
    cons = []

    if "附加" in p.name:
        cons.append("附加险，需搭配主险购买")

    if p.waiting_period and p.waiting_period > 90:
        cons.append(f"等待期较长（{p.waiting_period}天）")

    if p.coverage_period and "1年" in p.coverage_period:
        cons.append("1年期产品，需关注续保条件")

    # 预算预警
    est = _estimate_product_premium(p, ctx)
    if est > 0 and ctx.budget_amount_wan > 0:
        budget_yuan = ctx.budget_amount_wan * 10000
        if est > budget_yuan * 1.5:
            cons.append(f"预估保费({est:.0f}元/年)超出预算，建议根据实际需求权衡")

    # 保障缺口提示
    if ctx.insurance_type == "medical":
        deductible = p.deductible.strip() if p.deductible else ""
        if deductible and deductible not in ("0元", "0", ""):
            cons.append(f"有{deductible}免赔额，小额医疗需自付")

    return cons[:4]


# ── 内部评分函数 ──────────────────────────────────────────────

def _score_budget_fit(product: InsuranceProduct, ctx: ScoringContext) -> float:
    """预算适配度 (0-25分)"""
    if ctx.budget_amount_wan <= 0 or ctx.annual_income_wan <= 0:
        return 15.0  # 无预算信息，给中等分

    est = _estimate_product_premium(product, ctx)
    if est <= 0:
        return 12.0  # 无法估算

    budget_yuan = ctx.budget_amount_wan * 10000
    ratio = est / budget_yuan

    if ratio <= 0.6:
        return 25.0   # 保费远低于预算，性价比高
    elif ratio <= 0.9:
        return 22.0   # 在预算范围内
    elif ratio <= 1.1:
        return 18.0   # 略超预算
    elif ratio <= 1.5:
        return 12.0   # 超预算较多
    else:
        return 6.0    # 严重超预算


def _score_coverage_comprehensiveness(product: InsuranceProduct, ctx: ScoringContext) -> float:
    """保障全面性 (0-20分)"""
    score = 0.0
    coverage_items = _parse_json_list(product.coverage_items)
    item_count = len(coverage_items)

    # 基础分：有保障责任
    if item_count > 0:
        score += min(item_count * 1.5, 10.0)
    else:
        score += 3.0

    # 加分项
    ins_type = ctx.insurance_type
    highlights_str = str(product.highlights) + str(product.coverage_items)

    if ins_type == "medical":
        # 百万医疗关键保障
        critical_items = ["住院", "门诊", "手术"]
        matched = sum(1 for item in critical_items if any(item in ci for ci in coverage_items))
        score += matched * 2.5
        # 质子重离子加分
        if "质子" in highlights_str or "重离子" in highlights_str:
            score += 3.0
    elif ins_type == "critical_illness":
        # 重疾险：覆盖病种越多越好
        if item_count >= 5:
            score += 5.0
        elif item_count >= 3:
            score += 3.0
        # 终身保障加分
        if "终身" in product.coverage_period:
            score += 3.0
    elif ins_type == "accident":
        # 意外险关键保障
        critical_items = ["身故", "伤残", "医疗"]
        matched = sum(1 for item in critical_items if item in highlights_str)
        score += matched * 2.0
    elif ins_type == "life":
        if "身故" in highlights_str and "全残" in highlights_str:
            score += 5.0
        elif "身故" in highlights_str:
            score += 3.0

    return min(score, 20.0)


def _score_flexibility(product: InsuranceProduct) -> float:
    """产品灵活性 (0-15分)"""
    score = 0.0

    # 缴费期选择
    payment = product.payment_period or ""
    if "趸交" in payment and ("20年" in payment or "30年" in payment):
        score += 5.0  # 既有趸交又有长期缴费
    elif "20年" in payment or "30年" in payment:
        score += 4.0
    elif "10年" in payment or "15年" in payment:
        score += 3.0
    elif payment:
        score += 2.0

    # 保障期选择
    coverage = product.coverage_period or ""
    if "、" in coverage or "或" in coverage:
        score += 4.0  # 多种保障期可选
    elif "终身" in coverage:
        score += 3.0
    elif coverage:
        score += 2.0

    # 多计划可选
    rate_data = _parse_rate_data(product.rate_data)
    if rate_data:
        for age_range, data in rate_data.items():
            if isinstance(data, dict) and "plans" in data:
                plan_count = len(data["plans"])
                if plan_count >= 3:
                    score += 4.0
                elif plan_count >= 2:
                    score += 3.0
                else:
                    score += 1.0
                break  # 只看第一个年龄段

    return min(score, 15.0)


def _score_renewal_stability(product: InsuranceProduct, ctx: ScoringContext) -> float:
    """续保稳定性 (0-15分)"""
    score = 0.0

    coverage = product.coverage_period or ""

    # 长期保障产品（寿险、终身重疾）天然稳定
    if "终身" in coverage:
        score += 15.0
        return score

    if ctx.insurance_type in ("life", "critical_illness"):
        # 非1年期的长期产品
        if any(y in coverage for y in ["20年", "30年", "70岁", "80岁"]):
            score += 12.0
        return min(score, 15.0)

    # 1年期产品看续保条件
    highlights = _parse_json_list(product.highlights)
    suitable = _parse_json_list(product.suitable_for)
    key_features = _parse_json_dict(product.key_features)

    if "保证续保" in str(highlights) or "保证续保" in str(suitable):
        score += 10.0
    else:
        score += 3.0  # 普通续保

    renewal_info = key_features.get("renewal", "")
    if renewal_info:
        if "最高续保" in renewal_info:
            # 提取续保年龄
            match = re.search(r'(\d+)', renewal_info)
            if match:
                max_age = int(match.group(1))
                if max_age >= 80:
                    score += 5.0
                elif max_age >= 70:
                    score += 4.0
                elif max_age >= 60:
                    score += 3.0
                else:
                    score += 2.0

    return min(score, 15.0)


def _score_convenience(product: InsuranceProduct, ctx: ScoringContext) -> float:
    """投保便利性 (0-10分)"""
    score = 0.0

    # 可独立投保
    if "附加" not in product.name:
        score += 4.0

    # 等待期
    if product.waiting_period and product.waiting_period > 0:
        if product.waiting_period <= 30:
            score += 4.0
        elif product.waiting_period <= 90:
            score += 2.0
        else:
            score += 1.0

    # 互联网专属
    if "互联网" in product.name or "互联网" in str(product.highlights):
        score += 2.0

    # 有详情页
    if product.detail_url:
        score += 1.0

    return min(score, 10.0)


def _score_richness(product: InsuranceProduct) -> float:
    """产品丰富度 (0-10分)：有费率数据、有亮点、有适合人群"""
    score = 0.0

    # 费率数据（最有价值）
    if product.rate_data:
        score += 4.0

    # 有亮点
    highlights = _parse_json_list(product.highlights)
    real_highlights = [h for h in highlights if h not in ("官网在售产品", "附加险")]
    if len(real_highlights) >= 2:
        score += 2.0
    elif len(real_highlights) >= 1:
        score += 1.0

    # 有适合人群
    suitable = _parse_json_list(product.suitable_for)
    if len(suitable) >= 2:
        score += 2.0
    elif len(suitable) >= 1:
        score += 1.0

    # 有保障责任明细
    coverage_items = _parse_json_list(product.coverage_items)
    if len(coverage_items) >= 3:
        score += 2.0
    elif len(coverage_items) >= 1:
        score += 1.0

    return min(score, 10.0)


def _score_audience_match(product: InsuranceProduct, ctx: ScoringContext) -> float:
    """人群匹配度 (0-5分)"""
    score = 0.0

    suitable = _parse_json_list(product.suitable_for)
    suitable_str = " ".join(suitable)

    # 年龄段匹配
    if "全年龄" in suitable_str:
        score += 2.0
    elif ctx.age <= 30 and ("青年" in suitable_str or "年轻" in suitable_str):
        score += 2.0
    elif ctx.age > 50 and ("中老年" in suitable_str or "老年" in suitable_str):
        score += 2.0

    # 职业匹配
    if "互联网" in product.name and ctx.occupation_class == 1:
        score += 1.5  # 互联网专属 + 职业类别1

    # 基础匹配
    if suitable:
        score += 1.5

    return min(score, 5.0)


def _estimate_product_premium(
    product: InsuranceProduct,
    ctx: ScoringContext,
) -> float:
    """
    尝试从 rate_data 精确估算保费，回退到 premium_range 区间估算，最后兜底通用估算。
    返回年保费（元），-1 表示无法估算。
    """
    from app.services.premium import estimate_premium
    return estimate_premium(
        ctx.insurance_type,
        ctx.age,
        ctx.annual_income_wan,
        ctx.budget_amount_wan,
        product,
    )


# ── 辅助函数 ──────────────────────────────────────────────

def _parse_json_list(s: str) -> list[str]:
    """安全解析 JSON 列表"""
    if not s or s in ("[]", '""', ""):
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


def _parse_json_dict(s: str) -> dict:
    """安全解析 JSON 字典"""
    if not s or s in ("{}", '""', ""):
        return {}
    try:
        result = json.loads(s)
        if isinstance(result, dict):
            return result
    except (json.JSONDecodeError, TypeError):
        pass
    return {}


def _parse_rate_data(s: str | None) -> dict:
    """安全解析费率数据"""
    if not s:
        return {}
    try:
        result = json.loads(s)
        if isinstance(result, dict):
            return result
    except (json.JSONDecodeError, TypeError):
        pass
    return {}


# ── 兼容旧接口 ──────────────────────────────────────────────

def match_products_for_type(
    products: list[InsuranceProduct],
    insurance_type: str,
    top_n: int = 3,
) -> list[InsuranceProduct]:
    """兼容旧接口（无个性化评分）"""
    from app.models.enums import get_age_group

    # 先按险种过滤
    typed = [p for p in products if p.insurance_type == insurance_type]
    if not typed:
        return []

    ctx = ScoringContext(
        age=25,
        gender="male",
        annual_income_wan=20,
        insurance_type=insurance_type,
    )
    scored = select_top_products(typed, ctx, top_n)
    return [s.product for s in scored]


def generate_reason(
    product: InsuranceProduct,
    age: int,
    annual_income: float,
) -> str:
    """兼容旧接口"""
    ctx = ScoringContext(
        age=age,
        gender="male",
        annual_income_wan=annual_income,
        insurance_type=product.insurance_type,
    )
    sp = score_product(product, ctx)
    return generate_personalized_reason(sp, ctx)


def generate_pros(product: InsuranceProduct) -> list[str]:
    """兼容旧接口"""
    ctx = ScoringContext(age=25, gender="male", annual_income_wan=20, insurance_type=product.insurance_type)
    sp = score_product(product, ctx)
    return generate_personalized_pros(sp, ctx)


def generate_cons(product: InsuranceProduct) -> list[str]:
    """兼容旧接口"""
    ctx = ScoringContext(age=25, gender="male", annual_income_wan=20, insurance_type=product.insurance_type)
    sp = score_product(product, ctx)
    return generate_personalized_cons(sp, ctx)


def determine_tag(index: int, total: int) -> str:
    """兼容旧接口"""
    if total <= 1:
        return "首选"
    tag_map = {0: "首选", 1: "备选", 2: "经济款"}
    return tag_map.get(index, "可选")


def check_is_standalone(product_name: str) -> bool:
    """兼容旧接口"""
    return "附加" not in product_name

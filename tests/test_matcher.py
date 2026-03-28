"""产品匹配测试 — T013"""

import pytest
from app.services.filter import filter_products, filter_by_occupation_rules
from app.services.matcher import match_products_for_type, generate_reason
from app.models.product import InsuranceProduct


class TestFilterProducts:
    """产品过滤测试"""

    def test_filter_by_age_30(self):
        """30岁可投的产品"""
        products = filter_products(age=30)
        assert len(products) > 0
        for p in products:
            assert p.target_age_min <= 30 <= p.target_age_max

    def test_filter_by_age_0(self):
        """0岁应能找到产品"""
        products = filter_products(age=0)
        assert len(products) > 0

    def test_filter_by_age_80(self):
        """80岁可能匹配少"""
        products = filter_products(age=80)
        # 80岁可能只有少数产品
        assert isinstance(products, list)

    def test_filter_by_occupation_class_6(self):
        """6类职业只能投不限职业的产品"""
        products = filter_products(occupation_class=6)
        assert len(products) > 0
        for p in products:
            assert p.occupation_limit >= 6

    def test_filter_by_occupation_class_1(self):
        """1类职业应能投大部分产品"""
        p1 = filter_products(occupation_class=1)
        p6 = filter_products(occupation_class=6)
        assert len(p1) >= len(p6)

    def test_filter_by_insurance_type_medical(self):
        """筛选医疗险"""
        products = filter_products(insurance_type="medical")
        assert len(products) > 0
        for p in products:
            assert p.insurance_type == "medical"

    def test_filter_combined_age_and_occupation(self):
        """组合过滤：年龄+职业"""
        products = filter_products(age=30, occupation_class=3)
        assert len(products) > 0
        for p in products:
            assert p.target_age_min <= 30 <= p.target_age_max
            assert p.occupation_limit >= 3

    def test_filter_all_products(self):
        """无过滤条件返回所有产品（当前122个）"""
        products = filter_products()
        assert len(products) == 122


class TestOccupationRules:
    """职业规则过滤测试"""

    def test_class_6_only_accident(self):
        """6类职业只能买意外险"""
        products = filter_products(age=30)
        filtered = filter_by_occupation_rules(products, 6)
        for p in filtered:
            assert p.insurance_type == "accident"

    def test_class_1_all_types(self):
        """1类职业可买所有险种"""
        products = filter_products(age=30)
        filtered = filter_by_occupation_rules(products, 1)
        types = {p.insurance_type for p in filtered}
        assert len(types) >= 4  # 至少覆盖4种险种


class TestMatchProducts:
    """产品匹配排序测试"""

    def test_match_medical(self):
        """匹配医疗险"""
        products = filter_products(age=30, occupation_class=1)
        matched = match_products_for_type(products, "medical")
        assert len(matched) <= 3
        for p in matched:
            assert p.insurance_type == "medical"

    def test_match_returns_empty_for_unknown_type(self):
        """未知险种返回空（无匹配产品）"""
        products = filter_products(age=30)
        matched = match_products_for_type(products, "unknown_type")
        # 新版评分会先按险种过滤，未知类型无匹配，返回空
        assert len(matched) == 0

    def test_match_top_n(self):
        """返回不超过 top_n 个"""
        products = filter_products(age=30, occupation_class=1)
        matched = match_products_for_type(products, "medical", top_n=1)
        assert len(matched) <= 1


class TestGenerateReason:
    """推荐理由生成测试"""

    def test_reason_contains_required_parts(self):
        """理由包含年龄匹配信息"""
        products = filter_products(age=30, occupation_class=1)
        if products:
            reason = generate_reason(products[0], 30, 20)
            assert "30岁" in reason

    def test_reason_for_product_with_highlights(self):
        """有亮点的产品理由更丰富"""
        p = InsuranceProduct(
            id=1, name="测试产品", insurance_type="medical",
            target_age_min=0, target_age_max=65,
            highlights='["亮点1", "亮点2"]',
            coverage_period="1年", waiting_period=30,
        )
        reason = generate_reason(p, 30, 20)
        assert "30岁" in reason

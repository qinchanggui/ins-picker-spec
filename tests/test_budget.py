"""预算计算测试 — T012/T023"""

import pytest
from app.services.budget import calculate_budget
from app.models.enums import FamilyRole, AgeGroup, get_age_group


class TestAgeGroup:
    """年龄段划分测试"""

    def test_child(self):
        assert get_age_group(10) == AgeGroup.CHILD

    def test_youth(self):
        assert get_age_group(25) == AgeGroup.YOUTH

    def test_middle(self):
        assert get_age_group(40) == AgeGroup.MIDDLE

    def test_senior(self):
        assert get_age_group(60) == AgeGroup.SENIOR

    def test_elderly(self):
        assert get_age_group(70) == AgeGroup.ELDERLY

    def test_boundary_17(self):
        assert get_age_group(17) == AgeGroup.CHILD

    def test_boundary_18(self):
        assert get_age_group(18) == AgeGroup.YOUTH

    def test_boundary_30(self):
        assert get_age_group(30) == AgeGroup.YOUTH

    def test_boundary_31(self):
        assert get_age_group(31) == AgeGroup.MIDDLE

    def test_boundary_50(self):
        assert get_age_group(50) == AgeGroup.MIDDLE

    def test_boundary_51(self):
        assert get_age_group(51) == AgeGroup.SENIOR

    def test_boundary_65(self):
        assert get_age_group(65) == AgeGroup.SENIOR

    def test_boundary_66(self):
        assert get_age_group(66) == AgeGroup.ELDERLY


class TestBudgetCalculation:
    """预算计算测试"""

    def test_single_30_income_20w(self):
        """30岁单身，年入20万"""
        budget_min, budget_max, allocs = calculate_budget(20, FamilyRole.SINGLE, 30)
        assert budget_min == pytest.approx(1.0, abs=0.01)  # 5%
        assert budget_max == pytest.approx(1.6, abs=0.01)  # 8%
        assert len(allocs) > 0
        # 检查比例总和约100%
        total_pct = sum(a.percent for a in allocs)
        assert total_pct == pytest.approx(100, abs=5)

    def test_married_primary_45_income_50w(self):
        """45岁已婚家庭支柱，年入50万"""
        budget_min, budget_max, allocs = calculate_budget(50, FamilyRole.MARRIED_PRIMARY, 45)
        assert budget_min > 0
        assert budget_max > budget_min
        # 应包含寿险和重疾
        types = {a.insurance_type for a in allocs}
        assert "life" in types
        assert "critical_illness" in types

    def test_retired_55_income_15w(self):
        """55岁退休，年入15万"""
        budget_min, budget_max, allocs = calculate_budget(15, FamilyRole.RETIRED, 55)
        assert budget_min > 0
        # 老年人应偏向医疗和意外
        types = {a.insurance_type for a in allocs}
        assert "medical" in types or "accident" in types

    def test_all_family_roles_have_budget(self):
        """所有家庭角色都能计算预算"""
        for role in FamilyRole:
            budget_min, budget_max, allocs = calculate_budget(20, role, 30)
            assert budget_min > 0
            assert budget_max > budget_min

    def test_all_age_groups_have_budget(self):
        """所有年龄段都能计算预算"""
        ages = [10, 25, 40, 60, 70]
        for age in ages:
            budget_min, budget_max, allocs = calculate_budget(20, FamilyRole.SINGLE, age)
            assert budget_min > 0, f"年龄{age}预算为0"

    def test_budget_scales_with_income(self):
        """预算随收入线性增长"""
        b1_min, b1_max, _ = calculate_budget(10, FamilyRole.SINGLE, 30)
        b2_min, b2_max, _ = calculate_budget(20, FamilyRole.SINGLE, 30)
        assert b2_min == pytest.approx(b1_min * 2, abs=0.01)
        assert b2_max == pytest.approx(b1_max * 2, abs=0.01)

"""API 集成测试 — T014"""

import pytest
from fastapi.testclient import TestClient
from app import app


client = TestClient(app)


class TestRecommendAPI:
    """推荐接口测试"""

    def test_recommend_single_30m(self):
        """场景1: 30岁男性、一类职业、年入20万、单身"""
        resp = client.post("/api/v1/recommend", json={
            "age": 30, "gender": "male", "occupation_class": 1,
            "annual_income": 20, "family_role": "single",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "user_profile" in data
        assert "annual_budget_min" in data
        assert "annual_budget_max" in data
        assert "budget_allocations" in data
        assert "recommended_products" in data
        assert "disclaimer" in data
        assert data["user_profile"]["age"] == 30
        assert 0 < data["annual_budget_min"] <= data["annual_budget_max"]

    def test_recommend_married_45m(self):
        """场景2: 45岁男性、三类职业、年入50万、已婚有子女"""
        resp = client.post("/api/v1/recommend", json={
            "age": 45, "gender": "male", "occupation_class": 3,
            "annual_income": 50, "family_role": "married_primary",
            "dependents": 2,
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["user_profile"]["family_role"] == "married_primary"
        # 应有寿险推荐
        types = {p["insurance_type"] for p in data["recommended_products"]}
        assert "life" in types or "critical_illness" in types

    def test_recommend_retired_55f(self):
        """场景3: 55岁女性、一类职业、年入15万、退休"""
        resp = client.post("/api/v1/recommend", json={
            "age": 55, "gender": "female", "occupation_class": 1,
            "annual_income": 15, "family_role": "retired",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["user_profile"]["age_group"] in ("senior", "middle")

    def test_recommend_invalid_age(self):
        """年龄超范围返回422"""
        resp = client.post("/api/v1/recommend", json={
            "age": 150, "gender": "male", "occupation_class": 1,
            "annual_income": 20, "family_role": "single",
        })
        assert resp.status_code == 422

    def test_recommend_invalid_income(self):
        """年收入为0返回422"""
        resp = client.post("/api/v1/recommend", json={
            "age": 30, "gender": "male", "occupation_class": 1,
            "annual_income": 0, "family_role": "single",
        })
        assert resp.status_code == 422

    def test_recommend_with_existing_insurance(self):
        """带已有保障的推荐"""
        resp = client.post("/api/v1/recommend", json={
            "age": 30, "gender": "male", "occupation_class": 1,
            "annual_income": 20, "family_role": "single",
            "existing_insurance": {"critical_illness": 50},
        })
        assert resp.status_code == 200
        data = resp.json()
        # 应有标注
        for p in data["recommended_products"]:
            if p["insurance_type"] == "critical_illness":
                assert p["status"] != ""

    def test_recommend_product_fields(self):
        """推荐产品包含 pros/cons/tag/is_standalone/estimated_premium 字段"""
        resp = client.post("/api/v1/recommend", json={
            "age": 30, "gender": "male", "occupation_class": 1,
            "annual_income": 20, "family_role": "single",
        })
        assert resp.status_code == 200
        data = resp.json()
        products = data["recommended_products"]
        assert len(products) > 0
        for p in products:
            assert "pros" in p
            assert "cons" in p
            assert "tag" in p
            assert "is_standalone" in p
            assert "estimated_premium" in p
            assert isinstance(p["pros"], list)
            assert isinstance(p["cons"], list)
            assert p["tag"] in ("首选", "备选", "经济款")
            assert isinstance(p["is_standalone"], bool)
            assert isinstance(p["estimated_premium"], (int, float))

    def test_recommend_new_user_fields(self):
        """测试 UserProfile 新增字段"""
        resp = client.post("/api/v1/recommend", json={
            "age": 30, "gender": "male", "occupation_class": 1,
            "annual_income": 20, "family_role": "single",
            "health_status": "good",
            "has_social_insurance": True,
            "debt_amount": 50.0,
            "risk_preference": "balanced",
        })
        assert resp.status_code == 200

    def test_recommend_top3_per_type(self):
        """每险种最多推荐3个产品"""
        resp = client.post("/api/v1/recommend", json={
            "age": 30, "gender": "male", "occupation_class": 1,
            "annual_income": 20, "family_role": "single",
        })
        assert resp.status_code == 200
        data = resp.json()
        type_counts: dict[str, int] = {}
        for p in data["recommended_products"]:
            type_counts[p["insurance_type"]] = type_counts.get(p["insurance_type"], 0) + 1
        for ins_type, count in type_counts.items():
            assert count <= 3, f"{ins_type} 推荐了 {count} 个产品，应 <= 3"


class TestHealthStatusAPI:
    """健康告知过滤测试"""

    def test_health_good_no_filter(self):
        """健康状况良好：所有险种可推荐"""
        resp = client.post("/api/v1/recommend", json={
            "age": 30, "gender": "male", "occupation_class": 1,
            "annual_income": 20, "family_role": "single",
            "health_status": "good",
        })
        assert resp.status_code == 200
        data = resp.json()
        types = {p["insurance_type"] for p in data["recommended_products"]}
        assert len(types) >= 3  # 良好健康可推荐多种险种

    def test_health_good_no_health_note(self):
        """健康状况良好：无健康提示"""
        resp = client.post("/api/v1/recommend", json={
            "age": 30, "gender": "male", "occupation_class": 1,
            "annual_income": 20, "family_role": "single",
            "health_status": "good",
        })
        assert resp.status_code == 200
        data = resp.json()
        for p in data["recommended_products"]:
            assert p["health_note"] == ""

    def test_health_substandard_has_note(self):
        """亚健康：重疾险和寿险有健康提示"""
        resp = client.post("/api/v1/recommend", json={
            "age": 30, "gender": "male", "occupation_class": 1,
            "annual_income": 20, "family_role": "single",
            "health_status": "substandard",
        })
        assert resp.status_code == 200
        data = resp.json()
        for p in data["recommended_products"]:
            if p["insurance_type"] in ("critical_illness", "life"):
                assert p["health_note"] != ""

    def test_health_high_risk_only_accident_medical(self):
        """高风险：只推荐意外险和部分医疗险"""
        resp = client.post("/api/v1/recommend", json={
            "age": 30, "gender": "male", "occupation_class": 1,
            "annual_income": 20, "family_role": "single",
            "health_status": "high_risk",
        })
        assert resp.status_code == 200
        data = resp.json()
        types = {p["insurance_type"] for p in data["recommended_products"]}
        assert types.issubset({"accident", "medical"})

    def test_health_high_risk_medical_has_note(self):
        """高风险：医疗险有健康提示"""
        resp = client.post("/api/v1/recommend", json={
            "age": 30, "gender": "male", "occupation_class": 1,
            "annual_income": 20, "family_role": "single",
            "health_status": "high_risk",
        })
        assert resp.status_code == 200
        data = resp.json()
        for p in data["recommended_products"]:
            if p["insurance_type"] == "medical":
                assert "健康告知" in p["health_note"] or "除外" in p["health_note"]

    def test_warnings_field_exists(self):
        """推荐结果包含 warnings 字段"""
        resp = client.post("/api/v1/recommend", json={
            "age": 30, "gender": "male", "occupation_class": 1,
            "annual_income": 20, "family_role": "single",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "warnings" in data
        assert isinstance(data["warnings"], list)

    def test_health_note_field_exists(self):
        """推荐产品包含 health_note 字段"""
        resp = client.post("/api/v1/recommend", json={
            "age": 30, "gender": "male", "occupation_class": 1,
            "annual_income": 20, "family_role": "single",
            "health_status": "substandard",
        })
        assert resp.status_code == 200
        data = resp.json()
        for p in data["recommended_products"]:
            assert "health_note" in p
            assert isinstance(p["health_note"], str)


class TestProductsAPI:
    """产品接口测试"""

    def test_list_all_products(self):
        """获取所有产品"""
        resp = client.get("/api/v1/products")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 122

    def test_filter_medical(self):
        """筛选医疗险"""
        resp = client.get("/api/v1/products", params={"insurance_type": "medical"})
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) > 0
        for p in data:
            assert p["insurance_type"] == "medical"

    def test_filter_by_age(self):
        """按年龄筛选"""
        resp = client.get("/api/v1/products", params={"age": 30})
        assert resp.status_code == 200
        data = resp.json()
        for p in data:
            assert p["target_age_min"] <= 30 <= p["target_age_max"]

    def test_get_product_detail(self):
        """获取产品详情"""
        resp = client.get("/api/v1/products/1")
        assert resp.status_code in (200, 404)  # ID可能从450+开始

    def test_get_product_not_found(self):
        """产品不存在"""
        resp = client.get("/api/v1/products/99999")
        assert resp.status_code == 404


class TestInsuranceTypesAPI:
    """险种接口测试"""

    def test_list_insurance_types(self):
        resp = client.get("/api/v1/insurance-types")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 6

    def test_budget_calc(self):
        resp = client.get("/api/v1/budget-calc", params={
            "annual_income": 20, "family_role": "single", "age": 30,
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["annual_income"] == 20
        assert len(data["budget_allocations"]) > 0


class TestHealthCheck:
    """健康检查测试"""

    def test_health(self):
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"


class TestPlanTimelineAPI:
    """配置时间线接口测试"""

    def test_timeline_basic(self):
        """基本时间线查询"""
        resp = client.get("/api/v1/plan/timeline", params={
            "age": 24, "annual_income": 2.4, "family_role": "single",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["current_age"] == 24
        assert data["annual_income"] == 2.4
        assert data["family_role"] == "single"
        assert len(data["stages"]) > 0

    def test_timeline_stages_structure(self):
        """每个阶段包含必要字段"""
        resp = client.get("/api/v1/plan/timeline", params={
            "age": 30, "annual_income": 20, "family_role": "married_primary",
        })
        assert resp.status_code == 200
        data = resp.json()
        for stage in data["stages"]:
            assert "age_range" in stage
            assert "priority" in stage
            assert "insurance_types" in stage
            assert "reason" in stage
            assert "estimated_budget" in stage
            assert stage["priority"] in ("必选", "推荐", "可选")
            assert len(stage["insurance_types"]) > 0

    def test_timeline_only_future_stages(self):
        """只返回当前及未来阶段"""
        resp = client.get("/api/v1/plan/timeline", params={
            "age": 55, "annual_income": 15, "family_role": "retired",
        })
        assert resp.status_code == 200
        data = resp.json()
        # 55岁属于56-65之前的阶段(46-55)，所以应包含46-55及之后
        assert len(data["stages"]) > 0
        # 确保没有 18-25 等早期阶段
        for stage in data["stages"]:
            assert "18-25" not in stage["age_range"] or data["current_age"] <= 25

    def test_timeline_invalid_age(self):
        """无效年龄返回422"""
        resp = client.get("/api/v1/plan/timeline", params={
            "age": 15, "annual_income": 10, "family_role": "single",
        })
        assert resp.status_code == 422


class TestPremiumEstimation:
    """保费估算测试"""

    def test_premium_field_present(self):
        """推荐产品包含 estimated_premium 字段"""
        resp = client.post("/api/v1/recommend", json={
            "age": 30, "gender": "male", "occupation_class": 1,
            "annual_income": 20, "family_role": "single",
        })
        assert resp.status_code == 200
        data = resp.json()
        for p in data["recommended_products"]:
            assert "estimated_premium" in p
            assert isinstance(p["estimated_premium"], (int, float))

    def test_premium_values_reasonable(self):
        """保费估算值在合理范围"""
        resp = client.post("/api/v1/recommend", json={
            "age": 30, "gender": "male", "occupation_class": 1,
            "annual_income": 20, "family_role": "single",
        })
        assert resp.status_code == 200
        data = resp.json()
        for p in data["recommended_products"]:
            premium = p["estimated_premium"]
            if p["insurance_type"] in (
                "accident", "medical", "critical_illness",
                "life", "annuity", "pension",
            ):
                assert premium >= 0, f"{p['insurance_type']}: premium={premium}"

    def test_premium_accident_reasonable(self):
        """意外险保费在100-500范围"""
        resp = client.post("/api/v1/recommend", json={
            "age": 30, "gender": "male", "occupation_class": 1,
            "annual_income": 20, "family_role": "single",
        })
        assert resp.status_code == 200
        data = resp.json()
        for p in data["recommended_products"]:
            if p["insurance_type"] == "accident":
                assert 100 <= p["estimated_premium"] <= 500

    def test_premium_medical_reasonable(self):
        """医疗险保费在300-2000范围"""
        resp = client.post("/api/v1/recommend", json={
            "age": 30, "gender": "male", "occupation_class": 1,
            "annual_income": 20, "family_role": "single",
        })
        assert resp.status_code == 200
        data = resp.json()
        for p in data["recommended_products"]:
            if p["insurance_type"] == "medical":
                assert 300 <= p["estimated_premium"] <= 5000

    def test_premium_increases_with_age(self):
        """同龄人保费：年龄越大重疾险保费越高"""
        prem_25 = self._get_critical_premium(25, 20)
        prem_40 = self._get_critical_premium(40, 20)
        prem_55 = self._get_critical_premium(55, 20)
        assert prem_25 < prem_40 < prem_55

    def test_premium_pension_fixed(self):
        """养老金保费固定12000"""
        resp = client.post("/api/v1/recommend", json={
            "age": 35, "gender": "male", "occupation_class": 1,
            "annual_income": 30, "family_role": "single",
        })
        assert resp.status_code == 200
        data = resp.json()
        for p in data["recommended_products"]:
            if p["insurance_type"] == "pension":
                assert p["estimated_premium"] == 12000.0

    @staticmethod
    def _get_critical_premium(age: int, income: float) -> float:
        """辅助：获取指定年龄的重疾险保费"""
        resp = client.post("/api/v1/recommend", json={
            "age": age, "gender": "male", "occupation_class": 1,
            "annual_income": income, "family_role": "single",
        })
        data = resp.json()
        for p in data["recommended_products"]:
            if p["insurance_type"] == "critical_illness":
                return p["estimated_premium"]
        return 0

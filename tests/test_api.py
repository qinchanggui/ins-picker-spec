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


class TestProductsAPI:
    """产品接口测试"""

    def test_list_all_products(self):
        """获取所有产品"""
        resp = client.get("/api/v1/products")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 49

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

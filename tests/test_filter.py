"""产品过滤测试 — T020 补充"""

import pytest
from fastapi.testclient import TestClient
from app import app

client = TestClient(app)


class TestProductFilterAPI:
    """产品筛选 API 测试"""

    def test_filter_by_insurance_type(self):
        """按险种过滤"""
        resp = client.get("/api/v1/products", params={"insurance_type": "critical_illness"})
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) > 0
        for p in data:
            assert p["insurance_type"] == "critical_illness"

    def test_filter_by_age_35_occupation_3(self):
        """组合过滤：35岁三类职业"""
        resp = client.get("/api/v1/products", params={"age": 35, "occupation_class": 3})
        assert resp.status_code == 200
        data = resp.json()
        for p in data:
            assert p["target_age_min"] <= 35 <= p["target_age_max"]
            assert p["occupation_limit"] >= 3

    def test_filter_no_results_for_extreme_age(self):
        """极端年龄可能无结果"""
        resp = client.get("/api/v1/products", params={"age": 100})
        assert resp.status_code == 200
        # 100岁可能没有可投产品

"""产品对比接口测试"""

import pytest
from fastapi.testclient import TestClient
from app import app
from app.data.database import execute_query

client = TestClient(app)


def _get_sample_ids() -> list[int]:
    """获取数据库中存在的3个产品ID"""
    rows = execute_query("SELECT id FROM insurance_products LIMIT 3")
    return [r["id"] for r in rows]


class TestCompareAPI:
    """产品对比接口测试"""

    def test_compare_two_products(self):
        """对比两个产品"""
        ids = _get_sample_ids()[:2]
        resp = client.post("/api/v1/compare", json={"product_ids": ids})
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["products"]) == 2
        assert len(data["dimensions"]) > 0
        assert isinstance(data["summary"], list)

    def test_compare_three_products(self):
        """对比三个产品"""
        ids = _get_sample_ids()[:3]
        resp = client.post("/api/v1/compare", json={"product_ids": ids})
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["products"]) == 3

    def test_compare_product_fields(self):
        """对比结果包含必要字段"""
        ids = _get_sample_ids()[:2]
        resp = client.post("/api/v1/compare", json={"product_ids": ids})
        assert resp.status_code == 200
        data = resp.json()
        for product in data["products"]:
            assert "product_id" in product
            assert "product_name" in product
            assert "insurance_type" in product
            assert "insurance_type_name" in product
            assert "target_age_range" in product
            assert "coverage_period" in product
            assert "waiting_period" in product
            assert "deductible" in product
            assert "is_standalone" in product
            assert "coverage_items" in product
            assert "suitable_for" in product
            assert "highlights" in product

    def test_compare_dimensions(self):
        """对比维度完整"""
        ids = _get_sample_ids()[:2]
        resp = client.post("/api/v1/compare", json={"product_ids": ids})
        assert resp.status_code == 200
        data = resp.json()
        expected_dims = {"产品名", "险种", "投保年龄", "保障期限", "等待期", "免赔额", "是否独立投保", "保障责任", "适合人群"}
        assert expected_dims == set(data["dimensions"])

    def test_compare_not_found(self):
        """对比不存在的产品返回404"""
        resp = client.post("/api/v1/compare", json={"product_ids": [99998, 99999]})
        assert resp.status_code == 404

    def test_compare_too_few_ids(self):
        """少于2个ID返回422"""
        resp = client.post("/api/v1/compare", json={"product_ids": [1]})
        assert resp.status_code == 422

    def test_compare_too_many_ids(self):
        """超过5个ID返回422"""
        resp = client.post("/api/v1/compare", json={"product_ids": [1, 2, 3, 4, 5, 6]})
        assert resp.status_code == 422

    def test_compare_preserves_order(self):
        """保持请求顺序"""
        ids = _get_sample_ids()[:3]
        # 逆序请求
        reversed_ids = list(reversed(ids))
        resp = client.post("/api/v1/compare", json={"product_ids": reversed_ids})
        assert resp.status_code == 200
        data = resp.json()
        returned_ids = [p["product_id"] for p in data["products"]]
        assert returned_ids == reversed_ids

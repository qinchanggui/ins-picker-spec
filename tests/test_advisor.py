"""智能问答引导测试"""

import pytest
from fastapi.testclient import TestClient
from app import app

client = TestClient(app)


class TestAdvisorChat:
    """智能问答引导接口测试"""

    def test_chat_first_message(self):
        """首次对话返回年龄问题"""
        resp = client.post("/api/v1/advisor/chat", json={
            "session_id": "test_first",
            "message": "你好",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "reply" in data
        assert "is_complete" in data
        assert data["is_complete"] is False
        # 应该问年龄
        assert "年龄" in data["reply"]

    def test_chat_full_flow(self):
        """完整对话流程"""
        sid = "test_full_flow"
        conversations = [
            ("24岁", False, "职业"),
            ("程序员", False, "收入"),
            ("2.4万", False, "家庭角色"),
            ("单身", False, "健康"),
            ("良好", False, "社保"),
            ("有", False, "负债"),
            ("0", False, "风险偏好"),
        ]

        for i, (msg, expected_complete, next_keyword) in enumerate(conversations):
            resp = client.post("/api/v1/advisor/chat", json={
                "session_id": sid,
                "message": msg,
            })
            assert resp.status_code == 200
            data = resp.json()
            assert data["is_complete"] == expected_complete, f"Step {i}: {msg}"
            if i < len(conversations) - 1:
                assert next_keyword in data["reply"], f"Step {i}: expected '{next_keyword}' in reply"

        # 最后一步收集完应自动推荐
        resp = client.post("/api/v1/advisor/chat", json={
            "session_id": sid,
            "message": "均衡",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_complete"] is True
        assert data["recommendation"] is not None
        assert "recommended_products" in data["recommendation"]

    def test_chat_trigger_early(self):
        """提前触发推荐（信息不足）"""
        resp = client.post("/api/v1/advisor/chat", json={
            "session_id": "test_early_trigger",
            "message": "推荐",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_complete"] is False
        assert "不够" in data["reply"] or "至少" in data["reply"]

    def test_chat_trigger_with_enough_info(self):
        """有足够信息时触发推荐"""
        sid = "test_trigger"
        # 先输入年龄和收入
        client.post("/api/v1/advisor/chat", json={
            "session_id": sid,
            "message": "30岁",
        })
        client.post("/api/v1/advisor/chat", json={
            "session_id": sid,
            "message": "教师",
        })
        client.post("/api/v1/advisor/chat", json={
            "session_id": sid,
            "message": "20万",
        })
        client.post("/api/v1/advisor/chat", json={
            "session_id": sid,
            "message": "已婚支柱",
        })
        # 现在触发推荐
        resp = client.post("/api/v1/advisor/chat", json={
            "session_id": sid,
            "message": "帮我选",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_complete"] is True
        assert data["recommendation"] is not None

    def test_chat_gender_detection(self):
        """性别自动识别"""
        sid = "test_gender"
        resp = client.post("/api/v1/advisor/chat", json={
            "session_id": sid,
            "message": "我是男生，24岁",
        })
        assert resp.status_code == 200
        # 继续输入完成流程
        client.post("/api/v1/advisor/chat", json={
            "session_id": sid, "message": "程序员",
        })
        client.post("/api/v1/advisor/chat", json={
            "session_id": sid, "message": "10万",
        })
        client.post("/api/v1/advisor/chat", json={
            "session_id": sid, "message": "单身",
        })
        client.post("/api/v1/advisor/chat", json={
            "session_id": sid, "message": "良好",
        })
        client.post("/api/v1/advisor/chat", json={
            "session_id": sid, "message": "有",
        })
        client.post("/api/v1/advisor/chat", json={
            "session_id": sid, "message": "0",
        })
        resp = client.post("/api/v1/advisor/chat", json={
            "session_id": sid, "message": "均衡",
        })
        data = resp.json()
        assert data["is_complete"] is True
        assert data["recommendation"]["user_profile"]["gender"] == "male"

    def test_chat_income_monthly(self):
        """月薪输入解析"""
        sid = "test_monthly"
        client.post("/api/v1/advisor/chat", json={
            "session_id": sid, "message": "28岁",
        })
        resp = client.post("/api/v1/advisor/chat", json={
            "session_id": sid, "message": "技术",
        })
        resp = client.post("/api/v1/advisor/chat", json={
            "session_id": sid, "message": "5000/月",
        })
        assert resp.status_code == 200
        # 5000/月 = 6万/年，应被解析
        # 继续完成
        client.post("/api/v1/advisor/chat", json={
            "session_id": sid, "message": "单身",
        })
        client.post("/api/v1/advisor/chat", json={
            "session_id": sid, "message": "良好",
        })
        client.post("/api/v1/advisor/chat", json={
            "session_id": sid, "message": "有",
        })
        client.post("/api/v1/advisor/chat", json={
            "session_id": sid, "message": "0",
        })
        resp = client.post("/api/v1/advisor/chat", json={
            "session_id": sid, "message": "均衡",
        })
        data = resp.json()
        assert data["is_complete"] is True

    def test_chat_unparseable_input(self):
        """无法解析的输入返回提示"""
        sid = "test_unparseable"
        client.post("/api/v1/advisor/chat", json={
            "session_id": sid, "message": "你好",
        })
        resp = client.post("/api/v1/advisor/chat", json={
            "session_id": sid, "message": "天气不错",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "没" in data["reply"] or "理解" in data["reply"]

    def test_chat_default_session(self):
        """默认 session_id"""
        resp = client.post("/api/v1/advisor/chat", json={
            "message": "你好",
        })
        assert resp.status_code == 200

    def test_chat_empty_message_rejected(self):
        """空消息被拒绝"""
        resp = client.post("/api/v1/advisor/chat", json={
            "session_id": "test_empty",
            "message": "",
        })
        assert resp.status_code == 422

    def test_chat_health_keywords(self):
        """健康状态关键词解析"""
        sid = "test_health_kw"
        client.post("/api/v1/advisor/chat", json={
            "session_id": sid, "message": "30岁",
        })
        client.post("/api/v1/advisor/chat", json={
            "session_id": sid, "message": "文员",
        })
        client.post("/api/v1/advisor/chat", json={
            "session_id": sid, "message": "15万",
        })
        client.post("/api/v1/advisor/chat", json={
            "session_id": sid, "message": "单身",
        })
        resp = client.post("/api/v1/advisor/chat", json={
            "session_id": sid, "message": "有既往症",
        })
        assert resp.status_code == 200
        # 应跳过健康状态问题，进入下一个
        assert "社保" in resp.json()["reply"] or "负债" in resp.json()["reply"]

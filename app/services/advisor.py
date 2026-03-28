"""智能问答引导服务"""

from __future__ import annotations

import re
import uuid
from typing import Any

from app.models.advisor import ChatRequest, ChatResponse
from app.models.enums import FamilyRole
from app.models.recommendation import RecommendationPlan
from app.models.user import UserProfile
from app.services.recommender import generate_recommendation


# ---------------------------------------------------------------------------
# 会话状态
# ---------------------------------------------------------------------------

class ConversationState:
    """单次会话状态"""

    FIELDS_ORDER = [
        ("age", "请问您的年龄是多少岁？"),
        ("occupation", "请问您的职业是什么？（如：程序员、教师、司机、公务员等）"),
        ("annual_income", "请问您的年收入大约是多少？（如：10万、2.4万等）"),
        ("family_role", "请问您的家庭角色是？（单身 / 已婚（经济支柱）/ 已婚（非支柱）/ 为子女投保 / 已退休）"),
        ("health_status", "请问您的健康状况如何？（良好 / 亚健康 / 有既往症）"),
        ("has_social_insurance", "请问您有社保吗？（有 / 没有）"),
        ("debt_amount", "请问您目前有多少负债？（如房贷、车贷等，没有可说0）"),
        ("risk_preference", "请问您的风险偏好是？（保守 / 均衡 / 激进）"),
    ]

    def __init__(self) -> None:
        self.collected: dict[str, Any] = {}
        self.current_field_idx: int = 0
        self.gender_detected: str = ""  # 从对话中推断性别

    @property
    def current_field(self) -> tuple[str, str] | None:
        if self.current_field_idx < len(self.FIELDS_ORDER):
            return self.FIELDS_ORDER[self.current_field_idx]
        return None

    @property
    def is_complete(self) -> bool:
        return self.current_field_idx >= len(self.FIELDS_ORDER)


# 内存会话存储
_conversations: dict[str, ConversationState] = {}


def _get_or_create_session(session_id: str) -> ConversationState:
    if session_id not in _conversations:
        _conversations[session_id] = ConversationState()
    return _conversations[session_id]


# ---------------------------------------------------------------------------
# 自然语言解析
# ---------------------------------------------------------------------------

_OCCUPATION_CLASS_MAP: dict[int, list[str]] = {
    1: ["公务员", "教师", "医生", "律师", "会计", "白领", "文员", "学生", "退休"],
    2: ["程序员", "工程师", "技术", "设计", "销售", "经理", "主管", "管理"],
    3: ["司机", "外卖", "快递", "装修", "建筑工人"],
    4: ["矿工", "消防", "警察", "高空"],
}

_FAMILY_ROLE_KEYWORDS: dict[str, str] = {
    "single": ["单身", "未婚", "一个人"],
    "married_primary": ["已婚支柱", "经济支柱", "主要收入", "家里顶梁柱", "已婚（经济支柱）"],
    "married_secondary": ["已婚非支柱", "非支柱", "已婚（非支柱）", "次要收入"],
    "parent": ["为子女", "给孩子", "子女投保", "父母"],
    "retired": ["退休", "已退休", "养老"],
}

_HEALTH_KEYWORDS: dict[str, str] = {
    "good": ["良好", "健康", "很好", "不错", "正常", "没问题", "没毛病"],
    "substandard": ["亚健康", "一般", "有点小毛病", "小问题", "三高", "高血压", "血脂"],
    "high_risk": ["既往症", "重大疾病", "手术", "癌症", "肿瘤", "病史", "有过大病", "高风险"],
}

_RISK_KEYWORDS: dict[str, str] = {
    "conservative": ["保守", "求稳", "安全", "不冒险"],
    "balanced": ["均衡", "平衡", "适中", "都行", "随便"],
    "aggressive": ["激进", "高风险", "追求收益", "积极"],
}


def _parse_age(text: str) -> int | None:
    m = re.search(r"(\d{1,3})\s*[岁|]", text)
    if m:
        age = int(m.group(1))
        if 0 <= age <= 120:
            return age
    return None


def _parse_gender(text: str) -> str | None:
    if any(kw in text for kw in ("男", "男生", "男性", "先生", "小哥哥")):
        return "male"
    if any(kw in text for kw in ("女", "女生", "女性", "女士", "小姐", "小姐姐")):
        return "female"
    return None


def _parse_occupation(text: str) -> int | None:
    for cls, keywords in _OCCUPATION_CLASS_MAP.items():
        for kw in keywords:
            if kw in text:
                return cls
    return None


def _parse_income(text: str) -> float | None:
    # 匹配 "2.4万", "10万", "2.4w", "10w", "5000元", "5000/月"
    m = re.search(r"([\d.]+)\s*[万|w|W]", text)
    if m:
        return float(m.group(1))
    m = re.search(r"([\d.]+)\s*元", text)
    if m:
        return round(float(m.group(1)) / 10000, 2)
    m = re.search(r"([\d.]+)\s*/?\s*月", text)
    if m:
        return round(float(m.group(1)) * 12 / 10000, 2)
    return None


def _parse_family_role(text: str) -> str | None:
    for role, keywords in _FAMILY_ROLE_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                return role
    return None


def _parse_health(text: str) -> str | None:
    for status, keywords in _HEALTH_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                return status
    return None


def _parse_has_social(text: str) -> bool | None:
    if any(kw in text for kw in ("有", "是", "嗯", "yes", "买了", "交了")):
        return True
    if any(kw in text for kw in ("没有", "没", "无", "不", "no")):
        return False
    return None


def _parse_debt(text: str) -> float | None:
    # "0", "没有", "无" -> 0
    if re.search(r"(没有|无|0|零)", text):
        return 0.0
    m = re.search(r"([\d.]+)\s*[万|w|W]", text)
    if m:
        return float(m.group(1))
    m = re.search(r"([\d.]+)\s*元", text)
    if m:
        return round(float(m.group(1)) / 10000, 2)
    return None


def _parse_risk_preference(text: str) -> str | None:
    for pref, keywords in _RISK_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                return pref
    return None


# 按字段名分发解析器
_PARSERS: dict[str, callable] = {
    "age": _parse_age,
    "occupation": _parse_occupation,
    "annual_income": _parse_income,
    "family_role": _parse_family_role,
    "health_status": _parse_health,
    "has_social_insurance": _parse_has_social,
    "debt_amount": _parse_debt,
    "risk_preference": _parse_risk_preference,
}


# ---------------------------------------------------------------------------
# 核心对话逻辑
# ---------------------------------------------------------------------------

_TRIGGER_KEYWORDS = ("推荐", "帮我选", "出方案", "直接推荐", "够了", "开始推荐", "给方案", "现在推荐")


def _is_trigger(message: str) -> bool:
    return any(kw in message for kw in _TRIGGER_KEYWORDS)


def _try_parse_field(field_name: str, message: str) -> Any:
    parser = _PARSERS.get(field_name)
    if parser:
        return parser(message)
    return None


def _build_profile(state: ConversationState) -> UserProfile | None:
    """从已收集信息构建 UserProfile，必须字段不足返回 None"""
    c = state.collected
    age = c.get("age")
    if age is None:
        return None
    occ_class = c.get("occupation", 1)
    income = c.get("annual_income")
    if income is None:
        return None
    role_str = c.get("family_role", "single")
    try:
        family_role = FamilyRole(role_str)
    except ValueError:
        family_role = FamilyRole.SINGLE

    return UserProfile(
        age=age,
        gender=state.gender_detected or "male",
        occupation_class=occ_class,
        annual_income=income,
        family_role=family_role,
        health_status=c.get("health_status", "good"),
        has_social_insurance=c.get("has_social_insurance", True),
        debt_amount=c.get("debt_amount", 0.0),
        risk_preference=c.get("risk_preference", "balanced"),
    )


def handle_chat(request: ChatRequest) -> ChatResponse:
    """处理一次对话"""
    state = _get_or_create_session(request.session_id)
    message = request.message.strip()

    # 尝试从任意消息中识别性别
    if not state.gender_detected:
        state.gender_detected = _parse_gender(message) or ""

    # 触发推荐
    if _is_trigger(message):
        profile = _build_profile(state)
        if profile is None:
            return ChatResponse(
                reply="信息还不够生成推荐方案。请至少告诉我您的年龄和收入。",
                is_complete=False,
            )
        plan = generate_recommendation(profile)
        return ChatResponse(
            reply="已为您生成推荐方案，请查看下方详情。",
            is_complete=True,
            recommendation=plan,
        )

    # 尝试解析当前字段
    if state.current_field:
        field_name, _ = state.current_field
        parsed = _try_parse_field(field_name, message)
        if parsed is not None:
            state.collected[field_name] = parsed
            state.current_field_idx += 1

            # 也尝试从当前消息提取性别
            if not state.gender_detected:
                state.gender_detected = _parse_gender(message) or ""

            # 检查是否完成
            if state.is_complete:
                profile = _build_profile(state)
                if profile:
                    plan = generate_recommendation(profile)
                    return ChatResponse(
                        reply="信息已收集完毕，正在为您生成推荐方案！",
                        is_complete=True,
                        recommendation=plan,
                    )
                # 不太可能到这里，但防御性处理
                return ChatResponse(
                    reply="信息不完整，请重新开始。",
                    is_complete=False,
                )

            # 返回下一个问题
            next_field_name, next_question = state.current_field  # type: ignore
            return ChatResponse(
                reply=next_question,
                is_complete=False,
            )
        else:
            # 无法解析，提示用户重新输入
            field_name, default_q = state.current_field  # type: ignore
            hint = _field_hint(field_name)
            return ChatResponse(
                reply=f"抱歉，没能理解您的回答。{hint}\n{default_q}",
                is_complete=False,
            )

    # 所有字段已填完但未触发
    return ChatResponse(
        reply='信息已收集完毕，您可以回复"推荐"来获取方案。',
        is_complete=False,
    )


def _field_hint(field_name: str) -> str:
    hints = {
        "age": '请输入数字，如"24岁"或"30"。',
        "occupation": '请描述您的职业，如"程序员"、"教师"、"司机"等。',
        "annual_income": '请输入年收入，如"10万"、"2.4万"或"5000/月"。',
        "family_role": "可选：单身、已婚（经济支柱）、已婚（非支柱）、为子女投保、已退休。",
        "health_status": "可选：良好、亚健康、有既往症。",
        "has_social_insurance": '请回答"有"或"没有"。',
        "debt_amount": '请输入金额，如"50万"、"30万"或"0"。',
        "risk_preference": "可选：保守、均衡、激进。",
    }
    return hints.get(field_name, "请重新描述。")


def reset_session(session_id: str) -> None:
    """重置会话"""
    _conversations.pop(session_id, None)

"""智能问答引导接口 — POST /api/v1/advisor/chat"""

from fastapi import APIRouter

from app.models.advisor import ChatRequest, ChatResponse
from app.services.advisor import handle_chat

router = APIRouter()


@router.post("/advisor/chat", response_model=ChatResponse, summary="智能问答引导")
def advisor_chat(request: ChatRequest) -> ChatResponse:
    """接收用户自然语言消息，返回引导式提问或推荐结果"""
    return handle_chat(request)

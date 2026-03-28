"""智能问答引导模型"""

from pydantic import BaseModel, Field

from app.models.recommendation import RecommendationPlan


class ChatRequest(BaseModel):
    """聊天请求"""
    session_id: str = Field(default="default", description="会话ID")
    message: str = Field(min_length=1, description="用户消息")


class ChatResponse(BaseModel):
    """聊天响应"""
    reply: str = Field(description="回复内容")
    is_complete: bool = Field(default=False, description="信息是否收集完毕")
    recommendation: RecommendationPlan | None = Field(
        default=None, description="推荐方案（is_complete=True时返回）"
    )

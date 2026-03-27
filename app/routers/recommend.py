"""推荐接口 — POST /api/v1/recommend"""

from fastapi import APIRouter, HTTPException

from app.models.user import UserProfile
from app.models.recommendation import RecommendationPlan
from app.services.recommender import generate_recommendation

router = APIRouter()


@router.post("/recommend", response_model=RecommendationPlan, summary="获取保险配置方案")
def recommend(profile: UserProfile) -> RecommendationPlan:
    """根据用户画像生成保险配置方案，包含预算分配和产品推荐"""
    try:
        return generate_recommendation(profile)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"推荐生成失败: {str(e)}")

"""产品模型"""

from pydantic import BaseModel, Field


class InsuranceProduct(BaseModel):
    """保险产品"""
    id: int
    name: str
    company: str = "华泰人寿"
    insurance_type: str
    target_age_min: int = 0
    target_age_max: int = 100
    occupation_limit: int = 6
    payment_period: str = ""
    coverage_period: str = ""
    premium_range: str = ""
    key_features: str = ""
    highlights: str = ""
    suitable_for: str = ""
    detail_url: str = ""
    waiting_period: int = 0
    deductible: str = ""
    coverage_items: str = ""
    rate_data: str | None = None

    model_config = {"from_attributes": True}


class ProductListItem(BaseModel):
    """产品列表项（简化）"""
    id: int
    name: str
    insurance_type: str
    target_age_min: int
    target_age_max: int
    occupation_limit: int
    coverage_period: str = ""
    premium_range: str = ""
    highlights: str = ""


class ProductDetail(InsuranceProduct):
    """产品详情（完整信息）"""
    source_url: str = ""
    premium_annual: str = ""
    premium_monthly: str = ""
    health_notice: str = ""
    renewal: str = ""

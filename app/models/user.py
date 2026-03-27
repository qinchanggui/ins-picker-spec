"""用户输入模型"""

from pydantic import BaseModel, Field

from app.models.enums import CityTier, FamilyRole


class UserProfile(BaseModel):
    """用户画像输入"""
    age: int = Field(ge=0, le=120, description="年龄")
    gender: str = Field(pattern=r"^(male|female)$", description="性别: male/female")
    occupation_class: int = Field(ge=1, le=6, description="职业类别 1-6")
    annual_income: float = Field(gt=0, description="年收入（万元）")
    family_role: FamilyRole = Field(description="家庭角色")
    dependents: int = Field(ge=0, default=0, description="需赡养/抚养人数")
    city_tier: CityTier = Field(default=CityTier.TIER_2, description="城市等级 1-4")
    existing_insurance: dict | None = Field(
        default=None,
        description="已有保障，如 {'critical_illness': 50} 单位万"
    )
    health_status: str = Field(
        default="good",
        pattern=r"^(good|substandard|high_risk)$",
        description="健康状况: good/substandard/high_risk",
    )
    has_social_insurance: bool = Field(default=True, description="是否有社保")
    debt_amount: float = Field(default=0, ge=0, description="负债金额（万元）")
    risk_preference: str = Field(
        default="balanced",
        pattern=r"^(conservative|balanced|aggressive)$",
        description="风险偏好: conservative/balanced/aggressive",
    )

    model_config = {
        "json_schema_extra": {
            "examples": [{
                "age": 30,
                "gender": "male",
                "occupation_class": 1,
                "annual_income": 20,
                "family_role": "single",
                "dependents": 0,
                "city_tier": 2,
            }]
        }
    }

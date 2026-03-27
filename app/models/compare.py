"""产品对比模型"""

from pydantic import BaseModel, Field


class CompareRequest(BaseModel):
    """产品对比请求"""
    product_ids: list[int] = Field(min_length=2, max_length=5, description="待对比产品ID列表（2-5个）")

    model_config = {
        "json_schema_extra": {
            "examples": [{"product_ids": [1, 2, 3]}]
        }
    }


class CompareItem(BaseModel):
    """单个产品的对比项"""
    product_id: int
    product_name: str
    insurance_type: str = ""
    insurance_type_name: str = ""
    target_age_range: str = ""
    coverage_period: str = ""
    waiting_period: str = ""
    deductible: str = ""
    is_standalone: bool = True
    coverage_items: list[str] = Field(default_factory=list)
    suitable_for: list[str] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list)


class CompareResult(BaseModel):
    """产品对比结果"""
    products: list[CompareItem] = Field(description="各产品对比详情")
    dimensions: list[str] = Field(description="对比维度")
    summary: list[str] = Field(default_factory=list, description="对比摘要")

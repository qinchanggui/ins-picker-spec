"""推荐结果模型"""

from pydantic import BaseModel, Field


class BudgetAllocation(BaseModel):
    """单个险种的预算分配"""
    insurance_type: str = Field(description="险种代码")
    insurance_type_name: str = Field(description="险种名称")
    percent: float = Field(description="预算占比 (%)")
    amount: float = Field(description="预算金额 (万元/年)")
    suggested_coverage: str = Field(description="建议保额")


class RecommendedProduct(BaseModel):
    """推荐的单个产品"""
    product_id: int
    product_name: str
    insurance_type: str
    coverage_period: str = ""
    premium_range: str = ""
    reason: str = Field(description="推荐理由")
    status: str = Field(default="", description="已有保障状态: 已有/不足/空")
    pros: list[str] = Field(default_factory=list, description="优点列表")
    cons: list[str] = Field(default_factory=list, description="缺点/注意事项列表")
    tag: str = Field(default="", description="标签：首选/备选/经济款")
    is_standalone: bool = Field(default=True, description="是否可独立投保")
    health_note: str = Field(default="", description="健康告知相关提示")
    estimated_premium: float = Field(default=-1, description="预估年保费（元），-1表示无法估算")
    comparison: str = Field(default="", description="与同险种首选产品的对比说明")


class UserProfileSummary(BaseModel):
    """用户画像摘要"""
    age: int
    gender: str
    occupation_class: int
    annual_income: float
    family_role: str
    age_group: str
    dependents: int


class RecommendationPlan(BaseModel):
    """推荐方案"""
    user_profile: UserProfileSummary
    annual_budget_min: float = Field(description="年保费预算下限 (万元)")
    annual_budget_max: float = Field(description="年保费预算上限 (万元)")
    budget_allocations: list[BudgetAllocation] = Field(default_factory=list)
    recommended_products: list[RecommendedProduct] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list, description="方案级警告提示")
    disclaimer: str

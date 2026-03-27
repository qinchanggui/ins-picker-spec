"""长期配置时间线路由"""

from fastapi import APIRouter, Query

from pydantic import BaseModel, Field

router = APIRouter()


class TimelineStage(BaseModel):
    """单个阶段的配置建议"""
    age_range: str = Field(description="年龄段，如 20-25岁")
    priority: str = Field(description="配置优先级：必选/推荐/可选")
    insurance_types: list[str] = Field(description="该阶段应配置的险种列表")
    reason: str = Field(description="配置理由")
    estimated_budget: str = Field(description="预估年保费范围")


class TimelineResponse(BaseModel):
    """时间线响应"""
    current_age: int
    annual_income: float
    family_role: str
    stages: list[TimelineStage]


# 年龄段配置规则
_STAGE_RULES = [
    {
        "age_range": "18-25岁",
        "priority": "必选",
        "insurance_types": ["medical", "accident"],
        "reason": "刚步入社会，收入有限，优先用低保费覆盖大风险：百万医疗+意外险是性价比最高的组合",
        "budget_factor": (0.03, 0.05),
    },
    {
        "age_range": "26-35岁",
        "priority": "必选",
        "insurance_types": ["medical", "critical_illness", "accident", "life"],
        "reason": "事业上升期，家庭责任加重，需全面保障：重疾险锁定年轻费率，定期寿险保障家庭",
        "budget_factor": (0.05, 0.08),
    },
    {
        "age_range": "36-45岁",
        "priority": "推荐",
        "insurance_types": ["medical", "critical_illness", "accident", "life", "annuity"],
        "reason": "家庭责任最重阶段，需足额保障+开始养老储备：重疾保额应覆盖3-5年收入",
        "budget_factor": (0.06, 0.10),
    },
    {
        "age_range": "46-55岁",
        "priority": "推荐",
        "insurance_types": ["medical", "critical_illness", "accident", "annuity", "pension"],
        "reason": "健康状况开始变化，重疾出险率上升，医疗险最为关键，同时加大养老投入",
        "budget_factor": (0.07, 0.12),
    },
    {
        "age_range": "56-65岁",
        "priority": "可选",
        "insurance_types": ["medical", "accident", "annuity"],
        "reason": "退休前后，以医疗和意外为主，重疾险性价比较低，年金补充养老收入",
        "budget_factor": (0.05, 0.08),
    },
    {
        "age_range": "66岁以上",
        "priority": "可选",
        "insurance_types": ["medical", "accident"],
        "reason": "以医疗报销和意外保障为主，建议选择防癌医疗险等老年可投保产品",
        "budget_factor": (0.04, 0.06),
    },
]

INSURANCE_TYPE_NAMES_CN = {
    "medical": "医疗险",
    "critical_illness": "重疾险",
    "accident": "意外险",
    "life": "寿险",
    "annuity": "年金险",
    "pension": "个人养老金",
}


def _age_to_stage_index(age: int) -> int:
    """根据年龄返回所属阶段索引"""
    boundaries = [(18, 25), (26, 35), (36, 45), (46, 55), (56, 65), (66, 120)]
    for i, (lo, hi) in enumerate(boundaries):
        if lo <= age <= hi:
            return i
    return 0


@router.get("/plan/timeline", response_model=TimelineResponse)
def get_plan_timeline(
    age: int = Query(ge=18, le=120, description="当前年龄"),
    annual_income: float = Query(gt=0, description="年收入（万元）"),
    family_role: str = Query(description="家庭角色"),
):
    """获取分阶段保险配置时间线"""
    current_idx = _age_to_stage_index(age)
    stages = []

    for i, rule in enumerate(_STAGE_RULES):
        # 当前及未来阶段
        if i < current_idx:
            continue

        lo, hi = rule["budget_factor"]
        budget_min = annual_income * lo
        budget_max = annual_income * hi

        stages.append(TimelineStage(
            age_range=rule["age_range"],
            priority=rule["priority"],
            insurance_types=rule["insurance_types"],
            reason=rule["reason"],
            estimated_budget=f"{budget_min:.2f}-{budget_max:.2f}万元/年",
        ))

    return TimelineResponse(
        current_age=age,
        annual_income=annual_income,
        family_role=family_role,
        stages=stages,
    )

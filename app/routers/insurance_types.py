"""险种说明与预算计算接口"""

from fastapi import APIRouter, Query

from app.data.database import execute_query
from app.models.enums import INSURANCE_TYPE_NAMES, INSURANCE_TYPE_DESCRIPTIONS, InsuranceType, FamilyRole
from app.models.recommendation import BudgetAllocation
from app.services.budget import calculate_budget

router = APIRouter()


@router.get("/insurance-types", summary="获取所有险种说明")
def list_insurance_types():
    """返回所有险种代码、名称和描述"""
    return [
        {
            "code": t.value,
            "name": INSURANCE_TYPE_NAMES[t],
            "description": INSURANCE_TYPE_DESCRIPTIONS[t],
        }
        for t in InsuranceType
    ]


@router.get("/budget-calc", summary="保费预算计算")
def budget_calc(
    annual_income: float = Query(..., gt=0, description="年收入（万元）"),
    family_role: FamilyRole = Query(..., description="家庭角色"),
    age: int = Query(30, ge=0, le=120, description="年龄"),
):
    """独立预算计算接口，返回各险种预算分配"""
    budget_min, budget_max, allocations = calculate_budget(annual_income, family_role, age)
    return {
        "annual_income": annual_income,
        "family_role": family_role.value,
        "budget_min": budget_min,
        "budget_max": budget_max,
        "budget_allocations": allocations,
    }

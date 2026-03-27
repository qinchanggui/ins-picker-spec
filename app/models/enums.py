"""枚举定义：险种、职业类别、家庭角色、城市等级、年龄段"""

from enum import Enum


class InsuranceType(str, Enum):
    """险种枚举"""
    MEDICAL = "medical"
    CRITICAL_ILLNESS = "critical_illness"
    ACCIDENT = "accident"
    LIFE = "life"
    ANNUITY = "annuity"
    PENSION = "pension"


class FamilyRole(str, Enum):
    """家庭角色枚举"""
    SINGLE = "single"
    MARRIED_PRIMARY = "married_primary"
    MARRIED_SECONDARY = "married_secondary"
    PARENT = "parent"
    RETIRED = "retired"


class AgeGroup(str, Enum):
    """年龄段枚举"""
    CHILD = "child"       # 0-17
    YOUTH = "youth"       # 18-30
    MIDDLE = "middle"     # 31-50
    SENIOR = "senior"     # 51-65
    ELDERLY = "elderly"   # 66+


class CityTier(int, Enum):
    """城市等级"""
    TIER_1 = 1
    TIER_2 = 2
    TIER_3 = 3
    TIER_4 = 4


INSURANCE_TYPE_NAMES: dict[InsuranceType, str] = {
    InsuranceType.MEDICAL: "医疗保险",
    InsuranceType.CRITICAL_ILLNESS: "疾病保险（重疾）",
    InsuranceType.ACCIDENT: "意外保险",
    InsuranceType.LIFE: "人寿保险",
    InsuranceType.ANNUITY: "年金保险",
    InsuranceType.PENSION: "个人养老金",
}

INSURANCE_TYPE_DESCRIPTIONS: dict[InsuranceType, str] = {
    InsuranceType.MEDICAL: "报销医疗费用，包括住院、门诊、手术等",
    InsuranceType.CRITICAL_ILLNESS: "确诊即赔，覆盖重大疾病，补偿收入损失",
    InsuranceType.ACCIDENT: "意外身故/伤残/医疗，低保费高杠杆",
    InsuranceType.LIFE: "身故/全残保障，定期寿险或终身寿险",
    InsuranceType.ANNUITY: "养老/教育储备，按期领取年金",
    InsuranceType.PENSION: "个人养老金账户产品，税收优惠",
}


def get_age_group(age: int) -> AgeGroup:
    """根据年龄返回年龄段"""
    if age <= 17:
        return AgeGroup.CHILD
    elif age <= 30:
        return AgeGroup.YOUTH
    elif age <= 50:
        return AgeGroup.MIDDLE
    elif age <= 65:
        return AgeGroup.SENIOR
    else:
        return AgeGroup.ELDERLY

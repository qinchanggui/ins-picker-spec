"""应用配置管理"""

from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    """应用配置，支持环境变量覆盖"""

    app_name: str = "保险产品智能推荐系统"
    app_version: str = "0.1.0"
    debug: bool = False

    # 数据库
    db_path: str = str(Path(__file__).resolve().parent.parent / "data" / "ins_picker.db")

    # 免责声明
    disclaimer: str = "本建议基于行业通用标准生成，不构成具体保险产品的销售推荐。实际投保请以保险公司官方条款为准。"

    model_config = {"env_prefix": "INS_"}


settings = Settings()

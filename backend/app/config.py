from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent
ENV_FILE = BASE_DIR.joinpath(".env")

UPLOAD_DIR = BASE_DIR / "uploads"
ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.txt'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

class Settings(BaseSettings):
    DATABASE_URL: str
    JWT_SECRET_KEY: str
    JWT_EXPIRE_HOURS: int = 24
    JWT_ALGORITHM: str = 'HS256'

    MCP_HOST : str = "127.0.0.1"
    MCP_BIND_HOST: str = "0.0.0.0"  # MCP 服务监听地址；Docker 部署需 0.0.0.0，与 MCP_HOST（连接地址）分离
    MCP_PORT : int = 8001
    MCP_PATH: str = "/mcp"
    LLM_MODEL_NAME: str = "deepseek-v4-flash"
    AGENT_RECURSION_LIMIT: int = 25
    LLM_BASE_URL: str = "https://api.deepseek.com"
    LLM_API_KEY: str

    # 视觉模型（拍照识别课表用，可选；未配置则走 LLM 配置，DeepSeek 纯文本不支持图片）
    OCR_BASE_URL: str = ""
    OCR_API_KEY: str = ""
    OCR_MODEL_NAME: str = ""

    # 微信小程序配置
    WECHAT_APPID: str = ""
    WECHAT_SECRET: str = ""

    # 外部数据 API 配置
    WGER_BASE_URL: str = "https://wger.de/api/v2"   # 运动库（免费免注册）
    TIANAPI_KEY: str = ""                            # 天聚数行 key（饮食营养接口，注册后填入）

    model_config = SettingsConfigDict(
        env_file=ENV_FILE, env_file_encoding="utf-8")

settings = Settings()
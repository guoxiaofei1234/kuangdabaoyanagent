# -*- coding: utf-8 -*-
"""平台配置：统一从环境变量读取，缺省值保证开箱即用。"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
WEB_DIR = BASE_DIR / "web"
FILES_DIR = DATA_DIR / "files"
BACKUP_DIR = DATA_DIR / "backups"
MCP_DIR = BASE_DIR / "mcp_service"

for _d in (DATA_DIR, FILES_DIR, BACKUP_DIR):
    _d.mkdir(parents=True, exist_ok=True)


def _load_dotenv() -> None:
    """读取项目根目录 .env（无第三方依赖），已存在的环境变量优先。"""
    env_file = BASE_DIR / ".env"
    if not env_file.exists():
        return
    for raw in env_file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()


def _bool(key: str, default: bool = False) -> bool:
    return str(os.environ.get(key, "")).strip().lower() in ("1", "true", "yes", "on") or (
        default and not str(os.environ.get(key, "")).strip()
    )


APP_NAME = os.environ.get("APP_NAME", "矿大升学指导与推免服务平台")
APP_VERSION = "1.0.0"
SECRET_KEY = os.environ.get("SECRET_KEY", "cumt-tuimian-platform-dev-secret")
TOKEN_TTL_HOURS = int(os.environ.get("TOKEN_TTL_HOURS", "12"))
DATABASE_URL = os.environ.get("DATABASE_URL", f"sqlite:///{DATA_DIR / 'platform.db'}")
APP_PORT = int(os.environ.get("APP_PORT", "8080"))

MCP_MODE = os.environ.get("MCP_MODE", "local").strip().lower()
MCP_URL = os.environ.get("MCP_URL", "http://127.0.0.1:8000/mcp").strip()
MCP_GEN_DIR = Path(os.environ.get("MCP_GEN_DIR", MCP_DIR / "generated")).resolve()
MCP_GEN_DIR.mkdir(parents=True, exist_ok=True)

LLM_ENABLED = _bool("LLM_ENABLED", False) and bool(os.environ.get("LLM_API_KEY", "").strip())
LLM_BASE_URL = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
LLM_API_KEY = os.environ.get("LLM_API_KEY", "").strip()
LLM_MODEL = os.environ.get("LLM_MODEL", "gpt-4o-mini")
LLM_TIMEOUT = int(os.environ.get("LLM_TIMEOUT", "60"))

ROLE_LABELS = {
    "student": "学生",
    "teacher": "升学指导老师",
    "admin": "系统管理员",
    "guest": "访客",
}

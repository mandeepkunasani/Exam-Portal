"""Database settings: .streamlit/secrets.toml [mysql] section, overridden by MYSQL_* environment variables."""
import os
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECRETS_FILE = ROOT / ".streamlit" / "secrets.toml"


def mysql_settings() -> dict:
    cfg = {"host": "localhost", "port": 3306, "user": "root", "password": "", "database": "srm_exam_portal"}
    if SECRETS_FILE.exists():
        with open(SECRETS_FILE, "rb") as f:
            cfg.update(tomllib.load(f).get("mysql", {}))
    for key in cfg:
        env = os.getenv(f"MYSQL_{key.upper()}")
        if env is not None:
            cfg[key] = env
    cfg["port"] = int(cfg["port"])
    return cfg

import os
from dotenv import load_dotenv
import base64

load_dotenv()
class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "dev-secret-change-me")
    MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DB = os.getenv("MYSQL_DB", "secure_hr")
    APP_MASTER_KEY = os.getenv("APP_MASTER_KEY_BASE64", None)
    if APP_MASTER_KEY:
        APP_MASTER_KEY = base64.b64decode(APP_MASTER_KEY)
    else:
        import os as _os
        APP_MASTER_KEY = _os.urandom(32)

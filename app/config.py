import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DATABASE_URL = os.environ.get(
    "DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'vetting.db')}"
)

SECRET_KEY = os.environ.get(
    "SECRET_KEY", "sbdm-vetting-system-secret-key-change-in-production"
)

APP_NAME = "SBDM Conflict of Interest Vetting & Monitoring System"
APP_VERSION = "1.0.0"

# Session cookie name
SESSION_COOKIE = "vetting_session"

# Risk thresholds
RISK_LEVELS = {
    "GREEN": "No conflicts detected",
    "AMBER": "Potential conflicts - review required",
    "RED": "Conflicts detected - immediate attention required",
}

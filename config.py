import os

DB_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD", ""),
    "database": os.getenv("MYSQL_DATABASE", "scholarship_portal"),
}

SECRET_KEY = os.getenv("SESSION_SECRET", "change-this-secret-key")
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "static", "uploads")
MAX_CONTENT_LENGTH = 8 * 1024 * 1024

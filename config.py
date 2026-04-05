import os
from dotenv import load_dotenv

load_dotenv()

# Database Configuration
DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql://postgres:postgres@localhost:5432/todo_app')

# JWT Configuration
SECRET_KEY = os.getenv('SECRET_KEY', 'your-secret-key-here-change-this-in-production')
ALGORITHM = 'HS256'
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7

# API Configuration
API_PREFIX = '/api/v1'
API_VERSION = '1.0'
API_DOCS = '/docs'

# CORS Configuration
ALLOWED_ORIGINS = os.getenv('ALLOWED_ORIGINS', 'http://localhost:8000')

# Session Configuration
SESSION_TIMEOUT = 3600  # 1 hour
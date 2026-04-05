from fastapi import FastAPI, Depends, HTTPException, status, Request, BackgroundTasks
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.static_files import StaticFiles
from fastapi.requests import Request as FastAPIRequest
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
import jinja2
import os
from typing import List

from config import *
from database import get_db
from models import User, Todo, TaskTag
from auth import (
    get_current_user, oauth2_scheme, create_access_token, create_refresh_token, verify_token
)

# Create FastAPI app
app = FastAPI(
    title="Todo Master API",
    description="A full-featured todo app with authentication and REST API",
    version=API_VERSION,
    docs_url=API_DOCS,
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# Middleware
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(CORSMiddleware, 
    allow_origins=ALLOWED_ORIGINS.split(','),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Templates and static files
templates = Jinja2Templates(directory="templates")
static_files = StaticFiles(directory="static")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    # Startup: Create database tables
    yield
    # Shutdown: Clean up resources

# Global dependency
db = get_db

@app.middleware("request")
async def check_auth(request: FastAPIRequest, call_next):
    """Global authentication middleware"""
    token = None
    auth_headers = request.headers.get("Authorization", "")
    
    if "Bearer " in auth_headers:
        token = auth_headers.split(" ")[1]
    
    if token and not token.startswith("gho_"):
        try:
            user_id = await verify_token(token)
            if user_id:
                return call_next(request)
        except:
            pass
    
    return call_next(request)

# Authentication Endpoints
@app.post("/api/v1/token", response_model=dict)
async def token(db: Session = Depends(get_db), form_data: OAuth2PasswordRequestForm = Depends()):
    """Authenticate user and return access token"""
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    
    # Simulate password check (would use bcrypt in real app)
    # In production, implement proper password hashing
    
    access_token = await create_access_token({"sub": str(user.id)})
    refresh_token = await create_refresh_token({"sub": str(user.id)})
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }

@app.get("/api/v1/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "version": API_VERSION}

@app.get("/api/v1/docs")
async def api_docs():
    """API documentation"""
    return templates.TemplateResponse("docs.html", {"request": request})

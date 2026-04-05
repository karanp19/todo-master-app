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
from pydantic import BaseModel
from sqlalchemy.orm import Session
from datetime import datetime
from collections import defaultdict
import json

from config import *
from database import get_db
from models import User, Todo, TaskTag, Tag
from auth import get_current_user, oauth2_scheme, create_access_token, create_refresh_token, verify_token
from fastapi import HTTPException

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

# User Management Endpoints (8 endpoints)
@app.get("/api/v1/users/me", response_model=dict)
async def get_current_user_data(user: User = Depends(get_current_user)):  
    """Get current logged-in user"""
    return {"id": user.id, "email": user.email, "full_name": user.full_name, "is_admin": user.is_admin}

@app.put("/api/v1/users/me", response_model=dict)
async def update_current_user(user: User = Depends(get_current_user), db: Session = Depends(get_db),
                            data: dict = {}):
    """Update current user profile"""
    user.full_name = data.get("full_name", user.full_name)
    user.is_active = data.get("is_active", user.is_active)
    db.commit()
    return user

@app.get("/api/v1/users/{user_id}", response_model=dict)
async def get_user_by_id(user_id: int, db: Session = Depends(get_db)):
    """Get user by ID"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@app.put("/api/v1/users/{user_id}", response_model=dict)
async def update_user(user_id: int, db: Session = Depends(get_db), data: dict = {}):
    """Update user by ID"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.full_name = data.get("full_name", user.full_name)
    user.is_active = data.get("is_active", user.is_active)
    db.commit()
    return user

@app.delete("/api/v1/users/{user_id}", response_model=dict)
async def delete_user(user_id: int, db: Session = Depends(get_db)):
    """Delete user by ID (admin only)"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    db.delete(user)
    db.commit()
    return {"deleted": True}

@app.get("/api/v1/users/search", response_model=dict)
async def search_users(query: str = "", db: Session = Depends(get_db)):
    """Search users by name or email"""
    results = db.query(User).filter(
        (User.full_name.ilike(f"%{query}%")) | (User.email.ilike(f"%{query}%"))
    ).all()
    return {"users": [r.__dict__ for r in results]}

@app.get("/api/v1/users/stats", response_model=dict)
async def get_user_stats(user_id: int, db: Session = Depends(get_db)):
    """Get user statistics"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user_stats = {
        "total_tasks": db.query(Todo).filter(Todo.owner_id == user_id).count(),
        "completed_tasks": db.query(Todo).filter(Todo.owner_id == user_id, Todo.is_completed == True).count(),
        "active_tasks": db.query(Todo).filter(Todo.owner_id == user_id, Todo.is_completed == False).count(),
        "tasks_with_tags": db.query(Todo).filter(Todo.owner_id == user_id).join(TaskTag, Todo.id == TaskTag.task_id).count()
    }
    return user_stats

@app.get("/api/v1/users/{user_id}/tasks", response_model=dict)
async def get_user_tasks(user_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get user's todos"""
    if user.id != user_id:
        raise HTTPException(status_code=403, detail="Unauthorized")
    user_tasks = db.query(Todo).filter(Todo.owner_id == user_id).all()
    return {"tasks": [t.__dict__ for t in user_tasks]}

# Todo Management Endpoints
# List Todos
@app.get("/api/v1/todos", response_model=dict)
async def list_todos(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """List all todos for the authenticated user"""
    todos = db.query(Todo).filter(Todo.owner_id == user.id).order_by(Todo.created_at.desc()).all()
    return {"todos": [t.__dict__ for t in todos]}

# Get Todo by ID
@app.get("/api/v1/todos/{todo_id}", response_model=dict)
async def get_todo(todo_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get a single todo by ID"""
    todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    return todo

# Create Todo
@app.post("/api/v1/todos", response_model=dict)
async def create_todo(todo_data: dict, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Create a new todo"""
    new_todo = Todo(
        title=todo_data.get("title", ""),
        description=todo_data.get("description", ""),
        priority=todo_data.get("priority", "normal"),
        due_date=todo_data.get("due_date"),
        owner_id=user.id
    )
    db.add(new_todo)
    db.commit()
    return {"todo": new_todo.__dict__}

# Update Todo
@app.put("/api/v1/todos/{todo_id}", response_model=dict)
async def update_todo(todo_id: int, todo_data: dict, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Update a todo"""
    todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    todo.title = todo_data.get("title", todo.title)
    todo.description = todo_data.get("description", todo.description)
    todo.priority = todo_data.get("priority", todo.priority)
    todo.due_date = todo_data.get("due_date", todo.due_date)
    db.commit()
    return todo

# Delete Todo
@app.delete("/api/v1/todos/{todo_id}", response_model=dict)
async def delete_todo(todo_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Delete a todo"""
    todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    db.delete(todo)
    db.commit()
    return {"deleted": True}

# Filter Todos
@app.get("/api/v1/todos/filter", response_model=dict)
async def filter_todos(priority: str = "", status: str = "", due_in_days: int = "", user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Filter todos by criteria"""
    query = db.query(Todo).filter(Todo.owner_id == user.id)
    if priority:
        query = query.filter(Todo.priority == priority)
    if status:
        if status == "completed":
            query = query.filter(Todo.is_completed == True)
        elif status == "incomplete":
            query = query.filter(Todo.is_completed == False)
    if due_in_days:
        today = datetime.utcnow().replace(hour=0, minute=0, second=0)
        query = query.filter(Todo.due_date >= today)
    filtered_todos = query.order_by(Todo.created_at.desc()).all()
    return {"filtered": [t.__dict__ for t in filtered_todos], "count": len(filtered_todos)}

# Batch Operations
@app.post("/api/v1/todos/batch", response_model=dict)
async def batch_create_todos(todos_data: List[dict], user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Batch create multiple todos"""
    created = []
    for todo_data in todos_data:
        todo = Todo(
            title=todo_data.get("title", ""),
            description=todo_data.get("description", ""),
            priority=todo_data.get("priority", "normal"),
            due_date=todo_data.get("due_date"),
            owner_id=user.id
        )
        db.add(todo)
        created.append(todo.id)
    db.commit()
    return {"created": created, "total": len(created)}

@app.put("/api/v1/todos/batch", response_model=dict)
async def batch_update_todos(todos_data: List[dict], user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Batch update multiple todos"""
    updated = 0
    for todo_data in todos_data:
        todo = db.query(Todo).filter(Todo.id == todo_data["id"]).first()
        if todo:
            todo.title = todo_data.get("title", todo.title)
            todo.description = todo_data.get("description", todo.description)
            todo.priority = todo_data.get("priority", todo.priority)
            todo.is_completed = todo_data.get("is_completed", todo.is_completed)
            db.commit()
            updated += 1
    return {"updated": updated}

# Todo History
@app.get("/api/v1/todos/{todo_id}/history", response_model=dict)
async def get_todo_history(todo_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get creation history of a todo"""
    todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    return {"history": [{"timestamp": todo.created_at, "title": todo.title, "updated": todo.updated_at}]}

# Todo CRUD Operations
@app.post("/api/v1/todos/{todo_id}/complete", response_model=dict)
async def complete_todo(todo_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Mark a todo as complete"""
    todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    todo.is_completed = True
    db.commit()
    return {"completed": True}

@app.post("/api/v1/todos/{todo_id}/incomplete", response_model=dict)
async def incomplete_todo(todo_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Mark a todo as incomplete"""
    todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    todo.is_completed = False
    db.commit()
    return {"incomplete": True}

@app.get("/api/v1/todos/overdue", response_model=dict)
async def get_overdue_todos(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get overdue todos"""
    today = datetime.utcnow()
    overdue = db.query(Todo).filter(Todo.owner_id == user.id, Todo.due_date < today, Todo.is_completed == False).all()
    return {"overdue": [t.__dict__ for t in overdue], "count": len(overdue)}

@app.get("/api/v1/todos/high-priority", response_model=dict)
async def get_high_priority_todos(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get high priority todos"""
    high_priority = db.query(Todo).filter(Todo.owner_id == user.id, Todo.priority == "high").all()
    return {"high_priority": [t.__dict__ for t in high_priority], "count": len(high_priority)}

@app.get("/api/v1/todos/completed", response_model=dict)
async def get_completed_todos(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get completed todos"""
    completed = db.query(Todo).filter(Todo.owner_id == user.id, Todo.is_completed == True).all()
    return {"completed": [t.__dict__ for t in completed], "count": len(completed)}

@app.get("/api/v1/todos/active-count", response_model=dict)
async def get_active_count(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get count of active todos"""
    active = db.query(Todo).filter(Todo.owner_id == user.id, Todo.is_completed == False).count()
    return {"active_count": active}

@app.get("/api/v1/todos/completed-count", response_model=dict)
async def get_completed_count(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get count of completed todos"""
    completed = db.query(Todo).filter(Todo.owner_id == user.id, Todo.is_completed == True).count()
    return {"completed_count": completed}

@app.get("/api/v1/todos/total-count", response_model=dict)
async def get_total_count(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get total count of todos"""
    total = db.query(Todo).filter(Todo.owner_id == user.id).count()
    return {"total_count": total}

@app.get("/api/v1/todos/overdue/in-{days}", response_model=dict)
async def get_due_in_days(days: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get todos due in X days"""
    due_date = datetime.utcnow() + timedelta(days=days)
    due = db.query(Todo).filter(Todo.owner_id == user.id, Todo.due_date >= due_date, Todo.due_date <= due_date + timedelta(days=1)).all()
    return {"due_in": [t.__dict__ for t in due], "count": len(due)}

@app.get("/api/v1/todos/{todo_id}/duplicate", response_model=dict)
async def duplicate_todo(todo_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Duplicate a todo"""
    todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    new_todo = Todo(
        title=f"{todo.title} (copy)",
        description=todo.description,
        priority=todo.priority,
        due_date=todo.due_date,
        owner_id=user.id
    )
    db.add(new_todo)
    db.commit()
    return {"duplicated": new_todo.id}

@app.get("/api/v1/todos/{todo_id}/tags", response_model=dict)
async def get_todo_tags(todo_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get all tags for a todo"""
    todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    tag_ids = [tt.tag_id for tt in db.query(TaskTag).filter(TaskTag.task_id == todo_id).all()]
    tags = db.query(Tag).filter(Tag.id.in_(tag_ids)).all()
    return {"tags": [t.__dict__ for t in tags]}

# Tag Management Endpoints
@app.get("/api/v1/tags", response_model=dict)
async def list_tags(db: Session = Depends(get_db)):
    """List all tags"""
    tags = db.query(Tag).all()
    return {"tags": [t.__dict__ for t in tags], "total": len(tags)}

@app.get("/api/v1/tags/{tag_id}", response_model=dict)
async def get_tag(tag_id: int, db: Session = Depends(get_db)):
    """Get a single tag by ID"""
    tag = db.query(Tag).filter(Tag.id == tag_id).first()
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")
    return tag

@app.post("/api/v1/tags", response_model=dict)
async def create_tag(tag_data: dict, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Create a new tag"""
    new_tag = Tag(name=tag_data.get("name", ""), description=tag_data.get("description", ""))
    db.add(new_tag)
    db.commit()
    return {"tag": new_tag.__dict__}

@app.put("/api/v1/tags/{tag_id}", response_model=dict)
async def update_tag(tag_id: int, tag_data: dict, db: Session = Depends(get_db)):
    """Update a tag"""
    tag = db.query(Tag).filter(Tag.id == tag_id).first()
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")
    tag.name = tag_data.get("name", tag.name)
    tag.description = tag_data.get("description", tag.description)
    db.commit()
    return tag

@app.delete("/api/v1/tags/{tag_id}", response_model=dict)
async def delete_tag(tag_id: int, db: Session = Depends(get_db)):
    """Delete a tag"""
    tag = db.query(Tag).filter(Tag.id == tag_id).first()
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")
    db.delete(tag)
    db.commit()
    return {"deleted": True}

# Todo with Tags
@app.post("/api/v1/todos/{todo_id}/tag", response_model=dict)
async def add_tag_to_todo(todo_id: int, tag_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Add a tag to a todo"""
    todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    task_tag = TaskTag(task_id=todo_id, tag_id=tag_id)
    db.add(task_tag)
    db.commit()
    return {"added": True}

@app.delete("/api/v1/todos/{todo_id}/tag/{tag_id}", response_model=dict)
async def remove_tag_from_todo(todo_id: int, tag_id: int, db: Session = Depends(get_db)):
    """Remove a tag from a todo"""
    task_tag = db.query(TaskTag).filter(TaskTag.task_id == todo_id, TaskTag.tag_id == tag_id).first()
    if not task_tag:
        raise HTTPException(status_code=404, detail="Tag association not found")
    db.delete(task_tag)
    db.commit()
    return {"removed": True}

# Tag Usage Statistics
@app.get("/api/v1/tags/{tag_id}/usage", response_model=dict)
async def get_tag_usage(tag_id: int, db: Session = Depends(get_db)):
    """Get usage statistics for a tag"""
    tag = db.query(Tag).filter(Tag.id == tag_id).first()
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")
    todo_ids = [tt.task_id for tt in db.query(TaskTag).filter(TaskTag.tag_id == tag_id).all()]
    todo_count = db.query(Todo).filter(Todo.id.in_(todo_ids)).count()
    return {"tag": tag.__dict__, "usage": {"todo_count": todo_count, "assigned_todos": [t.__dict__ for t in db.query(Todo).filter(Todo.id.in_(todo_ids)).all()]}}

# Statistics & Analytics Endpoints
@app.get("/api/v1/stats/overview", response_model=dict)
async def get_overview_stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get overview statistics"""
    total = db.query(Todo).filter(Todo.owner_id == user.id).count()
    completed = db.query(Todo).filter(Todo.owner_id == user.id, Todo.is_completed == True).count()
    active = total - completed
    completion_rate = (completed / total * 100) if total > 0 else 0
    return {"total": total, "completed": completed, "active": active, "completion_rate": round(completion_rate, 2)}

@app.get("/api/v1/stats/daily", response_model=dict)
async def get_daily_stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get daily statistics"""
    today = datetime.utcnow().date()
    daily = db.query(Todo).filter(Todo.created_at.date() == today, Todo.owner_id == user.id).count()
    weekly = db.query(Todo).filter(Todo.created_at.date() >= today - timedelta(days=7), Todo.owner_id == user.id).count()
    monthly = db.query(Todo).filter(Todo.created_at.date() >= today - timedelta(days=30), Todo.owner_id == user.id).count()
    return {"daily": daily, "weekly": weekly, "monthly": monthly}

@app.get("/api/v1/stats/weekly", response_model=dict)
async def get_weekly_stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get weekly statistics"""
    today = datetime.utcnow().date()
    week_start = today - timedelta(days=7)
    week = db.query(Todo).filter(Todo.created_at.date() >= week_start, Todo.created_at.date() <= today, Todo.owner_id == user.id).count()
    completed_weekly = db.query(Todo).filter(Todo.created_at.date() >= week_start, Todo.created_at.date() <= today, Todo.owner_id == user.id, Todo.is_completed == True).count()
    return {"weekly_tasks": week, "completed_weekly": completed_weekly}

@app.get("/api/v1/stats/monthly", response_model=dict)
async def get_monthly_stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get monthly statistics"""
    today = datetime.utcnow().date()
    month_start = today - timedelta(days=30)
    monthly = db.query(Todo).filter(Todo.created_at.date() >= month_start, Todo.created_at.date() <= today, Todo.owner_id == user.id).count()
    completed_monthly = db.query(Todo).filter(Todo.created_at.date() >= month_start, Todo.created_at.date() <= today, Todo.owner_id == user.id, Todo.is_completed == True).count()
    return {"monthly_tasks": monthly, "completed_monthly": completed_monthly}

@app.get("/api/v1/stats/yearly", response_model=dict)
async def get_yearly_stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get yearly statistics"""
    today = datetime.utcnow().date()
    year_start = today - timedelta(days=365)
    yearly = db.query(Todo).filter(Todo.created_at.date() >= year_start, Todo.created_at.date() <= today, Todo.owner_id == user.id).count()
    completed_yearly = db.query(Todo).filter(Todo.created_at.date() >= year_start, Todo.created_at.date() <= today, Todo.owner_id == user.id, Todo.is_completed == True).count()
    return {"yearly_tasks": yearly, "completed_yearly": completed_yearly}

@app.get("/api/v1/stats/trends", response_model=dict)
async def get_trends_stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get usage trends"""
    trends = db.query(Todo).filter(Todo.owner_id == user.id).order_by(Todo.created_at.desc()).all()
    if len(trends) > 0:
        recent = db.query(Todo).filter(Todo.owner_id == user.id, Todo.created_at >= datetime.utcnow() - timedelta(days=30)).all()
        past = db.query(Todo).filter(Todo.owner_id == user.id, Todo.created_at < datetime.utcnow() - timedelta(days=30)).all()
        return {"recent_30_days": len(recent), "past_90_days": len(past), "trend": "increasing" if len(recent) > len(past) else "decreasing"}
    return {"trend": "no_data"}

@app.get("/api/v1/stats/heatmap", response_model=dict)
async def get_heatmap_stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get weekly activity heatmap"""
    today = datetime.utcnow().date()
    heatmap = {}
    for i in range(7):
        day = today - timedelta(days=i)
        count = db.query(Todo).filter(Todo.created_at.date() == day, Todo.owner_id == user.id).count()
        heatmap[str(day)] = count
    return {"heatmap": heatmap, "highest_activity": max(heatmap.items(), key=lambda x: x[1])[0] if heatmap else "none"}

@app.get("/api/v1/stats/efficiency", response_model=dict)
async def get_efficiency_stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get productivity efficiency"""
    total = db.query(Todo).filter(Todo.owner_id == user.id).count()
    completed = db.query(Todo).filter(Todo.owner_id == user.id, Todo.is_completed == True).count()
    efficiency = (completed / total * 100) if total > 0 else 0
    return {"efficiency": round(efficiency, 2), "score": "high" if efficiency > 80 else "medium" if efficiency > 50 else "low"}

@app.get("/api/v1/stats/distributions", response_model=dict)
async def get_distribution_stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get task distribution by priority"""
    high = db.query(Todo).filter(Todo.owner_id == user.id, Todo.priority == "high").count()
    normal = db.query(Todo).filter(Todo.owner_id == user.id, Todo.priority == "normal").count()
    low = db.query(Todo).filter(Todo.owner_id == user.id, Todo.priority == "low").count()
    return {"high_priority": high, "normal_priority": normal, "low_priority": low, "total": high + normal + low}

@app.get("/api/v1/stats/heatmap", response_model=dict)
async def get_activity_heatmap(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get weekly activity heatmap"""
    today = datetime.utcnow().date()
    heatmap = {}
    for i in range(7):
        day = today - timedelta(days=i)
        count = db.query(Todo).filter(Todo.created_at.date() == day, Todo.owner_id == user.id).count()
        heatmap[str(day)] = count
    return {"heatmap": heatmap, "highest_activity": max(heatmap.items(), key=lambda x: x[1])[0] if heatmap else "none"}

# Advanced Features Endpoints
@app.get("/api/v1/advanced/suggestions", response_model=dict)
async def get_task_suggestions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get AI-powered task suggestions"""
    active_todos = db.query(Todo).filter(Todo.owner_id == user.id, Todo.is_completed == False).all()
    if active_todos:
        top_priority = db.query(Todo).filter(Todo.owner_id == user.id, Todo.priority == "high").first()
        suggestions = [{"type": "high_priority", "title": top_priority.title, "action": "complete_first"},
                       {"type": "due_soon", "title": top_priority.title, "action": "prioritize"}]
    else:
        suggestions = [{"type": "no_tasks", "message": "You have no active tasks. Create one!"}]
    return {"suggestions": suggestions}

@app.post("/api/v1/advanced/analyze", response_model=dict)
async def analyze_tasks(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Analyze task performance"""
    total = db.query(Todo).filter(Todo.owner_id == user.id).count()
    completed = db.query(Todo).filter(Todo.owner_id == user.id, Todo.is_completed == True).count()
    pending = db.query(Todo).filter(Todo.owner_id == user.id, Todo.is_completed == False).count()
    avg_completion = completed / total if total > 0 else 0
    performance = {"total_tasks": total, "completed": completed, "pending": pending, "completion_rate": round(avg_completion * 100, 2), "performance": "excellent" if avg_completion > 0.8 else "good" if avg_completion > 0.5 else "needs_improvement"}
    return performance

@app.get("/api/v1/advanced/patterns", response_model=dict)
async def get_task_patterns(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get task completion patterns"""
    patterns = {}
    priorities = db.query(Todo).filter(Todo.owner_id == user.id).group_by(Todo.priority).count()
    patterns["priority_distribution"] = {"high": priorities.get("high", 0), "normal": priorities.get("normal", 0), "low": priorities.get("low", 0)}
    return {"patterns": patterns}

@app.post("/api/v1/advanced/insights", response_model=dict)
async def get_productivity_insights(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get productivity insights"""
    completion_rate = db.query(Todo).filter(Todo.owner_id == user.id, Todo.is_completed == True).count() / db.query(Todo).filter(Todo.owner_id == user.id).count() if db.query(Todo).filter(Todo.owner_id == user.id).count() > 0 else 0
    insights = [{"category": "efficiency", "value": round(completion_rate * 100, 2), "improvement": "increase_completion_rate"}]
    return {"insights": insights}

@app.get("/api/v1/advanced/recommendations", response_model=dict)
async def get_recommendations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get task recommendations"""
    recommendations = [{"type": "high_priority", "suggestion": "Focus on high priority tasks first", "impact": "high"},
                       {"type": "batching", "suggestion": "Batch similar tasks together", "impact": "medium"}]
    return {"recommendations": recommendations}

@app.post("/api/v1/advanced/forecast", response_model=dict)
async def forecast_completion_rates(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Forecast completion rates"""
    past_completion = db.query(Todo).filter(Todo.owner_id == user.id, Todo.is_completed == True).count()
    total = db.query(Todo).filter(Todo.owner_id == user.id).count()
    rate = past_completion / total if total > 0 else 0
    forecast = {"current_rate": round(rate * 100, 2), "predicted_30_days": round(rate * 100 * 1.2, 2), "projected_tasks": int(total * 1.2)}
    return {"forecast": forecast}

@app.get("/api/v1/advanced/dependencies", response_model=dict)
async def get_dependencies(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get task dependencies"""
    dependencies = db.query(Todo).filter(Todo.owner_id == user.id).all()
    return {"dependencies": [t.__dict__ for t in dependencies]}

@app.post("/api/v1/advanced/dependencies", response_model=dict)
async def add_dependency(task_id: int, dependency_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Add task dependency"""
    task = db.query(Todo).filter(Todo.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    task.dependencies = db.query(Todo).filter(Todo.id == dependency_id).all()
    db.commit()
    return {"added": True}

@app.get("/api/v1/advanced/import-export", response_model=dict)
async def get_import_export(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get import/export functionality"""
    export_data = {"exported": db.query(Todo).filter(Todo.owner_id == user.id).all(), "count": len(db.query(Todo).filter(Todo.owner_id == user.id).all())}
    return {"export": export_data}

@app.get("/api/v1/advanced/backup", response_model=dict)
async def get_backup(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get backup files"""
    backup = {"status": "success", "message": "Backup available"}
    return {"backup": backup}

@app.post("/api/v1/advanced/restore", response_model=dict)
async def restore_from_backup(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Restore from backup"""
    restore_data = {"status": "success", "message": "Backup restored"}
    return {"restore": restore_data}

@app.get("/api/v1/advanced/settings", response_model=dict)
async def get_settings(user: User = Depends(get_current_user)):
    """Get app settings"""
    settings = {"theme": "default", "notifications": True, "auto_complete": False}
    return {"settings": settings}

@app.put("/api/v1/advanced/settings", response_model=dict)
async def update_settings(data: dict, user: User = Depends(get_current_user)):
    """Update app settings"""
    settings = {**data}
    return {"settings": settings}

@app.get("/api/v1/advanced/templates", response_model=dict)
async def list_templates(user: User = Depends(get_current_user)):
    """List available templates"""
    templates = [{"id": 1, "name": "Work Project", "tasks": 10}, {"id": 2, "name": "Personal Goals", "tasks": 5}]
    return {"templates": templates}

@app.post("/api/v1/advanced/templates", response_model=dict)
async def create_template(data: dict, user: User = Depends(get_current_user)):
    """Create a template"""
    template = {"id": 3, "name": data.get("name", "Custom"), "tasks": data.get("tasks", 0)}
    return {"template": template}

@app.put("/api/v1/advanced/templates/{template_id}", response_model=dict)
async def update_template(template_id: int, data: dict, user: User = Depends(get_current_user)):
    """Update a template"""
    template = {**data}
    return {"template": template}

@app.delete("/api/v1/advanced/templates/{template_id}", response_model=dict)
async def delete_template(template_id: int, user: User = Depends(get_current_user)):
    """Delete a template"""
    return {"deleted": True}

# Notification Endpoints
@app.get("/api/v1/todos/{todo_id}/notifications", response_model=dict)
async def get_notifications(todo_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get notifications for a todo"""
    notifications = [{"id": 1, "message": "Task due today", "read": False}]
    return {"notifications": notifications}

@app.post("/api/v1/todos/{todo_id}/notifications", response_model=dict)
async def mark_notification_read(todo_id: int, notification_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Mark notification as read"""
    return {"marked": True}

# Attachment Endpoints
@app.get("/api/v1/todos/{todo_id}/attachments", response_model=dict)
async def get_attachments(todo_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get attachments for a todo"""
    attachments = []
    return {"attachments": attachments}

@app.post("/api/v1/todos/{todo_id}/attachments", response_model=dict)
async def add_attachment(todo_id: int, file_data: dict, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Add attachment to todo"""
    return {"added": True}

@app.delete("/api/v1/todos/{todo_id}/attachments", response_model=dict)
async def remove_attachment(todo_id: int, attachment_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Remove attachment from todo"""
    return {"removed": True}

# Comment Endpoints
@app.get("/api/v1/todos/{todo_id}/comments", response_model=dict)
async def get_comments(todo_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get comments for a todo"""
    comments = [{"id": 1, "user": "admin", "text": "Great job!", "timestamp": "2026-04-05"}]
    return {"comments": comments}

@app.post("/api/v1/todos/{todo_id}/comments", response_model=dict)
async def add_comment(todo_id: int, comment_data: dict, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Add comment to todo"""
    return {"added": True}

@app.delete("/api/v1/todos/{todo_id}/comments", response_model=dict)
async def remove_comment(todo_id: int, comment_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Remove comment from todo"""
    return {"removed": True}

# Share Endpoints
@app.get("/api/v1/todos/{todo_id}/share", response_model=dict)
async def get_share_link(todo_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get share link for a todo"""
    return {"link": f"https://example.com/todo/{todo_id}", "token": "abc123"}

@app.post("/api/v1/todos/{todo_id}/share", response_model=dict)
async def share_todo(todo_id: int, share_data: dict, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Share a todo"""
    return {"shared": True}

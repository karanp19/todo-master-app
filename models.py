from sqlalchemy import Column, String, Integer, DateTime, Text, Float, ForeignKey, Table
from sqlalchemy.orm import declarative_base, relationship
from datetime import datetime
from typing import List
import os

Base = declarative_base()

# Association table for task tags
task_tag_table = Table(
    'task_tags',
    Base.metadata,
    Column('task_id', Integer, ForeignKey('tasks.id'), primary_key=True),
    Column('tag_id', Integer, ForeignKey('tags.id'), primary_key=True)
)

class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    is_active = Column(Integer, default=True)
    is_admin = Column(Integer, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    tasks = relationship('Task', back_populates='owner')
    tasks_with_tags = relationship('TaskTag', back_populates='task')
    
    def __repr__(self):
        return f'<User {self.email}>'

class Todo(Base):
    __tablename__ = 'tasks'
    id = Column(Integer, primary_key=True)
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    is_completed = Column(Integer, default=False)
    priority = Column(String(20), default='normal')  # normal, high, low
    due_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    owner_id = Column(Integer, ForeignKey('users.id'))
    
    owner = relationship('User', back_populates='tasks')
    tags = relationship('TaskTag', secondary=task_tag_table, back_populates='tag', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Todo {self.id}: {self.title}>'

class TaskTag(Base):
    __tablename__ = 'task_tags'
    id = Column(Integer, primary_key=True)
    task_id = Column(Integer, ForeignKey('tasks.id'), nullable=False)
    tag_id = Column(Integer, ForeignKey('tags.id'), nullable=False)
    
    task = relationship('Todo', back_populates='tags')
    tag = relationship('Tag')
    
    __table_args__ = (
        {
            'opposite_name': 'task'
        },
    )

class Tag(Base):
    __tablename__ = 'tags'
    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    task_tags = relationship('TaskTag', back_populates='tag', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Tag {self.name}>'

class RefreshToken(Base):
    __tablename__ = 'refresh_tokens'
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    token = Column(String(255), unique=True, nullable=False, index=True)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship('User', back_populates='refresh_tokens')

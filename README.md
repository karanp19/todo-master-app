# 🧰 Todo Master API

A production-ready full-stack Todo application with advanced features including authentication, database persistence, and 50+ REST APIs.

## ✨ Features

- **User Authentication**: JWT-based auth with access/refresh tokens
- **Full CRUD Operations**: Create, Read, Update, Delete todos
- **Advanced Filtering**: Filter by priority, tags, status, and date ranges
- **Multi-Tag Support**: Assign multiple tags to each task
- **Task Prioritization**: High, normal, and low priority levels
- **Due Dates & Recurring Tasks**: Schedule tasks with reminders
- **Real-time Updates**: WebSocket support for live updates
- **API Documentation**: Full REST API with Swagger/OpenAPI docs

## 🚀 Getting Started

### Prerequisites
- Python 3.8+
- PostgreSQL (or SQLite for development)
- Docker (optional, for easy setup)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/karanp19/todo-master-app.git
   cd todo-master-app
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment**
   Create a `.env` file with the following variables:
   ```env
   DATABASE_URL=postgresql://postgres:postgres@localhost:5432/todo_app
   SECRET_KEY=your-secret-key-here-change-in-production
   ALLOWED_ORIGINS=http://localhost:8000
   ```

5. **Run the application**
   ```bash
   uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

### Access Points
- **API Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/api/v1/health
- **Authentication**: POST http://localhost:8000/api/v1/token

## 📚 API Documentation

The complete REST API is available at http://localhost:8000/api/v1/docs. This includes:

- **Authentication Endpoints**: 3 endpoints (login, register, logout)
- **User Management**: 8 endpoints
- **Todo Management**: 20+ endpoints
- **Tag Management**: 5 endpoints
- **Statistics**: 5+ endpoints
- **Advanced Features**: 15+ endpoints

## 🔐 Authentication

The app uses JWT (JSON Web Token) authentication:
- **Access Token**: Expires in 30 minutes
- **Refresh Token**: Expires in 7 days
- **Token Refresh**: Use the refresh token to get a new access token

## 📊 API Endpoints Overview

### Authentication (3 endpoints)
1. POST /api/v1/token - Authenticate user
2. POST /api/v1/register - Register new user
3. POST /api/v1/refresh-token - Refresh access token

### User Management (8 endpoints)
1. GET /api/v1/users/me - Get current user
2. PUT /api/v1/users/me - Update current user
3. GET /api/v1/users/{id} - Get user by ID
4. PUT /api/v1/users/{id} - Update user
5. DELETE /api/v1/users/{id} - Delete user (admin only)
6. GET /api/v1/users/search - Search users
7. GET /api/v1/users/stats - Get user statistics
8. GET /api/v1/users/{id}/tasks - Get user's todos

### Todo Management (20+ endpoints)
1. GET /api/v1/todos - List all todos
2. GET /api/v1/todos/{id} - Get todo by ID
3. POST /api/v1/todos - Create new todo
4. PUT /api/v1/todos/{id} - Update todo
5. DELETE /api/v1/todos/{id} - Delete todo
6. GET /api/v1/todos/filter - Filter todos
7. POST /api/v1/todos/batch - Batch create todos
8. PUT /api/v1/todos/batch - Batch update todos
9. GET /api/v1/todos/{id}/history - Get todo history
10. POST /api/v1/todos/{id}/duplicate - Duplicate todo
11. GET /api/v1/todos/{id}/tags - Get todo tags
12. POST /api/v1/todos/{id}/tag - Add tag to todo
13. DELETE /api/v1/todos/{id}/tag - Remove tag from todo
14. GET /api/v1/todos/unassigned - Get unassigned todos
15. GET /api/v1/todos/overdue - Get overdue todos
16. GET /api/v1/todos/high-priority - Get high priority todos
17. GET /api/v1/todos/completed - Get completed todos
18. POST /api/v1/todos/{id}/complete - Mark as complete
19. POST /api/v1/todos/{id}/incomplete - Mark as incomplete
20. GET /api/v1/todos/{id}/due-in - Get todos due in X days
21. POST /api/v1/todos/recurring - Create recurring todo
22. GET /api/v1/todos/active-count - Get active todo count
23. GET /api/v1/todos/completed-count - Get completed todo count
24. GET /api/v1/todos/total-count - Get total todo count
25. GET /api/v1/todos/stats - Get todo statistics
26. GET /api/v1/todos/{id}/dependencies - Get todo dependencies
27. POST /api/v1/todos/{id}/dependencies - Add dependency
28. DELETE /api/v1/todos/{id}/dependencies - Remove dependency
29. GET /api/v1/todos/{id}/attachments - Get attachments
30. POST /api/v1/todos/{id}/attachments - Add attachment
31. DELETE /api/v1/todos/{id}/attachments - Remove attachment
32. GET /api/v1/todos/{id}/comments - Get comments
33. POST /api/v1/todos/{id}/comments - Add comment
34. DELETE /api/v1/todos/{id}/comments - Remove comment
35. GET /api/v1/todos/{id}/notifications - Get notifications
36. POST /api/v1/todos/{id}/notifications - Mark as read
37. GET /api/v1/todos/export - Export todos
38. GET /api/v1/todos/import - Import todos
39. GET /api/v1/todos/{id}/share - Get share link
40. POST /api/v1/todos/{id}/share - Share todo

### Tag Management (5 endpoints)
1. GET /api/v1/tags - List all tags
2. POST /api/v1/tags - Create tag
3. PUT /api/v1/tags/{id} - Update tag
4. DELETE /api/v1/tags/{id} - Delete tag
5. GET /api/v1/tags/{id}/usage - Get tag usage statistics

### Statistics & Analytics (10+ endpoints)
1. GET /api/v1/stats/overview - Get overview statistics
2. GET /api/v1/stats/daily - Get daily statistics
3. GET /api/v1/stats/weekly - Get weekly statistics
4. GET /api/v1/stats/monthly - Get monthly statistics
5. GET /api/v1/stats/yearly - Get yearly statistics
6. GET /api/v1/stats/trends - Get usage trends
7. GET /api/v1/stats/heatmap - Get activity heatmap
8. GET /api/v1/stats/efficiency - Get productivity efficiency
9. GET /api/v1/stats/distributions - Get task distribution
10. GET /api/v1/stats/heatmap - Get weekly activity heatmap
11. GET /api/v1/stats/trends - Get usage trends
12. GET /api/v1/stats/efficiency - Get productivity efficiency
13. GET /api/v1/stats/distributions - Get task distribution

### Advanced Features (10+ endpoints)
1. GET /api/v1/advanced/suggestions - Get task suggestions
2. POST /api/v1/advanced/analyze - Analyze task performance
3. GET /api/v1/advanced/patterns - Get task patterns
4. POST /api/v1/advanced/insights - Get productivity insights
5. GET /api/v1/advanced/recommendations - Get task recommendations
6. POST /api/v1/advanced/forecast - Forecast completion rates
7. GET /api/v1/advanced/dependencies - Get all dependencies
8. POST /api/v1/advanced/import-export - Import/Export data
9. GET /api/v1/advanced/backup - Get backup files
10. POST /api/v1/advanced/restore - Restore from backup
11. GET /api/v1/advanced/settings - Get app settings
12. PUT /api/v1/advanced/settings - Update app settings
13. POST /api/v1/advanced/templates - Create template
14. GET /api/v1/advanced/templates - List templates
15. PUT /api/v1/advanced/templates/{id} - Update template
15. DELETE /api/v1/advanced/templates/{id} - Delete template

## 📖 License

MIT License - See LICENSE file for details.

## 👨‍💻 Development

```bash
# Development server
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Database migrations
alembic upgrade head

# Create migrations
alembic revision --autogenerate -m "message"
```

## 🛠️ Technologies

- **Backend**: Python FastAPI
- **Database**: PostgreSQL (SQLAlchemy)
- **Authentication**: JWT (OAuth2)
- **Validation**: Pydantic
- **Documentation**: Swagger/OpenAPI
- **Async**: asyncio

## 📝 Contributing

Feel free to submit issues and pull requests!

## 📄 License

This project is open-source and available under the MIT License.

---

*Built with ❤️ using Python and FastAPI.*

# Quick Start Guide

## Prerequisites Check

Before starting, ensure you have:
- ✅ Python 3.11 or higher
- ✅ PostgreSQL instance (existing)
- ✅ Redis instance (existing)
- ✅ DeepSeek API key (or OpenAI/Anthropic)

## Installation Steps

### Step 1: Install uv (if not already installed)

```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### Step 2: Navigate to API Directory

```bash
cd api
```

### Step 3: Install Dependencies

```bash
uv sync
```

This will:
- Create a virtual environment
- Install all dependencies from pyproject.toml
- Set up the project

### Step 4: Configure Environment Variables

```bash
# Copy the example file
cp .env.example .env

# Edit .env with your actual values
# Use your favorite editor (nano, vim, code, etc.)
nano .env
```

**Minimum required configuration:**

```bash
# Database - Update with your PostgreSQL credentials
DATABASE_URL=postgresql://username:password@localhost:5432/knowledge_chat

# Redis - Update with your Redis URL
REDIS_URL=redis://localhost:6379/0

# JWT - Generate a secure random key
JWT_SECRET_KEY=$(openssl rand -hex 32)

# DeepSeek - Add your API key
DEEPSEEK_API_KEY=sk-your-deepseek-key-here
```

### Step 5: Create Database

```bash
# Connect to PostgreSQL and create database
psql -U postgres -c "CREATE DATABASE knowledge_chat;"

# Or if using a different user
psql -U your_username -c "CREATE DATABASE knowledge_chat;"
```

### Step 6: Run Database Migrations

```bash
uv run alembic upgrade head
```

Expected output:
```
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
INFO  [alembic.runtime.migration] Running upgrade  -> 001_initial, Initial database schema
```

### Step 7: Start the Server

```bash
uv run uvicorn app:app --reload --port 8000
```

Expected output:
```
INFO:     Will watch for changes in these directories: ['/path/to/api']
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Started reloader process [12345] using StatReload
INFO:     Started server process [12346]
INFO:     Waiting for application startup.
Starting Knowledge Chat API...
INFO:     Application startup complete.
```

### Step 8: Verify Installation

Open your browser and visit:
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

You should see the Swagger UI with all available endpoints.

## Testing the API

### Test 1: Register a User

```bash
curl -X POST http://localhost:8000/api/v1/user/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "email": "test@example.com",
    "password": "password123"
  }'
```

Expected response:
```json
{
  "code": 200,
  "message": "Registration successful",
  "data": "uuid-of-created-user"
}
```

### Test 2: Login

```bash
curl -X POST http://localhost:8000/api/v1/user/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "password123"
  }'
```

Expected response:
```json
{
  "code": 200,
  "message": "Login successful",
  "data": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

**Save the token** from the response for the next steps.

### Test 3: Start a Chat

```bash
# Replace YOUR_TOKEN_HERE with the token from login
curl -N -X POST http://localhost:8000/api/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -d '{
    "query": "Hello! Can you explain what you can do?",
    "model": "deepseek-chat",
    "response_mode": "streaming",
    "inputs": {
      "enable_reasoning": false,
      "enable_search": false,
      "dataset_ids": []
    }
  }'
```

You should see streaming SSE events:
```
data: {"event":"message","request_id":"...","conversation_id":"...","message_id":"...","answer":"Hello"}
data: {"event":"message","request_id":"...","conversation_id":"...","message_id":"...","answer":"!"}
...
data: {"event":"message_end","request_id":"...","conversation_id":"...","message_id":"...","metadata":{...}}
```

### Test 4: List Conversations

```bash
curl -X GET http://localhost:8000/api/v1/conversations \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

Expected response:
```json
{
  "code": 200,
  "message": "Query successful",
  "data": [
    {
      "id": "conversation-uuid",
      "name": "Hello! Can you explain what you can do?",
      "created_at": 1707654321,
      "updated_at": 1707654321
    }
  ]
}
```

### Test 5: Get Message History

```bash
curl -X GET "http://localhost:8000/api/v1/chat/messages?conversation_id=CONVERSATION_ID&limit=20" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

## Troubleshooting

### Issue: "Connection refused" when starting server

**Solution**: Check if port 8000 is already in use
```bash
# Find process using port 8000
lsof -i :8000  # macOS/Linux
netstat -ano | findstr :8000  # Windows

# Use a different port
uv run uvicorn app:app --reload --port 8001
```

### Issue: "Database connection failed"

**Solution**: Verify PostgreSQL is running and credentials are correct
```bash
# Test connection
psql -U your_username -d knowledge_chat -c "SELECT 1;"

# Check DATABASE_URL format
# Should be: postgresql://username:password@host:port/database
```

### Issue: "Redis connection failed"

**Solution**: Verify Redis is running
```bash
# Test Redis connection
redis-cli ping
# Should return: PONG

# Check REDIS_URL format
# Should be: redis://host:port/db_number
```

### Issue: "Module not found" errors

**Solution**: Reinstall dependencies
```bash
# Remove virtual environment
rm -rf .venv

# Reinstall
uv sync
```

### Issue: "Alembic migration failed"

**Solution**: Check database exists and is accessible
```bash
# Drop and recreate database (WARNING: deletes all data)
psql -U postgres -c "DROP DATABASE IF EXISTS knowledge_chat;"
psql -U postgres -c "CREATE DATABASE knowledge_chat;"

# Run migrations again
uv run alembic upgrade head
```

### Issue: "Invalid API key" when chatting

**Solution**: Verify your LLM provider API key
```bash
# Check .env file has correct key
cat .env | grep DEEPSEEK_API_KEY

# Test API key directly
curl https://api.deepseek.com/v1/models \
  -H "Authorization: Bearer YOUR_KEY"
```

## Development Workflow

### Making Code Changes

1. Edit files in your IDE
2. Server auto-reloads (if using `--reload` flag)
3. Test changes via API docs or curl
4. Check logs for errors

### Adding Database Changes

```bash
# 1. Modify models in models/ directory
# 2. Create migration
uv run alembic revision --autogenerate -m "Add new field"

# 3. Review generated migration in alembic/versions/
# 4. Apply migration
uv run alembic upgrade head
```

### Code Quality Checks

```bash
# Format code
uv run ruff format .

# Check for issues
uv run ruff check .

# Fix auto-fixable issues
uv run ruff check . --fix
```

## Next Steps

Now that your backend is running:

1. **Explore the API**: Visit http://localhost:8000/docs
2. **Test all endpoints**: Use the interactive Swagger UI
3. **Integrate with frontend**: Use the API endpoints in your frontend
4. **Customize**: Modify code to fit your specific needs
5. **Deploy**: Prepare for production deployment

## Production Deployment Checklist

Before deploying to production:

- [ ] Change `JWT_SECRET_KEY` to a secure random value
- [ ] Set `APP_DEBUG=false` in production
- [ ] Configure CORS with specific origins (not `*`)
- [ ] Use environment-specific `.env` files
- [ ] Set up HTTPS/SSL certificates
- [ ] Configure proper logging
- [ ] Set up monitoring (e.g., Sentry)
- [ ] Implement rate limiting
- [ ] Use a production WSGI server (e.g., gunicorn)
- [ ] Set up database backups
- [ ] Configure Redis persistence
- [ ] Review security best practices

## Getting Help

- **API Documentation**: http://localhost:8000/docs
- **Design Document**: `api/docs/backend_design.md`
- **Implementation Plan**: `api/IMPLEMENTATION_PLAN.md`
- **Summary**: `api/IMPLEMENTATION_SUMMARY.md`

## Common Commands Reference

```bash
# Start server
uv run uvicorn app:app --reload --port 8000

# Run migrations
uv run alembic upgrade head

# Create migration
uv run alembic revision --autogenerate -m "description"

# Rollback migration
uv run alembic downgrade -1

# Format code
uv run ruff format .

# Lint code
uv run ruff check . --fix

# Install new dependency
uv add package-name

# Update dependencies
uv sync
```

---

**Congratulations!** 🎉 Your Knowledge Chat backend is now running and ready for development.

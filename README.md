# Attendance Management System

A web-based internal HR tool for managing military attendance tracking.

## Tech Stack

- **Backend:** Flask 3.1, SQLAlchemy 2.0, Alembic
- **Frontend:** HTML5, Tailwind CSS, Alpine.js, Jinja2
- **Database:** PostgreSQL
- **Deployment:** Render / Docker

## Prerequisites

- Python 3.11+
- PostgreSQL 14+
- pip / venv

## Quick Start

```bash
# 1. Clone and enter the project
git clone <repo> && cd ams

# 2. Create virtual environment
python -m venv venv

#   Windows:
source venv/Scripts/activate
#   macOS / Linux:
# source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env with your DATABASE_URL and SECRET_KEY

# 5. Create database
createdb attendance_management_system

# 6. Run migrations
flask db upgrade

# 7. Seed admin account
flask seed-admin

# 8. Start development server
flask run
```

## Docker Deployment

```bash
docker build -t ams .
docker run -p 5000:5000 \
  -e DATABASE_URL=postgresql://user:pass@host:5432/attendance_management_system \
  -e SECRET_KEY=your-secret-key \
  -e FLASK_ENV=production \
  ams
```

Or use docker-compose:

```yaml
version: "3"
services:
  app:
    build: .
    ports:
      - "5000:5000"
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/attendance_management_system
      - SECRET_KEY=your-secret-key
      - FLASK_ENV=production
    depends_on:
      - db
  db:
    image: postgres:16
    environment:
      POSTGRES_DB: attendance_management_system
      POSTGRES_USER: user
      POSTGRES_PASSWORD: pass
```

## Project Structure

See `SYSTEM_ARCHITECTURE.md` for the complete architecture documentation.

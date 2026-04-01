# StudyPlanner SaaS

Application SaaS de génération d'emploi du temps d'étude personnalisé.

## Architecture

- **Backend**: Python FastAPI + SQLite (dev) / PostgreSQL (prod)
- **Frontend**: React.js + Vite
- **Auth**: JWT + OAuth2 (Google, Microsoft)
- **PDF Extraction**: pdfplumber
- **Containerization**: Docker + Docker Compose

## Quick Start

### Development (Local - SQLite)

**Terminal 1 - Backend:**
```bash
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm install
npm run dev
```

Then open: **http://localhost:5173**

### Production (Docker - PostgreSQL)

```bash
# Configure .env with PostgreSQL credentials
docker-compose up --build
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register` | Inscription |
| POST | `/api/auth/login` | Connexion |
| POST | `/api/upload` | Upload PDF emploi du temps |
| GET/PUT | `/api/preferences` | Préférences utilisateur |
| POST | `/api/generate` | Génération planning |
| GET | `/api/export/{format}` | Export PDF/Excel |

## Environment Variables

### Development (SQLite)
```bash
cp .env.example .env
# Keep default SQLite URL or override with: sqlite:///./studyplanner.db
```

### Production (PostgreSQL)
```
DATABASE_URL=postgresql://user:pass@localhost:5432/studyplanner
SECRET_KEY=your-secure-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

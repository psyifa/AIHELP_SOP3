#!/bin/bash

# SOP Chatbot Setup Script
# Author: Claude AI Assistant
# Description: Setup script untuk membuat chatbot SOP dengan RAG system

set -e  # Exit on error

echo "=========================================="
echo "SOP Chatbot Setup Script"
echo "=========================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Project name
PROJECT_NAME="sop-chatbot"

# Check if project directory already exists
if [ -d "$PROJECT_NAME" ]; then
    echo -e "${YELLOW}Warning: Directory $PROJECT_NAME already exists!${NC}"
    read -p "Do you want to remove it and continue? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        rm -rf "$PROJECT_NAME"
        echo -e "${GREEN}✓ Removed existing directory${NC}"
    else
        echo "Setup cancelled."
        exit 1
    fi
fi

# Create main project directory
echo -e "${BLUE}Creating project structure...${NC}"
mkdir -p $PROJECT_NAME
cd $PROJECT_NAME

# Create backend directory structure
mkdir -p backend/{app,data,scripts,tests}
mkdir -p backend/app/{api,core,services,models,utils}
mkdir -p backend/app/api/v1/endpoints
mkdir -p backend/data/{raw,processed,embeddings}

# Create frontend directory structure
mkdir -p frontend/{public,src}
mkdir -p frontend/src/{components,services,pages,hooks,utils,styles}
mkdir -p frontend/src/components/{Chat,Common,Layout}

# Create config and docs directories
mkdir -p config
mkdir -p docs

echo -e "${GREEN}✓ Project structure created${NC}"

# Create backend files
echo -e "${BLUE}Creating backend configuration files...${NC}"

# Backend requirements.txt
cat > backend/requirements.txt << 'EOF'
# FastAPI and server
fastapi==0.109.0
uvicorn[standard]==0.27.0
python-multipart==0.0.6
pydantic==2.5.3
pydantic-settings==2.1.0

# LangChain and LLM
langchain==0.1.4
langchain-community==0.0.16
langchain-groq==0.0.1
groq==0.4.2

# Embeddings (Local, CPU-friendly)
sentence-transformers==2.3.1
torch==2.1.2
transformers==4.37.2

# Vector Store - Supabase
supabase==2.3.1
vecs==0.4.0

# Document Processing
python-docx==1.1.0
pypdf==4.0.1
openpyxl==3.1.2

# Utilities
python-dotenv==1.0.0
httpx==0.26.0
tenacity==8.2.3
tiktoken==0.5.2

# CORS
python-jose[cryptography]==3.3.0

# Logging and monitoring
loguru==0.7.2

# Testing
pytest==8.0.0
pytest-asyncio==0.23.3
httpx==0.26.0
EOF

# Backend .env.example
cat > backend/.env.example << 'EOF'
# Application
APP_NAME="SOP Chatbot"
APP_VERSION="1.0.0"
ENVIRONMENT="development"
DEBUG=True

# API
API_V1_PREFIX="/api/v1"
BACKEND_CORS_ORIGINS=["http://localhost:3000", "http://localhost:5173"]

# Groq API
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=mixtral-8x7b-32768

# Supabase
SUPABASE_URL=your_supabase_url_here
SUPABASE_KEY=your_supabase_anon_key_here
SUPABASE_SERVICE_KEY=your_supabase_service_key_here

# Embedding Model (Local)
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
EMBEDDING_DIMENSION=384
CHUNK_SIZE=500
CHUNK_OVERLAP=50

# Vector Store
VECTOR_STORE_COLLECTION=sop_documents
SIMILARITY_TOP_K=5
SIMILARITY_THRESHOLD=0.7

# LLM Settings
LLM_TEMPERATURE=0.1
LLM_MAX_TOKENS=1024
EOF

# Backend main.py
cat > backend/main.py << 'EOF'
import uvicorn
from app.core.config import settings

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level="info"
    )
EOF

# Backend app/main.py
cat > backend/app/main.py << 'EOF'
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.v1.router import api_router

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API router
app.include_router(api_router, prefix=settings.API_V1_PREFIX)

@app.get("/")
async def root():
    return {
        "message": "SOP Chatbot API",
        "version": settings.APP_VERSION,
        "docs": f"{settings.API_V1_PREFIX}/docs"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}
EOF

# Backend app/core/config.py
cat > backend/app/core/config.py << 'EOF'
from pydantic_settings import BaseSettings
from typing import List
import os

class Settings(BaseSettings):
    # Application
    APP_NAME: str = "SOP Chatbot"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    
    # API
    API_V1_PREFIX: str = "/api/v1"
    BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]
    
    # Groq
    GROQ_API_KEY: str
    GROQ_MODEL: str = "mixtral-8x7b-32768"
    
    # Supabase
    SUPABASE_URL: str
    SUPABASE_KEY: str
    SUPABASE_SERVICE_KEY: str = ""
    
    # Embeddings
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50
    
    # Vector Store
    VECTOR_STORE_COLLECTION: str = "sop_documents"
    SIMILARITY_TOP_K: int = 5
    SIMILARITY_THRESHOLD: float = 0.7
    
    # LLM
    LLM_TEMPERATURE: float = 0.1
    LLM_MAX_TOKENS: int = 1024
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
EOF

# Backend app/api/v1/router.py
cat > backend/app/api/v1/router.py << 'EOF'
from fastapi import APIRouter
from app.api.v1.endpoints import chat, documents

api_router = APIRouter()

api_router.include_router(chat.router, prefix="/chat", tags=["chat"])
api_router.include_router(documents.router, prefix="/documents", tags=["documents"])
EOF

echo -e "${GREEN}✓ Backend files created${NC}"

# Create frontend files
echo -e "${BLUE}Creating frontend configuration files...${NC}"

# Frontend package.json
cat > frontend/package.json << 'EOF'
{
  "name": "sop-chatbot-frontend",
  "version": "1.0.0",
  "description": "SOP Chatbot Frontend with React",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview",
    "lint": "eslint . --ext js,jsx"
  },
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "axios": "^1.6.5",
    "react-markdown": "^9.0.1",
    "lucide-react": "^0.309.0"
  },
  "devDependencies": {
    "@types/react": "^18.2.48",
    "@types/react-dom": "^18.2.18",
    "@vitejs/plugin-react": "^4.2.1",
    "vite": "^5.0.11",
    "eslint": "^8.56.0",
    "eslint-plugin-react": "^7.33.2",
    "eslint-plugin-react-hooks": "^4.6.0"
  }
}
EOF

# Frontend vite.config.js
cat > frontend/vite.config.js << 'EOF'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      }
    }
  }
})
EOF

# Frontend .env.example
cat > frontend/.env.example << 'EOF'
VITE_API_BASE_URL=http://localhost:8000
VITE_API_VERSION=v1
EOF

# Frontend index.html
cat > frontend/index.html << 'EOF'
<!DOCTYPE html>
<html lang="id">
  <head>
    <meta charset="UTF-8" />
    <link rel="icon" type="image/svg+xml" href="/vite.svg" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>SOP Chatbot - PT Semen Indonesia</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.jsx"></script>
  </body>
</html>
EOF

echo -e "${GREEN}✓ Frontend files created${NC}"

# Create documentation
echo -e "${BLUE}Creating documentation...${NC}"

# Main README.md
cat > README.md << 'EOF'
# SOP Chatbot - PT Semen Indonesia

Chatbot berbasis RAG (Retrieval Augmented Generation) untuk memudahkan akses informasi SOP perusahaan.

## 🏗️ Arsitektur

### Backend
- **Framework**: FastAPI
- **LLM Provider**: Groq (Mixtral-8x7b)
- **Embeddings**: Sentence-Transformers (local, CPU-friendly)
- **Vector Database**: Supabase (pgvector)
- **RAG Framework**: LangChain

### Frontend
- **Framework**: React 18 + Vite
- **UI Components**: Custom components
- **HTTP Client**: Axios
- **Markdown Rendering**: react-markdown

## 📁 Struktur Project

```
sop-chatbot/
├── backend/
│   ├── app/
│   │   ├── api/           # API endpoints
│   │   ├── core/          # Core configurations
│   │   ├── services/      # Business logic
│   │   ├── models/        # Pydantic models
│   │   └── utils/         # Utility functions
│   ├── data/
│   │   ├── raw/           # Original documents
│   │   ├── processed/     # Processed chunks
│   │   └── embeddings/    # Cached embeddings
│   ├── scripts/           # Helper scripts
│   └── tests/             # Unit tests
├── frontend/
│   ├── src/
│   │   ├── components/    # React components
│   │   ├── services/      # API services
│   │   ├── pages/         # Page components
│   │   └── utils/         # Utilities
│   └── public/            # Static files
└── docs/                  # Documentation

```

## 🚀 Getting Started

### Prerequisites
- Python 3.9+
- Node.js 18+
- Supabase account
- Groq API key

### 1. Setup Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Setup environment variables
cp .env.example .env
# Edit .env and add your API keys

# Run backend
python main.py
```

Backend akan berjalan di: http://localhost:8000

### 2. Setup Frontend

```bash
cd frontend

# Install dependencies
npm install

# Setup environment variables
cp .env.example .env

# Run development server
npm run dev
```

Frontend akan berjalan di: http://localhost:3000

## 📊 Setup Supabase

1. Buat project baru di [Supabase](https://supabase.com)
2. Enable pgvector extension:
   ```sql
   CREATE EXTENSION IF NOT EXISTS vector;
   ```
3. Buat table untuk vector store (akan dibuat otomatis oleh script)

## 📝 Cara Menggunakan

### 1. Upload Dokumen SOP
```bash
# Jalankan script untuk ekstraksi dan embedding dokumen
cd backend
python scripts/process_documents.py
```

### 2. Akses Chatbot
- Buka browser: http://localhost:3000
- Ketik pertanyaan tentang SOP
- Chatbot akan menjawab berdasarkan dokumen SOP yang telah diupload

## 🛠️ Development

### Backend API Docs
- Swagger UI: http://localhost:8000/api/v1/docs
- ReDoc: http://localhost:8000/api/v1/redoc

### Testing
```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

## 📦 Deployment

### Backend (Docker)
```bash
cd backend
docker build -t sop-chatbot-backend .
docker run -p 8000:8000 sop-chatbot-backend
```

### Frontend (Vercel/Netlify)
```bash
cd frontend
npm run build
# Deploy dist/ folder
```

## 🔧 Configuration

### Embedding Model Options (CPU-friendly)
- `all-MiniLM-L6-v2` (default) - 384 dimensions, fast
- `all-MiniLM-L12-v2` - 384 dimensions, more accurate
- `paraphrase-multilingual-MiniLM-L12-v2` - Better for Indonesian

### LLM Model Options (Groq)
- `mixtral-8x7b-32768` (default) - Balanced
- `llama2-70b-4096` - More accurate
- `gemma-7b-it` - Faster

## 📚 Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [LangChain Documentation](https://python.langchain.com/)
- [Groq API Documentation](https://console.groq.com/docs)
- [Supabase Documentation](https://supabase.com/docs)
- [React Documentation](https://react.dev/)

## 📄 License

MIT License

## 👥 Contributors

- Development Team - PT Semen Indonesia
EOF

# Create SETUP_GUIDE.md
cat > docs/SETUP_GUIDE.md << 'EOF'
# Setup Guide - SOP Chatbot

## 📋 Prerequisites Checklist

- [ ] Python 3.9+ installed
- [ ] Node.js 18+ installed
- [ ] Git installed
- [ ] Supabase account created
- [ ] Groq API key obtained

## 🔑 Obtaining API Keys

### Groq API Key
1. Visit https://console.groq.com/
2. Sign up / Login
3. Navigate to API Keys
4. Create new API key
5. Copy and save the key

### Supabase Setup
1. Visit https://supabase.com/
2. Create new project
3. Copy Project URL and Anon Key from Project Settings > API
4. Enable pgvector extension (SQL Editor):
   ```sql
   CREATE EXTENSION IF NOT EXISTS vector;
   ```

## 🚀 Step-by-Step Setup

### 1. Clone/Setup Project
```bash
# Run setup script
bash setup-sop-chatbot.sh

cd sop-chatbot
```

### 2. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Linux/Mac:
source venv/bin/activate
# On Windows:
# venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Setup environment variables
cp .env.example .env

# Edit .env file with your actual keys
nano .env  # or use any text editor
```

Required `.env` variables:
```env
GROQ_API_KEY=gsk_...
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=eyJ...
```

### 3. Process Documents

```bash
# Place your DOCX files in backend/data/raw/
cp /path/to/your/sop/*.docx backend/data/raw/

# Run document processing script
python scripts/process_documents.py
```

This will:
- Extract text from DOCX files
- Split into chunks
- Generate embeddings
- Upload to Supabase vector store

### 4. Start Backend Server

```bash
# Make sure you're in backend/ and venv is activated
python main.py
```

Backend should be running at: http://localhost:8000

Test API: http://localhost:8000/health

### 5. Frontend Setup

Open new terminal:

```bash
cd frontend

# Install dependencies
npm install

# Setup environment
cp .env.example .env

# Start development server
npm run dev
```

Frontend should be running at: http://localhost:3000

## ✅ Verification

### Test Backend API
```bash
curl http://localhost:8000/health
```

Expected response:
```json
{"status": "healthy"}
```

### Test Chat Endpoint
```bash
curl -X POST http://localhost:8000/api/v1/chat/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Apa itu kerja lembur?"}'
```

### Test Frontend
1. Open http://localhost:3000
2. You should see the chat interface
3. Type a question about SOP
4. Verify you get a response

## 🐛 Troubleshooting

### Backend Issues

**Issue**: `ModuleNotFoundError: No module named 'fastapi'`
```bash
# Make sure virtual environment is activated
source venv/bin/activate
pip install -r requirements.txt
```

**Issue**: `GROQ_API_KEY not found`
```bash
# Check .env file exists and has correct values
cat .env
```

**Issue**: `Connection to Supabase failed`
- Verify SUPABASE_URL and SUPABASE_KEY are correct
- Check internet connection
- Verify pgvector extension is enabled

### Frontend Issues

**Issue**: `Cannot connect to backend`
- Verify backend is running on port 8000
- Check VITE_API_BASE_URL in frontend/.env

**Issue**: `npm install fails`
```bash
# Clear cache and retry
npm cache clean --force
rm -rf node_modules package-lock.json
npm install
```

### Document Processing Issues

**Issue**: `No documents found`
```bash
# Check files are in correct location
ls backend/data/raw/
```

**Issue**: `Embedding generation too slow`
- Use smaller embedding model in .env:
  ```env
  EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
  ```

## 📊 Next Steps

1. ✅ Setup complete - Test the chatbot
2. 📁 Add more SOP documents
3. 🎨 Customize frontend UI
4. 🔒 Add authentication
5. 📈 Monitor usage and improve

## 🆘 Getting Help

- Check logs: `backend/logs/` and browser console
- Review API docs: http://localhost:8000/api/v1/docs
- Check configuration: Verify all .env variables

EOF

echo -e "${GREEN}✓ Documentation created${NC}"

# Create .gitignore
cat > .gitignore << 'EOF'
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
venv/
env/
ENV/
.venv

# Node
node_modules/
dist/
build/
.cache/
.vite/

# Environment files
.env
.env.local
.env.production

# IDE
.vscode/
.idea/
*.swp
*.swo
*.swn
.DS_Store

# Logs
*.log
logs/

# Data
backend/data/raw/*.docx
backend/data/raw/*.pdf
backend/data/processed/
backend/data/embeddings/

# Testing
.coverage
htmlcov/
.pytest_cache/

# Build
*.egg-info/
dist/
build/
EOF

# Create initial git repo
echo -e "${BLUE}Initializing git repository...${NC}"
git init
git add .
git commit -m "Initial commit: SOP Chatbot setup"
echo -e "${GREEN}✓ Git repository initialized${NC}"

# Final summary
echo ""
echo "=========================================="
echo -e "${GREEN}✅ Setup Complete!${NC}"
echo "=========================================="
echo ""
echo -e "${BLUE}Project Structure:${NC}"
echo "  📁 $PROJECT_NAME/"
echo "    ├── backend/        (FastAPI + LangChain)"
echo "    ├── frontend/       (React + Vite)"
echo "    ├── config/         (Configuration files)"
echo "    └── docs/           (Documentation)"
echo ""
echo -e "${BLUE}Next Steps:${NC}"
echo "  1. cd $PROJECT_NAME"
echo "  2. Read docs/SETUP_GUIDE.md for detailed setup"
echo "  3. Setup backend: cd backend && python -m venv venv"
echo "  4. Setup frontend: cd frontend && npm install"
echo "  5. Configure .env files with your API keys"
echo "  6. Place your DOCX files in backend/data/raw/"
echo "  7. Run document processing script"
echo "  8. Start backend and frontend servers"
echo ""
echo -e "${YELLOW}⚠️  Remember to:${NC}"
echo "  - Get your Groq API key from https://console.groq.com/"
echo "  - Setup Supabase project at https://supabase.com/"
echo "  - Enable pgvector extension in Supabase"
echo ""
echo -e "${GREEN}Happy coding! 🚀${NC}"
echo ""
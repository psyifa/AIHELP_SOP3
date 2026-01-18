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

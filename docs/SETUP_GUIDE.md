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


#!/bin/bash

# ===================================================================
# NUCLEAR OPTION - Rebuild Virtual Environment from Scratch
# ===================================================================

echo "=========================================="
echo "🔥 NUCLEAR OPTION - Complete Rebuild"
echo "=========================================="
echo ""

# Check if we're in backend directory
if [ ! -f "../frontend/package.json" ]; then
    echo "❌ Error: Run this from backend/ directory"
    exit 1
fi

# Deactivate venv if active
if [[ -n "$VIRTUAL_ENV" ]]; then
    echo "Deactivating current venv..."
    deactivate 2>/dev/null || true
fi

# Backup .env
echo "Step 1: Backup .env..."
if [ -f ".env" ]; then
    cp .env .env.backup
    echo "✓ Backed up to .env.backup"
else
    echo "⚠ No .env found (will create later)"
fi
echo ""

# Remove old venv
echo "Step 2: Removing old venv..."
rm -rf venv
echo "✓ Done"
echo ""

# Create fresh venv
echo "Step 3: Creating fresh venv..."
python3 -m venv venv
echo "✓ Done"
echo ""

# Activate venv
echo "Step 4: Activating venv..."
source venv/bin/activate
echo "✓ Done"
echo ""

# Upgrade pip
echo "Step 5: Upgrading pip..."
pip install --upgrade pip setuptools wheel
echo "✓ Done"
echo ""

# Install dependencies in specific order
echo "Step 6: Installing dependencies..."
echo ""

echo "  → Core dependencies..."
pip install --no-cache-dir \
    certifi \
    idna \
    sniffio \
    anyio \
    typing-extensions

echo "  → HTTP stack (CRITICAL ORDER)..."
pip install --no-cache-dir h11==0.14.0
pip install --no-cache-dir httpcore==1.0.9
pip install --no-cache-dir httpx==0.25.2

echo "  → Supabase stack..."
pip install --no-cache-dir gotrue==2.3.3
pip install --no-cache-dir postgrest==0.13.2
pip install --no-cache-dir storage3==0.7.4
pip install --no-cache-dir realtime==1.0.5
pip install --no-cache-dir supafunc==0.3.3

echo "  → Supabase client (no deps)..."
pip install --no-cache-dir --no-deps supabase==2.3.4

echo "  → FastAPI stack..."
pip install --no-cache-dir \
    fastapi==0.108.0 \
    uvicorn[standard]==0.25.0 \
    python-multipart==0.0.6 \
    pydantic==2.5.3 \
    pydantic-settings==2.1.0

echo "  → Groq..."
pip install --no-cache-dir groq==0.4.2

echo "  → Embeddings (this may take a while)..."
pip install --no-cache-dir \
    numpy==1.24.3 \
    torch==2.1.2 \
    transformers==4.37.2 \
    sentence-transformers==2.3.1

echo "  → Document processing..."
pip install --no-cache-dir \
    python-docx==1.1.0 \
    openpyxl==3.1.2

echo "  → Utilities..."
pip install --no-cache-dir \
    python-dotenv==1.0.0 \
    loguru==0.7.2 \
    tenacity==8.2.3

echo ""
echo "✓ All dependencies installed"
echo ""

# Restore .env
if [ -f ".env.backup" ]; then
    echo "Step 7: Restoring .env..."
    cp .env.backup .env
    echo "✓ Done"
    echo ""
fi

# Verify installation
echo "Step 8: Verifying installation..."
python3 << 'PYEOF'
import sys

def check_import(package, display_name=None):
    display = display_name or package
    try:
        mod = __import__(package)
        version = getattr(mod, '__version__', 'OK')
        print(f"  ✓ {display}: {version}")
        return True
    except Exception as e:
        print(f"  ✗ {display}: {e}")
        return False

print("\nChecking imports:")
all_ok = True
all_ok &= check_import('httpx')
all_ok &= check_import('supabase')
all_ok &= check_import('fastapi')
all_ok &= check_import('groq')
all_ok &= check_import('sentence_transformers', 'sentence-transformers')
all_ok &= check_import('docx', 'python-docx')
all_ok &= check_import('loguru')
all_ok &= check_import('dotenv', 'python-dotenv')

print()
if all_ok:
    print("✅ All critical packages OK!")
    sys.exit(0)
else:
    print("⚠ Some packages failed to import")
    sys.exit(1)
PYEOF

if [ $? -eq 0 ]; then
    echo ""
    echo "=========================================="
    echo "✅ REBUILD COMPLETE!"
    echo "=========================================="
    echo ""
    echo "Virtual environment is ready."
    echo ""
    echo "Next steps:"
    echo "  1. Make sure you're in backend/ directory"
    echo "  2. Activate venv: source venv/bin/activate"
    echo "  3. Test: python scripts/test_supabase_connection.py"
    echo ""
else
    echo ""
    echo "=========================================="
    echo "⚠ Build completed with warnings"
    echo "=========================================="
    echo ""
    echo "Try running test anyway:"
    echo "  source venv/bin/activate"
    echo "  python scripts/test_supabase_connection.py"
    echo ""
fi
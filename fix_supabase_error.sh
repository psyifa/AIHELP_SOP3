#!/bin/bash

# ===================================================================
# Fix Supabase Connection Error
# Error: Client.__init__() got an unexpected keyword argument 'proxy'
# ===================================================================

echo "=========================================="
echo "Fixing Supabase Connection Error"
echo "=========================================="
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if in virtual environment
if [[ -z "$VIRTUAL_ENV" ]]; then
    echo -e "${RED}Error: Virtual environment not activated!${NC}"
    echo ""
    echo "Please activate your virtual environment first:"
    echo "  source venv/bin/activate  # Linux/Mac"
    echo "  venv\\Scripts\\activate    # Windows"
    exit 1
fi

echo -e "${GREEN}✓ Virtual environment detected${NC}"
echo ""

# Step 1: Uninstall problematic packages
echo "Step 1: Uninstalling conflicting packages..."
pip uninstall -y supabase httpx gotrue postgrest storage3 realtime 2>/dev/null
echo -e "${GREEN}✓ Done${NC}"
echo ""

# Step 2: Clear pip cache
echo "Step 2: Clearing pip cache..."
pip cache purge
echo -e "${GREEN}✓ Done${NC}"
echo ""

# Step 3: Install httpx first (specific version)
echo "Step 3: Installing httpx 0.25.2..."
pip install httpx==0.25.2
echo -e "${GREEN}✓ Done${NC}"
echo ""

# Step 4: Install supabase with compatible version
echo "Step 4: Installing supabase 2.3.4..."
pip install supabase==2.3.4
echo -e "${GREEN}✓ Done${NC}"
echo ""

# Step 5: Verify installation
echo "Step 5: Verifying installation..."
python3 << 'PYEOF'
try:
    from supabase import create_client
    print("✓ Supabase imported successfully")
    
    import httpx
    print(f"✓ httpx version: {httpx.__version__}")
    
    print("\n✅ All checks passed!")
    
except Exception as e:
    print(f"❌ Error: {e}")
    exit(1)
PYEOF

if [ $? -eq 0 ]; then
    echo ""
    echo "=========================================="
    echo -e "${GREEN}✅ Fix Complete!${NC}"
    echo "=========================================="
    echo ""
    echo "You can now run:"
    echo "  python scripts/test_supabase_connection.py"
    echo "  python scripts/upload_to_supabase.py"
    echo ""
else
    echo ""
    echo "=========================================="
    echo -e "${RED}❌ Fix Failed${NC}"
    echo "=========================================="
    echo ""
    echo "Please try manual fix:"
    echo "  pip install --upgrade pip"
    echo "  pip install -r requirements.txt --force-reinstall"
    echo ""
fi
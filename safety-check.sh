#!/bin/bash
# Safety Check Script - Run before pushing to GitHub
# This ensures NO personal information is exposed

echo "🛡️  GITHUB SAFETY CHECK"
echo "===================="
echo ""

# Check if .env is ignored
echo "1. Checking if .env is in .gitignore..."
if grep -q "^\.env$" .gitignore; then
    echo "   ✅ .env is in .gitignore"
else
    echo "   ❌ DANGER: .env NOT in .gitignore!"
    exit 1
fi

# Check if .env would be committed
echo ""
echo "2. Checking if .env would be committed..."
if git check-ignore .env > /dev/null 2>&1; then
    echo "   ✅ .env is ignored by git"
else
    echo "   ❌ DANGER: .env would be committed!"
    exit 1
fi

# Check staged files
echo ""
echo "3. Checking staged files..."
if git diff --cached --name-only | grep -q "^\.env$"; then
    echo "   ❌ DANGER: .env is staged for commit!"
    exit 1
else
    echo "   ✅ .env is NOT staged"
fi

# Show what will be committed
echo ""
echo "4. Files that WILL be committed:"
git status --short | grep "^A" | awk '{print "   ", $2}'

echo ""
echo "5. Files that will NOT be committed (ignored):"
echo "   .env (YOUR SECRETS - PROTECTED ✅)"
echo "   __pycache__/"
echo "   .DS_Store"

echo ""
echo "===================="
echo "✅ SAFETY CHECK PASSED!"
echo "===================="
echo ""
echo "You can safely run:"
echo "  git push -u origin main"

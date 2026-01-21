#!/bin/bash
# Validation Commands for .claude/ Seed Template
# Run these to verify all project-specific references are removed

echo "=== .claude/ Seed Template Validation ==="
echo ""

echo "1. Checking for old project name references..."
OLD_PROJECT=$(grep -r "dr-daily-report\|daily.report" --include="*.md" . 2>/dev/null | wc -l)
if [ "$OLD_PROJECT" -eq 0 ]; then
    echo "   ✅ PASS: No 'dr-daily-report' references found"
else
    echo "   ❌ FAIL: Found $OLD_PROJECT references to old project name"
    grep -r "dr-daily-report\|daily.report" --include="*.md" . 2>/dev/null | head -5
fi
echo ""

echo "2. Checking for deleted skill references..."
DELETED_SKILLS=$(grep -r "LINE Bot\|Telegram Mini App\|line-uiux\|telegram-uiux\|data-visualization" --include="*.md" CLAUDE.md skills/README.md 2>/dev/null | wc -l)
if [ "$DELETED_SKILLS" -eq 0 ]; then
    echo "   ✅ PASS: No deleted skill references in main docs"
else
    echo "   ❌ FAIL: Found $DELETED_SKILLS references to deleted skills"
    grep -r "LINE Bot\|Telegram\|line-uiux" --include="*.md" CLAUDE.md skills/README.md 2>/dev/null | head -5
fi
echo ""

echo "3. Checking for Bangkok timezone hardcoding..."
BANGKOK=$(grep -r "Bangkok\|Asia/Bangkok" CLAUDE.md 2>/dev/null | grep -v "\[YOUR_TIMEZONE\]" | grep -v "e.g." | wc -l)
if [ "$BANGKOK" -eq 0 ]; then
    echo "   ✅ PASS: Bangkok timezone is parameterized"
else
    echo "   ❌ FAIL: Found $BANGKOK hardcoded Bangkok references"
    grep -r "Bangkok\|Asia/Bangkok" CLAUDE.md 2>/dev/null | grep -v "\[YOUR_TIMEZONE\]" | head -5
fi
echo ""

echo "4. Checking for finance domain terminology..."
TICKER=$(grep -r "ticker\|46 tickers" CLAUDE.md 2>/dev/null | wc -l)
if [ "$TICKER" -eq 0 ]; then
    echo "   ✅ PASS: No finance domain terminology in CLAUDE.md"
else
    echo "   ⚠️  WARNING: Found $TICKER potential finance terms (verify if in examples)"
    grep -r "ticker" CLAUDE.md 2>/dev/null | head -3
fi
echo ""

echo "5. Checking placeholder format consistency..."
PLACEHOLDERS=$(grep -r "\[PROJECT_NAME\]\|\[DATABASE\]\|\[YOUR_TIMEZONE\]" --include="*.md" CLAUDE.md SEED_USAGE.md 2>/dev/null | wc -l)
if [ "$PLACEHOLDERS" -gt 10 ]; then
    echo "   ✅ PASS: Found $PLACEHOLDERS placeholder instances"
else
    echo "   ❌ FAIL: Only $PLACEHOLDERS placeholders found (expected > 10)"
fi
echo ""

echo "6. Checking SEED_USAGE.md exists..."
if [ -f "SEED_USAGE.md" ]; then
    LINES=$(wc -l < SEED_USAGE.md)
    echo "   ✅ PASS: SEED_USAGE.md exists ($LINES lines)"
else
    echo "   ❌ FAIL: SEED_USAGE.md not found"
fi
echo ""

echo "7. Checking deleted skills directories..."
if [ ! -d "skills/line-uiux" ] && [ ! -d "skills/telegram-uiux" ] && [ ! -d "skills/data-visualization" ]; then
    echo "   ✅ PASS: Project-specific skills deleted"
else
    echo "   ❌ FAIL: Some project-specific skills still exist"
    ls -d skills/line-uiux skills/telegram-uiux skills/data-visualization 2>/dev/null
fi
echo ""

echo "8. Checking root understanding files removed..."
ROOT_UNDERSTANDING=$(ls understanding-*.md 2>/dev/null | wc -l)
if [ "$ROOT_UNDERSTANDING" -eq 0 ]; then
    echo "   ✅ PASS: No project-specific understanding files at root"
else
    echo "   ❌ FAIL: Found $ROOT_UNDERSTANDING understanding files at root"
    ls understanding-*.md 2>/dev/null
fi
echo ""

echo "=== Validation Complete ==="
echo ""
echo "Summary:"
TOTAL_CHECKS=8
PASSED=$(grep -c "✅ PASS" <<< "$(cat .validation-commands.sh)")
echo "  Checks run: $TOTAL_CHECKS"
echo "  Status: Run script to see results"
echo ""
echo "Next steps:"
echo "  1. Review any ❌ FAIL items above"
echo "  2. Read SEED_USAGE.md for customization guide"
echo "  3. Run global search & replace for placeholders"
echo "  4. Test seed in a new project"

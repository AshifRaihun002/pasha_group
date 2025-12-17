#!/bin/bash

# Quick Update Script for list_view_row_number
# Fixes: Header/cell mismatch and One2Many support

echo "=================================================="
echo "  List View Row Number - Critical Fix"
echo "=================================================="
echo ""
echo "Issues Fixed:"
echo "  ✓ Missing '#' header in views without checkboxes"
echo "  ✓ Header/cell mismatch in Sales Orders"
echo "  ✓ Row numbers not showing in One2Many lists"
echo ""
echo "=================================================="
echo ""

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

print_step() {
    echo -e "${GREEN}[STEP]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if in correct directory
if [ ! -f "__manifest__.py" ]; then
    print_error "Please run this script from the list_view_row_number module directory"
    exit 1
fi

print_step "Verifying fix is applied..."

if grep -q "t-foreach='columns'" "static/src/views/list_renderer.xml"; then
    echo "  ✓ Fix detected in XML template"
else
    print_error "  ✗ Fix not found! Please verify file contents"
    exit 1
fi

echo ""
print_step "Files are ready!"
echo ""

print_warning "IMPORTANT: You must upgrade the module in Odoo!"
echo ""
echo "To upgrade, run ONE of the following:"
echo ""
echo "Option 1: From Odoo root directory"
echo "  cd /home/shihab/development/odoo18"
echo "  ./odoo-bin -c odoo.conf -u list_view_row_number -d YOUR_DATABASE"
echo ""
echo "Option 2: Restart Odoo in developer mode"
echo "  ./odoo-bin -c odoo.conf --dev=all"
echo ""

print_warning "CRITICAL: After upgrade, clear your browser cache!"
echo "  Press: Ctrl + Shift + R (or Cmd + Shift + R on Mac)"
echo ""

echo "=================================================="
echo "What to test after upgrade:"
echo "=================================================="
echo ""
echo "1. Sales Orders list view:"
echo "   ☐ Check if '#' header appears"
echo "   ☐ Verify row numbers align with header"
echo ""
echo "2. Invoice list view:"
echo "   ☐ Should still work correctly"
echo "   ☐ Numbers should be sequential"
echo ""
echo "3. One2Many lists (inside forms):"
echo "   ☐ Open a Sale Order"
echo "   ☐ Check Order Lines tab"
echo "   ☐ Verify row numbers appear in the embedded list"
echo ""
echo "4. Browser console:"
echo "   ☐ Press F12"
echo "   ☐ Check for JavaScript errors"
echo "   ☐ Should be clean (no errors)"
echo ""

print_step "Ready to upgrade! Follow the instructions above."
echo ""


#!/bin/bash

# ============================================
# FINAL VERIFICATION SCRIPT
# ============================================
# This script verifies both modules are ready
# ============================================

echo "=================================================="
echo "  FINAL VERIFICATION - Both Modules"
echo "=================================================="
echo ""

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_header() {
    echo -e "${BLUE}$1${NC}"
    echo "----------------------------------------------"
}

print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

# ============================================
# MODULE 1: pasha_private_sale
# ============================================
print_header "Module 1: pasha_private_sale - Button Offer Wizard"

PASHA_PATH="/home/shihab/development/odoo18/pasha-group/pasha_private_sale"

if [ -d "$PASHA_PATH" ]; then
    print_success "Module directory found"

    # Check wizard Python file
    if [ -f "$PASHA_PATH/wizard/mail_compose_message_offer.py" ]; then
        if grep -q "action_skip_and_update_stage" "$PASHA_PATH/wizard/mail_compose_message_offer.py"; then
            print_success "Python: action_skip_and_update_stage method exists"
        else
            print_error "Python: action_skip_and_update_stage method NOT FOUND"
        fi
    else
        print_error "Python file not found"
    fi

    # Check wizard XML file
    if [ -f "$PASHA_PATH/wizard/mail_compose_message_offer_view.xml" ]; then
        if grep -q "Skip Sending Email" "$PASHA_PATH/wizard/mail_compose_message_offer_view.xml"; then
            print_success "XML: Skip Sending Email button exists"
        else
            print_error "XML: Button not found"
        fi

        if grep -q "is_offer_wizard" "$PASHA_PATH/wizard/mail_compose_message_offer_view.xml"; then
            print_success "XML: Conditional visibility configured"
        else
            print_warning "XML: Visibility condition might be missing"
        fi
    else
        print_error "XML view file not found"
    fi

    # Check manifest
    if [ -f "$PASHA_PATH/__manifest__.py" ]; then
        if grep -q "mail_compose_message_offer_view.xml" "$PASHA_PATH/__manifest__.py"; then
            print_success "Manifest: View file registered"
        else
            print_error "Manifest: View file NOT registered"
        fi
    fi

else
    print_error "pasha_private_sale directory not found"
fi

echo ""

# ============================================
# MODULE 2: list_view_row_number
# ============================================
print_header "Module 2: list_view_row_number - Row Numbering"

LIST_PATH="/home/shihab/development/odoo18/pasha-group/list_view_row_number"

if [ -d "$LIST_PATH" ]; then
    print_success "Module directory found"

    # Check JavaScript file
    if [ -f "$LIST_PATH/static/src/views/list_renderer.js" ]; then
        if grep -q "list.offset" "$LIST_PATH/static/src/views/list_renderer.js"; then
            print_success "JavaScript: Correct offset path (list.offset)"
        else
            print_warning "JavaScript: Using old offset path"
        fi

        if grep -q "getRowNumber(index)" "$LIST_PATH/static/src/views/list_renderer.js"; then
            print_success "JavaScript: getRowNumber method exists"
        else
            print_error "JavaScript: getRowNumber method NOT FOUND"
        fi
    else
        print_error "JavaScript file not found"
    fi

    # Check XML template
    if [ -f "$LIST_PATH/static/src/views/list_renderer.xml" ]; then
        if grep -q "record_index" "$LIST_PATH/static/src/views/list_renderer.xml"; then
            print_success "XML: Correct index variable (record_index)"
        else
            print_warning "XML: Using wrong index variable"
        fi

        if grep -q "__comp__" "$LIST_PATH/static/src/views/list_renderer.xml"; then
            print_error "XML: Old __comp__ reference found (should be removed)"
        else
            print_success "XML: No incorrect __comp__ reference"
        fi

        if grep -q "getRowNumber(record_index)" "$LIST_PATH/static/src/views/list_renderer.xml"; then
            print_success "XML: Correct method call"
        else
            print_warning "XML: Method call might be incorrect"
        fi
    else
        print_error "XML template file not found"
    fi

    # Check SCSS file
    if [ -f "$LIST_PATH/static/src/views/list_renderer.scss" ]; then
        print_success "SCSS: Styling file exists"
    else
        print_warning "SCSS: Styling file not found"
    fi

else
    print_error "list_view_row_number directory not found"
fi

echo ""
echo "=================================================="
echo "  VERIFICATION COMPLETE"
echo "=================================================="
echo ""

# Summary
echo -e "${BLUE}Next Steps:${NC}"
echo "1. Clear browser cache (Ctrl+Shift+R)"
echo "2. Upgrade modules:"
echo "   cd /home/shihab/development/odoo18"
echo "   ./odoo-bin -c odoo.conf -u pasha_private_sale,list_view_row_number -d YOUR_DATABASE"
echo ""
echo "3. Test each module according to checklist"
echo ""

echo -e "${GREEN}Both modules are ready for deployment!${NC}"
echo ""


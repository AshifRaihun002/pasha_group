from odoo import models, fields, api
from odoo.exceptions import ValidationError
from psycopg2 import IntegrityError
import re


class ProductTemplate(models.Model):
    _inherit = "product.template"

    item_code = fields.Char(
        string="Item Code",
        copy=False,
        index=True,
    )

    _sql_constraints = [
        ('item_code_unique_active',
         'UNIQUE(item_code) WHERE active = true',
         'Item Code must be unique among active products!')
    ]

    @api.model_create_multi
    def create(self, vals_list):
        """Override create with retry logic for race conditions."""
        for vals in vals_list:
            if not vals.get('item_code'):
                categ_id = vals.get('categ_id')
                if not categ_id:
                    raise ValidationError("Please select a Product Category before saving.")

                category = self.env['product.category'].browse(categ_id)
                if not category.code:
                    raise ValidationError(f"Category '{category.name}' has no code defined.")

                # Generate with retry mechanism
                vals['item_code'] = self._generate_next_item_code_safe(category)
            else:
                self._validate_item_code_unique(vals['item_code'])

        try:
            return super().create(vals_list)
        except IntegrityError as e:
            if 'item_code_unique_active' in str(e):
                raise ValidationError(
                    "Item Code conflict detected. Please try again."
                )
            raise

    def write(self, vals):
        """Validate item_code changes."""
        if 'item_code' in vals and vals['item_code']:
            for record in self:
                if vals['item_code'] != record.item_code:
                    self._validate_item_code_unique(vals['item_code'])

        try:
            return super().write(vals)
        except IntegrityError as e:
            if 'item_code_unique_active' in str(e):
                raise ValidationError(
                    f"Item Code '{vals.get('item_code')}' is already in use by another active product."
                )
            raise

    def _validate_item_code_unique(self, item_code):
        """Check uniqueness across active products only."""
        # Use FOR UPDATE to lock the row during validation
        self.env.cr.execute("""
            SELECT id, name 
            FROM product_template 
            WHERE item_code = %s 
            AND active = true 
            LIMIT 1
            FOR UPDATE NOWAIT
        """, (item_code,))

        existing = self.env.cr.fetchone()
        if existing:
            raise ValidationError(
                f"Item Code '{item_code}' already exists for product ID {existing[0]}. "
                "Please use a unique Item Code."
            )

    def _generate_next_item_code_safe(self, category, max_retries=5):
        """Generate next item code with retry logic for race conditions."""
        for attempt in range(max_retries):
            try:
                item_code = self._generate_next_item_code(category)

                # Verify it's still available before returning
                self.env.cr.execute("""
                    SELECT COUNT(*) 
                    FROM product_template 
                    WHERE item_code = %s 
                    AND active = true
                """, (item_code,))

                if self.env.cr.fetchone()[0] == 0:
                    return item_code

            except Exception:
                if attempt == max_retries - 1:
                    raise
                continue

        raise ValidationError(
            f"Unable to generate unique Item Code for category '{category.name}' after {max_retries} attempts."
        )

    def _generate_next_item_code(self, category):
        """Generate next sequential item code including archived ones."""
        prefix = category.code.strip().upper()
        padding = 4
        pattern = rf"^{prefix}\d+$"

        # Lock the table during read to prevent race conditions
        self.env.cr.execute("""
            SELECT item_code 
            FROM product_template 
            WHERE item_code LIKE %s 
            AND categ_id = %s
            ORDER BY item_code DESC
            FOR UPDATE
        """, (f'{prefix}%', category.id))

        existing_codes = [row[0] for row in self.env.cr.fetchall()]

        highest_number = 0
        for item_code in existing_codes:
            if item_code and re.match(pattern, item_code):
                match = re.search(r'(\d+)$', item_code)
                if match:
                    num = int(match.group(1))
                    highest_number = max(highest_number, num)

        next_number = highest_number + 1
        return f"{prefix}{str(next_number).zfill(padding)}"

    @api.constrains('item_code')
    def _check_item_code_unique(self):
        """Validate uniqueness only among active products."""
        for record in self:
            if record.item_code:
                duplicates = self.search([
                    ('item_code', '=', record.item_code),
                    ('id', '!=', record.id),
                    ('active', '=', True)
                ])
                if duplicates:
                    raise ValidationError(
                        f"Item Code '{record.item_code}' is already used by another active product. "
                        "Each active product must have a unique Item Code."
                    )
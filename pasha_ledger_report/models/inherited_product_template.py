from odoo import models, fields, api
from odoo.exceptions import ValidationError
import re

class ProductTemplate(models.Model):
    _inherit = "product.template"

    item_code = fields.Char(
        string="Item Code",
        copy=False,
        index=True,
    )
    @api.model_create_multi
    def create(self, vals_list):
        """Override create to handle both single dict and list of dicts."""
        for vals in vals_list:
            if not vals.get('item_code'):
                categ_id = vals.get('categ_id')
                if not categ_id:
                    raise ValidationError("Please select a Product Category before saving.")
                category = self.env['product.category'].browse(categ_id)
                if not category.code:
                    raise ValidationError(f"Category '{category.name}' has no code defined.")
                vals['item_code'] = self._generate_next_item_code(category)
            else:
                self._validate_item_code_unique(vals['item_code'])
        return super().create(vals_list)

    def write(self, vals):
        if 'item_code' in vals and vals['item_code']:
            for record in self:
                if vals['item_code'] != record.item_code:
                    self._validate_item_code_unique(vals['item_code'])
        return super().write(vals)

    def _validate_item_code_unique(self, item_code):
        """Check uniqueness across *active* products only."""
        existing = self.search([
            ('item_code', '=', item_code),
            ('active', '=', True)
        ], limit=1)
        if existing:
            raise ValidationError(
                f"Item Code '{item_code}' already exists for product '{existing.name}'. "
                "Please use a unique Item Code or archive the existing product first."
            )

    def _generate_next_item_code(self, category):
        """Generate next sequential item code including archived ones."""
        prefix = category.code.strip().upper()
        padding = 4
        pattern = rf"^{prefix}\d+$"

        existing_products = self.with_context(active_test=False).search([
            ('item_code', 'like', f'{prefix}%'),
            ('categ_id', '=', category.id)
        ], order='item_code desc')

        highest_number = 0
        for product in existing_products:
            if product.item_code and re.match(pattern, product.item_code):
                match = re.search(r'(\d+)$', product.item_code)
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
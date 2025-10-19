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

    _sql_constraints = [
        ('item_code_unique', 'unique(item_code)', 'Item Code must be unique!')
    ]

    @api.model
    def create(self, vals):

        if not vals.get('item_code'):
            vals['item_code'] = self._generate_next_item_code()
        else:
            self._validate_item_code_unique(vals['item_code'])
        return super(ProductTemplate, self).create(vals)

    def write(self, vals):
        if 'item_code' in vals and vals['item_code']:
            for record in self:
                if vals['item_code'] != record.item_code:
                    self._validate_item_code_unique(vals['item_code'])
        return super(ProductTemplate, self).write(vals)

    def _validate_item_code_unique(self, item_code):
        """Check if item code already exists (including archived products)"""
        existing = self.with_context(active_test=False).search([('item_code', '=', item_code)], limit=1)
        if existing:
            status = "(Archived)" if not existing.active else ""
            raise ValidationError(
                f"Item Code '{item_code}' already exists for product '{existing.name}' {status}. "
                "Please use a unique Item Code or unarchive the existing product."
            )

    def _generate_next_item_code(self):
        """Generate next item code considering both sequence and existing codes"""

        all_products = self.search([('item_code', '!=', False)], order='item_code desc')

        highest_number = 0
        prefix = 'PR'
        padding = 5

        for product in all_products:
            if product.item_code:
                match = re.search(r'(\D*)(\d+)', product.item_code)
                if match:
                    code_prefix = match.group(1)
                    code_number = int(match.group(2))

                    if code_prefix == prefix:
                        if code_number > highest_number:
                            highest_number = code_number
                            padding = len(match.group(2))

        # Get the sequence object to check current number
        sequence = self.env['ir.sequence'].search([
            ('code', '=', 'product.template.item.code')
        ], limit=1)

        if sequence:
            prefix = sequence.prefix or 'PR'
            padding = sequence.padding or 5
            current_seq_number = sequence.number_next or 1

            next_number = max(highest_number, current_seq_number)

            if next_number >= current_seq_number:
                sequence.write({'number_next': next_number + 1})
                next_number = next_number + 1
            else:
                return self.env['ir.sequence'].next_by_code('product.template.item.code')

            return f"{prefix}{str(next_number).zfill(padding)}"

        raise ValidationError(
            "Item Code sequence 'product.template.item.code' is not configured. "
            "Please configure it in Settings > Technical > Sequences."
        )

    @api.constrains('item_code')
    def _check_item_code_unique(self):
        """Additional constraint check for item code uniqueness (including archived)"""
        for record in self:
            if record.item_code:
                duplicates = self.with_context(active_test=False).search([
                    ('item_code', '=', record.item_code),
                    ('id', '!=', record.id)
                ])
                if duplicates:
                    status = "(Archived)" if not duplicates[0].active else ""
                    raise ValidationError(
                        f"Item Code '{record.item_code}' is already used by another product {status}. "
                        "Each product must have a unique Item Code."
                    )
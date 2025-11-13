from odoo import models, fields, api


class SaleOrderLineSpecificationWizard(models.TransientModel):
    _name = 'sale.order.line.specification.wizard'
    _description = 'Sale Order Line Specification Wizard'

    sale_line_id = fields.Many2one(
        'sale.order.line',
        string="Sale Order Line",
        required=True
    )

    line_technical_description = fields.Html(
        string="Technical Description",
        help="Edit the technical description for this specific order line"
    )

    line_raw_material_ids = fields.One2many(
        'sale.order.line.raw.material.wizard',
        'wizard_id',
        string='Raw Materials'
    )

    @api.model
    def default_get(self, fields_list):
        """Load current line specification data"""
        res = super().default_get(fields_list)

        if 'sale_line_id' in self._context:
            line_id = self._context.get('sale_line_id')
            line = self.env['sale.order.line'].browse(line_id)

            if line:
                res['sale_line_id'] = line.id
                res['line_technical_description'] = line.line_technical_description

                # Load raw materials
                if 'line_raw_material_ids' in fields_list:
                    raw_materials = []
                    for raw_mat in line.line_raw_material_ids:
                        raw_materials.append((0, 0, {
                            'product_id': raw_mat.product_id.id,
                            'row_material_type': raw_mat.row_material_type,
                            'quantity': raw_mat.quantity,
                            'raw_material_description': raw_mat.raw_material_description,
                        }))
                    res['line_raw_material_ids'] = raw_materials

        return res

    def action_save_specification(self):
        """Save the specification changes to the sale order line"""
        self.ensure_one()

        # Update technical description
        self.sale_line_id.write({
            'line_technical_description': self.line_technical_description,
            'has_custom_specification': True,
        })

        # Delete existing raw materials and create new ones
        self.sale_line_id.line_raw_material_ids.unlink()

        for wizard_raw_mat in self.line_raw_material_ids:
            self.env['sale.order.line.raw.material'].create({
                'sale_line_id': self.sale_line_id.id,
                'product_id': wizard_raw_mat.product_id.id,
                'row_material_type': wizard_raw_mat.row_material_type,
                'quantity': wizard_raw_mat.quantity,
                'raw_material_description': wizard_raw_mat.raw_material_description,
            })

        return {'type': 'ir.actions.act_window_close'}

    def action_reset_to_template(self):
        """Reset specification to product template defaults"""
        self.ensure_one()

        if self.sale_line_id.product_id:
            # Reset technical description
            self.line_technical_description = self.sale_line_id.product_id.technical_description

            # Reset raw materials
            self.line_raw_material_ids.unlink()

            raw_materials = []
            for raw_mat in self.sale_line_id.product_id.raw_material_ids:
                raw_materials.append((0, 0, {
                    'product_id': raw_mat.product_id.id,
                    'row_material_type': raw_mat.row_material_type,
                    'quantity': raw_mat.quantity,
                    'raw_material_description': raw_mat.raw_material_description,
                }))

            self.line_raw_material_ids = raw_materials

        return {
            'type': 'ir.actions.act_window',
            'res_model': self._name,
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }


class SaleOrderLineRawMaterialWizard(models.TransientModel):
    _name = 'sale.order.line.raw.material.wizard'
    _description = 'Sale Order Line Raw Material Wizard'

    wizard_id = fields.Many2one(
        'sale.order.line.specification.wizard',
        string="Wizard",
        required=True,
        ondelete='cascade'
    )

    product_id = fields.Many2one(
        'product.product',
        string="Raw Material",
        required=True,
        domain=lambda self: [
            '|',
            ('company_id', '=', False),
            ('company_id', '=', self.env.company.id)
        ]
    )

    row_material_type = fields.Selection(
        [('Incoming', 'Incoming'), ('Outgoing', 'Outgoing')],
        string="Material Type"
    )

    quantity = fields.Integer(string="Quantity", default=1)

    raw_material_description = fields.Html(string="Description")


from odoo import fields, models, api


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    warranty_days = fields.Integer(
        string='Warranty (Days)',
        help='Warranty period in days for this product'
    )

    # Cost Plus Pricing field
    # cost_plus_id = fields.Many2one(
    #     'product.cost.plus',
    #     string='Product Price List',
    #     domain="[('product_id', '=', product_id), ('active', '=', True)]",
    #     help='Select a cost plus pricing configuration for this product. If selected, its price will be used instead of the list price.'
    # )

    # Line-specific technical specification fields
    line_technical_description = fields.Html(
        string="Line Technical Description",
        help="Technical description specific to this order line. "
             "If empty, will use product template's technical description."
    )
    line_raw_material_ids = fields.One2many(
        'sale.order.line.raw.material',
        'sale_line_id',
        string='Line Raw Materials'
    )
    has_custom_specification = fields.Boolean(
        string="Has Custom Specification",
        default=False,
        help="Indicates if this line has customized technical specifications"
    )

    @api.model_create_multi
    def create(self, vals_list):
        """Pre-load technical specification from product when creating line"""
        lines = super().create(vals_list)
        for line in lines:
            if line.product_id and not line.has_custom_specification:
                # Don't auto-copy, let user explicitly click the button
                pass
        return lines

    def action_open_specification_wizard(self):
        """Open wizard to edit technical specification for this line"""
        self.ensure_one()

        # If first time opening, copy from product template
        if not self.has_custom_specification and self.product_id:
            self.line_technical_description = self.product_id.technical_description
            # Copy raw materials
            if self.product_id.raw_material_ids:
                for raw_mat in self.product_id.raw_material_ids:
                    self.env['sale.order.line.raw.material'].create({
                        'sale_line_id': self.id,
                        'product_id': raw_mat.product_id.id,
                        'row_material_type': raw_mat.row_material_type,
                        'quantity': raw_mat.quantity,
                        'raw_material_description': raw_mat.raw_material_description,
                    })
            self.has_custom_specification = True

        return {
            'name': 'Edit Technical Specification',
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order.line.specification.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'sale_line_id': self.id,
            }
        }

    def get_technical_description(self):
        """Get technical description, prioritizing line-specific over product template"""
        self.ensure_one()
        if self.has_custom_specification and self.line_technical_description:
            return self.line_technical_description
        return self.product_id.technical_description if self.product_id else ''

    def get_raw_materials(self):
        """Get raw materials, prioritizing line-specific over product template"""
        self.ensure_one()
        if self.has_custom_specification and self.line_raw_material_ids:
            return self.line_raw_material_ids
        return self.product_id.raw_material_ids if self.product_id else self.env['product.raw.material']

    # @api.onchange('product_id', 'product_uom', 'product_uom_qty')
    # def _compute_price_unit(self):
    #     """Override to use cost plus pricing if available"""
    #     # First call super to handle standard pricing logic
    #     super(SaleOrderLine, self)._compute_price_unit()
    #
    #     # Then override with cost plus pricing if configured on the line
    #     for line in self:
    #         if line.cost_plus_id:
    #             # Use cost plus price from the selected cost plus record
    #             line.price_unit = line.cost_plus_id.unit_price
    #
    # @api.onchange('cost_plus_id')
    # def _onchange_cost_plus_id(self):
    #     """Update price unit when cost plus is selected"""
    #     for line in self:
    #         if line.cost_plus_id:
    #             line.price_unit = line.cost_plus_id.unit_price


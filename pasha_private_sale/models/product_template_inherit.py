from odoo import fields, models, api


class ProductTemplateInherit(models.Model):
    _inherit = 'product.template'

    technical_description = fields.Html(string="Technical Description")
    raw_material_ids = fields.One2many(
        'product.raw.material',
        'product_tmpl_id',
        string='Raw Materials'
    )
    cost_plus_id = fields.Many2one(
        'product.cost.plus',
        string='Cost Plus Pricing',
        compute='_compute_cost_plus_id',
        inverse='_inverse_cost_plus_id',
        store=True, tracking=True,
        domain="[('product_id', 'in', product_variant_ids)]",
        help='Cost plus pricing configuration for this product'
    )

    @api.depends('product_variant_ids', 'product_variant_ids.cost_plus_id')
    def _compute_cost_plus_id(self):
        """Get cost_plus_id from the first variant"""
        for template in self:
            # For single variant, use its cost_plus_id
            # For multi-variant, use the first variant's cost_plus_id
            if template.product_variant_ids:
                template.cost_plus_id = template.product_variant_ids[0].cost_plus_id
            else:
                template.cost_plus_id = False

    def _inverse_cost_plus_id(self):
        """Set cost_plus_id to all variants when set on template"""
        for template in self:
            if len(template.product_variant_ids) == 1:
                # Single variant: set directly
                template.product_variant_ids.cost_plus_id = template.cost_plus_id
            else:
                # Multi-variant: set to all variants
                for variant in template.product_variant_ids:
                    variant.cost_plus_id = template.cost_plus_id


class ProductProduct(models.Model):
    _inherit = 'product.product'

    technical_description = fields.Html(
        related='product_tmpl_id.technical_description',
        store=True,
        readonly=False
    )

    raw_material_ids = fields.One2many(
        related='product_tmpl_id.raw_material_ids',
        readonly=True,
        string='Raw Materials'
    )

    cost_plus_id = fields.Many2one(
        'product.cost.plus',
        string='Cost Plus Pricing',
        domain="[('product_id', '=', id)]",
        help='Cost plus pricing configuration for this product'
    )



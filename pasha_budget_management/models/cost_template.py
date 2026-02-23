from odoo import models, fields, _, api


class OtherCostTemplate(models.Model):
    _name = 'other.cost.template'
    _description = 'Cost Template'
    _inherit = ['mail.thread']

    name = fields.Char(required=True)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company
    )
    cost_template_line_ids = fields.One2many('other.cost.template.line', 'cost_template_id', string='Other Cost Line')


class OtherCostTemplateLine(models.Model):
    _name = 'other.cost.template.line'
    _description = 'Cost Template Line'
    _inherit = ['mail.thread']

    cost_template_id = fields.Many2one('other.cost.template',string='Template Reference', ondelete='cascade')
    product_id = fields.Many2one(
        'product.product',
        string='Cost Item',
        domain="[('type', '=', 'service')]",
        help="Select a service-type product", tracking=True
    )
    cost_type = fields.Many2one(
        'budget.costing.type',
        string='Cost Type',
        help='Select a costing type', tracking=True, required=True
    )
    account_id = fields.Many2one(
        'account.account',
        string='Expense Account',
        domain="[('account_type', 'in', ('expense', 'expense_depreciation', 'expense_direct_cost'))]",
        help="Accounting entry for this cost", tracking=True, required=True
    )
    quantity = fields.Float(string='Quantity', default=1.0, tracking=True)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure')
    unit_price = fields.Float(string='Cost Price', tracking=True)

    subtotal = fields.Float(
        string='Subtotal',
        compute='_compute_subtotal',
        store=True,
        digits='Product Price'
    )

    @api.depends('quantity', 'unit_price')
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = line.quantity * line.unit_price

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id:
            self.unit_price = self.product_id.recent_price
            if self.product_id.property_account_expense_id:
                self.account_id = self.product_id.property_account_expense_id
            elif self.product_id.categ_id.property_account_expense_categ_id:
                self.account_id = self.product_id.categ_id.property_account_expense_categ_id

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class BudgetManagement(models.Model):
    _name = 'budget.management'
    _description = 'Budget Management'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Budget Reference', required=True, copy=False, readonly=True,
                       default=lambda self: _('New'))
    budget_type = fields.Selection([
        ('company', 'Company Wise'),
        ('project', 'Project Wise'),
        ('product', 'Product Wise'),
        ('sale_order', 'Sales Order Wise')
    ], string='Budget Type', required=True, default='sale_order')

    project_id = fields.Many2one('project.project', string='Project')
    sale_order_id = fields.Many2one('sale.order', string='Sales Order', domain="[('state', 'in', ['sale', 'done']),('project_id', '=', project_id)]")
    product_id = fields.Many2one('product.product', string='Product')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)

    date_from = fields.Date(string='Start Date', required=True)
    date_to = fields.Date(string='End Date', required=True)

    raw_material_line_ids = fields.One2many('budget.raw.material.line', 'budget_id', string='Raw Material Lines')
    other_cost_line_ids = fields.One2many('budget.other.cost.line', 'budget_id', string='Other Cost Lines')

    total_raw_material_cost = fields.Float(string='Total Raw Material Cost', compute='_compute_totals', store=True)
    total_other_cost = fields.Float(string='Total Other Costs', compute='_compute_totals', store=True)
    total_budget = fields.Float(string='Total Budget', compute='_compute_totals', store=True)

    analytic_account_id = fields.Many2one('account.analytic.account', string='Analytic Account')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('approved', 'Approved'),
        ('closed', 'Closed')
    ], string='Status', default='draft', tracking=True)

    notes = fields.Text(string='Notes')

    @api.onchange('project_id')
    def _onchange_project_id(self):
        if self.budget_type == 'sale_order':
            return {
                'domain': {
                    'sale_order_id': [('project_id', '=', self.project_id.id)]
                }
            }
        return {}

    @api.depends('raw_material_line_ids.subtotal', 'other_cost_line_ids.amount')
    def _compute_totals(self):
        for budget in self:
            budget.total_raw_material_cost = sum(line.subtotal for line in budget.raw_material_line_ids if not line.is_section)
            budget.total_other_cost = sum(line.amount for line in budget.other_cost_line_ids)
            budget.total_budget = budget.total_raw_material_cost + budget.total_other_cost

    @api.onchange('sale_order_id', 'project_id')
    def _onchange_analytic_account(self):
        if self.budget_type == 'sale_order' and self.sale_order_id:
            if not self.analytic_account_id:
                analytic_account = self.env['account.analytic.account'].create({
                    'name': f"{self.sale_order_id.name} - {self.sale_order_id.partner_id.name}",
                    'partner_id': self.sale_order_id.partner_id.id,
                    'company_id': self.sale_order_id.company_id.id,
                    'plan_id': self.env['account.analytic.plan'].search([], limit=1).id,
                })
                self.analytic_account_id = analytic_account
        elif self.budget_type == 'project' and self.project_id:
            if not self.analytic_account_id:
                analytic_account = self.env['account.analytic.account'].create({
                    'name': f"{self.project_id.name}",
                    'partner_id': self.project_id.partner_id.id if self.project_id.partner_id else False,
                    'company_id': self.project_id.company_id.id,
                    'plan_id': self.env['account.analytic.plan'].search([], limit=1).id,
                })
                self.analytic_account_id = analytic_account

    @api.onchange('sale_order_id')
    def _onchange_sale_order(self):
        if self.sale_order_id:
            self._onchange_analytic_account()
            self.raw_material_line_ids = False
            lines = []

            for order_line in self.sale_order_id.order_line:
                if order_line.product_id and order_line.product_id.bom_ids:
                    # Add section header for finished product
                    lines.append((0, 0, {
                        'is_section': True,
                        'finished_product_id': order_line.product_id.id,
                        'sale_order_line_id': order_line.id,
                        'quantity': order_line.product_uom_qty,
                        'unit_price': order_line.price_unit,
                    }))

                    # Add raw material components
                    bom = self.env['mrp.bom'].search([
                        ('product_tmpl_id', '=', order_line.product_id.product_tmpl_id.id),
                        ('type', '=', 'normal')
                    ], limit=1)

                    if bom:
                        for bom_line in bom.bom_line_ids:
                            lines.append((0, 0, {
                                'is_section': False,
                                'product_id': bom_line.product_id.id,
                                'quantity': bom_line.product_qty * order_line.product_uom_qty,
                                'uom_id': bom_line.product_uom_id.id,
                                'unit_price': bom_line.product_id.standard_price,
                                'sale_price': bom_line.product_id.list_price,
                                'finished_product_id': order_line.product_id.id,
                                'sale_order_line_id': order_line.id,
                            }))

            self.raw_material_line_ids = lines

    def action_update_prices(self):
        for budget in self:
            for line in budget.raw_material_line_ids.filtered(lambda l: not l.is_section and l.product_id):
                line.write({
                    'unit_price': line.product_id.standard_price,
                    'sale_price': line.product_id.list_price,
                })

    def action_confirm(self):
        self.write({'state': 'confirmed'})

    def action_approve(self):
        self.write({'state': 'approved'})

    def action_close(self):
        self.write({'state': 'closed'})

    def action_draft(self):
        self.write({'state': 'draft'})

    @api.model_create_multi
    def create(self, vals_list):
        # Generate sequence numbers for all records that need one
        for vals in vals_list:
            if not vals.get('name') or vals['name'] == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('budget.management') or _('New')
        return super().create(vals_list)


class BudgetRawMaterialLine(models.Model):
    _name = 'budget.raw.material.line'
    _description = 'Budget Raw Material Line'

    budget_id = fields.Many2one('budget.management', string='Budget', ondelete='cascade')
    product_id = fields.Many2one('product.product', string='Product')
    quantity = fields.Float(string='Quantity', default=1.0)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure')
    unit_price = fields.Float(string='Cost Price')
    sale_price = fields.Float(string='Sales Price')
    subtotal = fields.Float(string='Subtotal', compute='_compute_subtotal', store=True)

    # Section handling fields
    is_section = fields.Boolean(string='Is Section', default=False)
    finished_product_id = fields.Many2one('product.product', string='Finished Product')
    sale_order_line_id = fields.Many2one('sale.order.line', string='Sale Order Line')

    @api.depends('quantity', 'unit_price')
    def _compute_subtotal(self):
        for line in self:
            if line.is_section:
                line.subtotal = 0
            else:
                line.subtotal = line.quantity * line.sale_price

class BudgetOtherCostLine(models.Model):
    _name = 'budget.other.cost.line'
    _description = 'Budget Cost Line (Services & Expenses)'

    budget_id = fields.Many2one('budget.management', string='Budget Reference', ondelete='cascade')
    product_id = fields.Many2one(
        'product.product',
        string='Cost Item',
        domain="[('type', '=', 'service')]",
        help="Select a service-type product"
    )
    name = fields.Char(
        string='Cost Description',
        required=True,
        help="Detailed description of the cost"
    )
    account_id = fields.Many2one(
        'account.account',
        string='Expense Account',
        domain="[('account_type', 'in', ('expense', 'expense_depreciation', 'expense_direct_cost'))]",
        help="Accounting entry for this cost"
    )
    amount = fields.Float(
        string='Cost Amount',
        digits='Product Price',
        compute='_compute_amount',
        store=True,
        readonly=False
    )
    notes = fields.Text(string='Internal Notes')

    @api.depends('product_id')
    def _compute_amount(self):
        for line in self:
            if line.product_id:
                line.amount = line.product_id.standard_price
            elif not line.amount:
                line.amount = 0.0

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id:
            self.name = self.product_id.name
            if self.product_id.property_account_expense_id:
                self.account_id = self.product_id.property_account_expense_id
            elif self.product_id.categ_id.property_account_expense_categ_id:
                self.account_id = self.product_id.categ_id.property_account_expense_categ_id
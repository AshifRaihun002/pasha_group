from odoo import models, fields, api
from odoo.tools import date_utils
from datetime import datetime
from datetime import date
from odoo.exceptions import UserError

class BudgetPlanOtherCostWizard(models.TransientModel):
    _name = 'budget.plan.other.cost.wizard'
    _description = 'Plan Other Cost Consumption Wizard'

    budget_line_id = fields.Many2one('budget.other.cost.line', string='Cost Line', readonly=True)
    budget_id = fields.Many2one('budget.management', string='Budget', readonly=True)

    product_id = fields.Many2one('product.product', string='Cost Item', readonly=True)
    cost_type = fields.Many2one('budget.costing.type', string='Cost Type', readonly=True)
    account_id = fields.Many2one('account.account', string='Expense Account', readonly=True)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', readonly=True)
    unit_price = fields.Float(string='Cost Price', digits='Product Price')

    month = fields.Selection(
        selection=[
            ('01', 'January'),
            ('02', 'February'),
            ('03', 'March'),
            ('04', 'April'),
            ('05', 'May'),
            ('06', 'June'),
            ('07', 'July'),
            ('08', 'August'),
            ('09', 'September'),
            ('10', 'October'),
            ('11', 'November'),
            ('12', 'December')
        ],
        string='Month'
    )
    date_from = fields.Date(string='From Date', required=True)
    date_to = fields.Date(string='To Date', required=True)
    quantity = fields.Float(string='Planned Quantity', required=True, default=1.0)

    def action_confirm_plan(self):
        self.ensure_one()

        # Validate
        if self.quantity <= 0:
            raise UserError("Quantity must be greater than 0.")

        # Create new budgeted line on budget.management
        self.env['other.cost.budgeted.line'].create({
            'budget_id': self.budget_id.id,
            'product_id': self.product_id.id,
            'cost_type': self.cost_type.id,
            'account_id': self.account_id.id,
            'uom_id': self.uom_id.id,
            'unit_price': self.unit_price,
            'date_from': self.date_from,
            'date_to': self.date_to,
            'quantity': self.quantity,
        })

        # Optional: reduce quantity on original line (if you want to consume it)
        # if self.budget_line_id and self.budget_line_id.quantity >= self.quantity:
        #     self.budget_line_id.quantity -= self.quantity

        # Return action to open Budget form on the Other Costs Budgeted tab
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'budget.management',
            'res_id': self.budget_id.id,
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_active_tab': 'other_cost_budgeted_line_ids'
            }
        }

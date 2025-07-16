from odoo import models, fields, api
from odoo.tools import date_utils
from datetime import datetime
from datetime import date
from odoo.exceptions import UserError


class PlanRawMaterialConsumptionWizard(models.TransientModel):
    _name = 'plan.raw.material.consumption.wizard'
    _description = 'Plan Raw Material Consumption Wizard'

    budget_line_id = fields.Many2one('budget.raw.material.line', string='Raw Material Line')
    budget_id = fields.Many2one('budget.management', string='Budget')
    product_id = fields.Many2one('product.product', string='Material Item')
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure')
    unit_price = fields.Float(string='Cost Price')
    quantity = fields.Float(string='Planned Quantity', default=1.0)
    from_date = fields.Date(string='From Date', required=True)
    to_date = fields.Date(string='To Date', required=True)

    def action_confirm_consumption_plan(self):
        self.ensure_one()

        if not self.budget_id:
            raise UserError("Budget is required.")

        if self.quantity <= 0:
            raise UserError("Quantity must be greater than zero.")

        self.env['budget.material.consumption.line'].create({
            'budget_id': self.budget_id.id,
            'product_id': self.product_id.id,
            'uom_id': self.uom_id.id,
            'unit_price': self.unit_price,
            'quantity': self.quantity,
            'from_date': self.from_date,
            'to_date': self.to_date
        })

        # Return action to reopen Budget form, on Raw Material Consumption tab
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'budget.management',
            'view_mode': 'form',
            'res_id': self.budget_id.id,
            'target': 'current',
            'context': {'default_active_tab': 'material_consumption_line_ids'}
        }

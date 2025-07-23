from odoo import models, fields, api
from odoo.tools import date_utils
from datetime import datetime, date
from odoo.exceptions import UserError
import calendar
from datetime import timedelta


# Add this to your models file (likely the same file where BudgetManagement is defined)

class BudgetConsumptionPlanWizard(models.TransientModel):
    _name = 'budget.consumption.plan.wizard'
    _description = 'Budget Consumption Planning Wizard'

    budget_id = fields.Many2one(
        'budget.management',
        string='Budget',
        default=lambda self: self.env.context.get('active_id')
    )
    prepare_raw_material = fields.Boolean(
        string='Prepare Raw Material Plan',
        default=True
    )
    prepare_cost_plan = fields.Boolean(
        string='Prepare Costs Consumption Plan',
        default=True
    )

    def action_prepare_consumption_plan(self):
        self.ensure_one()
        budget = self.budget_id

        if self.prepare_raw_material:
            self._prepare_raw_material_consumption(budget)

        if self.prepare_cost_plan:
            self._prepare_cost_consumption(budget)

        return {
            'type': 'ir.actions.act_window_close'
        }

    def _prepare_raw_material_consumption(self, budget):
        """Create raw material consumption lines"""
        # Clear existing planned lines
        budget.material_consumption_line_ids.unlink()

        # Get all months in the budget date range
        months = self._get_month_ranges(budget.date_from, budget.date_to)
        month_count = len(months)

        for line in budget.raw_material_line_ids:
            if line.is_section:
                continue

            quantity_per_month = line.quantity / month_count

            for month in months:
                self.env['budget.material.consumption.line'].create({
                    'budget_id': budget.id,
                    'product_id': line.product_id.id,
                    'item_origin': line.item_origin,
                    'from_date': month['start'],
                    'to_date': month['end'],
                    'quantity': quantity_per_month,
                    'uom_id': line.uom_id.id,
                    'unit_price': line.unit_price,
                    'original_budget_raw_material_line_id': line.id,
                })

    def _prepare_cost_consumption(self, budget):
        """Create other cost budgeted lines"""
        # Clear existing planned lines
        budget.other_cost_budgeted_line_ids.unlink()

        # Get all months in the budget date range
        months = self._get_month_ranges(budget.date_from, budget.date_to)
        month_count = len(months)

        for line in budget.other_cost_line_ids:
            amount_per_month = line.subtotal / month_count

            for month in months:
                self.env['other.cost.budgeted.line'].create({
                    'budget_id': budget.id,
                    'product_id': line.product_id.id,
                    'cost_type': line.cost_type.id,
                    'account_id': line.account_id.id,
                    'date_from': month['start'],
                    'date_to': month['end'],
                    'quantity': line.quantity / month_count,
                    'uom_id': line.uom_id.id,
                    'unit_price': amount_per_month,
                    'original_budget_other_cost_line_id': line.id,
                })

    def _get_month_ranges(self, start_date, end_date):
        """Generate month ranges between two dates"""
        months = []
        current_date = start_date

        while current_date <= end_date:
            # Calculate end of current month
            if current_date.month == 12:
                next_month = current_date.replace(year=current_date.year + 1, month=1, day=1)
            else:
                next_month = current_date.replace(month=current_date.month + 1, day=1)

            month_end = min(next_month - timedelta(days=1), end_date)

            months.append({
                'start': current_date,
                'end': month_end
            })

            # Move to next month
            current_date = next_month

        return months
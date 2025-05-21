from odoo import models, api


class BudgetReport(models.AbstractModel):
    _name = 'report.pasha_budget_management.budget_report_template'
    _description = 'Budget Report'

    @api.model
    def _get_report_values(self, docids, data=None):
        budgets = self.env['budget.management'].browse(docids)

        return {
            'doc_ids': docids,
            'doc_model': 'budget.management',
            'docs': budgets,
            'get_data': self._get_budget_data,
            'get_totals': self._get_report_totals,
        }

    def _get_budget_data(self, budget):
        """Prepare all data needed for a single budget"""
        budget.ensure_one()
        return {
            'finish_products': self._get_finish_product_data(budget),
            'other_costs': self._get_other_cost_data(budget),
        }

    def _get_finish_product_data(self, budget):
        """Get formatted data for finish products"""
        products = []
        for line in budget.finish_product_line_ids:
            cost = line.quantity * line.unit_price
            margin = line.subtotal - cost
            margin_percent = (margin / line.subtotal * 100) if line.subtotal else 0
            products.append({
                'name': line.product_id.name,
                'sales_value': line.subtotal,
                'cost': cost,
                'margin': margin,
                'margin_percent': margin_percent,
            })
        return products

    def _get_other_cost_data(self, budget):
        """Get formatted data for other costs"""
        costs = []
        for line in budget.other_cost_line_ids:
            cost = line.amount * 0.8  # Assuming 80% cost, 20% margin
            margin = line.amount * 0.2
            costs.append({
                'name': line.name or line.product_id.name,
                'sales_value': line.amount,
                'cost': cost,
                'margin': margin,
                'margin_percent': 20.0,
            })
        return costs

    def _get_report_totals(self, budget):
        """Calculate all report totals for a budget"""
        finish_products = self._get_finish_product_data(budget)
        other_costs = self._get_other_cost_data(budget)

        mfg_sales = sum(p['sales_value'] for p in finish_products)
        mfg_cost = sum(p['cost'] for p in finish_products)
        mfg_margin = sum(p['margin'] for p in finish_products)

        other_sales = sum(c['sales_value'] for c in other_costs)
        other_cost = sum(c['cost'] for c in other_costs)
        other_margin = sum(c['margin'] for c in other_costs)

        return {
            'mfg': {
                'sales': mfg_sales,
                'cost': mfg_cost,
                'margin': mfg_margin,
                'margin_percent': (mfg_margin / mfg_sales * 100) if mfg_sales else 0,
            },
            'other': {
                'sales': other_sales,
                'cost': other_cost,
                'margin': other_margin,
                'margin_percent': 20.0,
            },
            'grand': {
                'sales': mfg_sales + other_sales,
                'cost': mfg_cost + other_cost,
                'margin': mfg_margin + other_margin,
                'margin_percent': ((mfg_margin + other_margin) / (mfg_sales + other_sales) * 100) if (
                            mfg_sales + other_sales) else 0,
            }
        }
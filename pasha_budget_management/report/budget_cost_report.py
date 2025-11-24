from odoo import models, api


class BudgetReport(models.AbstractModel):
    _name = 'report.pasha_budget_management.budget_report_template'
    _description = 'Budget Report'

    def _format_number(self, value):
        """
        Format number with comma separators and two decimal places
        """
        if value is None:
            return ""

        # Convert to float first to handle both string and numeric values
        try:
            num_value = float(value)
        except (ValueError, TypeError):
            return value

        # Format with comma separators and two decimal places
        formatted = "{:,.2f}".format(num_value)
        return formatted

    @api.model
    def _get_report_values(self, docids, data=None):
        budgets = self.env['budget.management'].browse(docids)
        return {
            'doc_ids': docids,
            'doc_model': 'budget.management',
            'docs': budgets,
            'report_data': self._report_common_data,
            'get_data': self._get_budget_data,
            'get_totals': self._get_report_totals,
            'format_number': self._format_number,  # Add the formatting function to template context

        }

    def _get_budget_data(self, budget):
        """Prepare all data needed for a single budget"""
        budget.ensure_one()
        return {
            'manufacturing': self._get_manufacturing_data(budget),
            'other_products': self._get_other_product_data(budget),
            'other_costs': self._get_other_cost_data(budget),
        }

    def _report_common_data(self, budget):
        budget.ensure_one()
        so = budget.sale_order_id
        return {
            'title': so.quotation_title,
            'project': so.project_id.name,
            'customer': so.partner_id.name,
            'location': so.partner_id.address_get()
        }

    def _get_manufacturing_data(self, budget):
        """Get formatted data for manufacturing products"""
        products = []
        for line in budget.finish_product_line_ids:
            cost = line.quantity * line.unit_price
            margin = line.sales_price_subtotal - cost
            margin_percent = (margin / line.sales_price_subtotal * 100) if line.sales_price_subtotal else 0
            products.append({
                'name': line.product_id.name,
                'quantity': line.quantity,  # Add quantity
                'unit_cost': line.unit_price,
                'cost': cost,
                'sales_value': line.sale_price * line.quantity,
                'margin': margin,
                'margin_percent': margin_percent,  # Use calculated margin_percent
            })
        return products

    def _get_other_product_data(self, budget):
        """Get formatted data for other products"""
        products = []
        for line in budget.other_product_line_ids:
            cost = line.quantity * line.unit_price
            margin = line.sales_price_subtotal - cost
            margin_percent = (margin / line.sales_price_subtotal * 100) if line.sales_price_subtotal else 0
            products.append({
                'name': line.product_id.name,
                'quantity': line.quantity,  # Add quantity
                'unit_cost': line.unit_price,
                'cost': cost,
                'sales_value': line.sale_price * line.quantity,
                'margin': margin,
                'margin_percent': margin_percent,  # Use calculated margin_percent
            })
        return products

    def _get_other_cost_data(self, budget):
        """Get formatted data for other costs"""
        costs = []
        manufacturing = self._get_manufacturing_data(budget)
        other_products = self._get_other_product_data(budget)

        mfg_sales = sum(p['sales_value'] for p in manufacturing)
        other_prod_sales = sum(p['sales_value'] for p in other_products)

        total_sales = mfg_sales + other_prod_sales

        for line in budget.other_cost_line_ids:
            cost = line.unit_price * line.quantity
            costs.append({
                'name': line.product_id.name,
                'quantity': line.quantity,  # Add quantity
                'cost': cost,
                'margin_percent': (cost / total_sales * 100) if total_sales else 0,
            })
        return costs

    def _get_report_totals(self, budget):
        """Calculate all report totals for a budget"""
        manufacturing = self._get_manufacturing_data(budget)
        other_products = self._get_other_product_data(budget)
        other_costs = self._get_other_cost_data(budget)

        # Manufacturing totals
        mfg_quantity = sum(p['quantity'] for p in manufacturing)
        mfg_unit_cost = sum(p['unit_cost'] for p in manufacturing)
        mfg_cost = sum(p['cost'] for p in manufacturing)
        mfg_sales = sum(p['sales_value'] for p in manufacturing)
        mfg_margin = sum(p['margin'] for p in manufacturing)

        # Other products totals
        other_quantity = sum(p['quantity'] for p in other_products)
        other_prod_unit_cost = sum(p['unit_cost'] for p in other_products)
        other_prod_cost = sum(p['cost'] for p in other_products)
        other_prod_sales = sum(p['sales_value'] for p in other_products)
        other_prod_margin = sum(p['margin'] for p in other_products)

        # Other costs totals
        other_cost_quantity = sum(c['quantity'] for c in other_costs)
        other_cost_cost = sum(c['cost'] for c in other_costs)

        # Combined totals
        total_sales = mfg_sales + other_prod_sales
        total_cost = mfg_cost + other_prod_cost
        total_margin = mfg_margin + other_prod_margin

        return {
            'manufacturing': {
                'quantity': mfg_quantity,
                'unit_cost': mfg_unit_cost,
                'cost': mfg_cost,
                'sales': mfg_sales,
                'margin': mfg_margin,
                'margin_percent': (mfg_margin / mfg_sales * 100) if mfg_sales else 0,
            },
            'other_products': {
                'quantity': other_quantity,
                'unit_cost': other_prod_unit_cost,
                'cost': other_prod_cost,
                'sales': other_prod_sales,
                'margin': other_prod_margin,
                'margin_percent': (other_prod_margin / other_prod_sales * 100) if other_prod_sales else 0,
            },
            'other_costs': {
                'quantity': other_cost_quantity,
                'cost': other_cost_cost,
            },
            'total_cost': {
                'quantity': mfg_quantity + other_quantity,
                'unit_cost': mfg_unit_cost + other_prod_unit_cost,
                'cost': total_cost,
                'sales': total_sales,
                'margin': total_margin,
                'margin_percent': (total_margin / total_sales * 100) if total_sales else 0
            },
            'grand': {
                'sales': total_sales,
                'cost': total_cost + other_cost_cost,
                'margin': total_margin,
                'net_margin': total_margin - other_cost_cost,
                'margin_percent': ((total_margin - other_cost_cost) / total_sales * 100) if total_sales else 0,
            }
        }
from odoo import models, fields, api
from odoo.tools import date_utils
from datetime import datetime
from dateutil.relativedelta import relativedelta
from datetime import date


class ActualCostPrintReportWizard(models.TransientModel):
    _name = 'actual.cost.print.report.wizard'
    _description = 'Actual Cost Print Report Wizard'

    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company
    )
    partner_id = fields.Many2one(
        'res.partner',
        string='Customers',
    )
    project_id = fields.Many2one("project.project", string="Project")

    date_from = fields.Date(string='From Date', default=lambda self: date.today().replace(day=1))
    date_to = fields.Date(string='To Date', default=lambda self: date.today())

    def action_print_report(self):
        self.ensure_one()

        report_data = self._get_budget_actual_data() or []

        data = {
            # 'company_id': self.company_id.id,
            # 'company': self.company_id.sudo(),
            'partner_id': self.partner_id.id,
            'date_from': self.date_from,
            'date_to': self.date_to,
            'project_id': self.project_id.id,
            'doc_ids': self.ids,
            'doc_model': self._name,
            'docs': self,
            'report_data': report_data,
            'format_currency': self._format_currency,
        }
        return self.env.ref('pasha_budget_management.report_action_actual_cost_print_report').report_action(self,
                                                                                                            data=data)

    def _format_currency(self, value, digits=2):
        """Helper method to format currency values"""
        if value is None:
            return "0.00"
        return "{:,.{}f}".format(value, digits)

    def _get_budget_actual_data(self):
        domain = [('company_id', '=', self.company_id.id)]
        if self.project_id:
            domain.append(('project_id', '=', self.project_id.id))

        # Remove date filtering or make it more flexible
        if self.date_from:
            domain.append('|')
            domain.append(('date_start', '>=', self.date_from))
            domain.append(('create_date', '>=', self.date_from))
        if self.date_to:
            domain.append('|')
            domain.append(('date_start', '<=', self.date_to))
            domain.append(('create_date', '<=', self.date_to))

        # Get all manufacturing orders regardless of state
        manufacturing_orders = self.env['mrp.production'].search(domain, order='date_start asc')

        report_data = []
        for mo in manufacturing_orders:
            total_qty = 0
            total_subtotal = 0
            lines = []

            # Handle different order states
            if mo.state in ['draft', 'confirmed']:
                # Planned quantities for orders not yet started
                for move in mo.move_raw_ids:
                    unit_cost = move.product_id.standard_price
                    quantity = move.product_uom_qty  # Planned quantity
                    subtotal = unit_cost * quantity

                    total_qty += quantity
                    total_subtotal += subtotal

                    lines.append({
                        'product': move.product_id.display_name,
                        'quantity': quantity,
                        'uom': move.product_uom.name,
                        'unit_cost': unit_cost,
                        'subtotal': subtotal,
                        'formatted_unit_cost': self._format_currency(unit_cost),
                        'formatted_subtotal': self._format_currency(subtotal),
                        'status': 'Planned'
                    })

            elif mo.state == 'progress':
                # In-progress orders - show both planned and actual
                for move in mo.move_raw_ids:
                    unit_cost = move.product_id.standard_price
                    planned_quantity = move.product_uom_qty
                    actual_quantity = move.quantity if hasattr(move, 'quantity') else move.quantity

                    # Use actual quantity if available, otherwise planned
                    quantity = actual_quantity if actual_quantity > 0 else planned_quantity
                    status = f"In Progress ({actual_quantity}/{planned_quantity})" if actual_quantity > 0 else f"Planned ({planned_quantity})"

                    subtotal = unit_cost * quantity
                    total_qty += quantity
                    total_subtotal += subtotal

                    lines.append({
                        'product': move.product_id.display_name,
                        'quantity': quantity,
                        'uom': move.product_uom.name,
                        'unit_cost': unit_cost,
                        'subtotal': subtotal,
                        'formatted_unit_cost': self._format_currency(unit_cost),
                        'formatted_subtotal': self._format_currency(subtotal),
                        'status': status
                    })

            elif mo.state in ['done', 'cancel']:
                # Completed or cancelled orders
                for move in mo.move_raw_ids:
                    unit_cost = move.product_id.standard_price
                    # For done orders, prefer quantity_done, fall back to quantity
                    if hasattr(move, 'quantity') and move.quantity > 0:
                        quantity = move.quantity
                    else:
                        quantity = move.quantity

                    subtotal = unit_cost * quantity
                    total_qty += quantity
                    total_subtotal += subtotal

                    lines.append({
                        'product': move.product_id.display_name,
                        'quantity': quantity,
                        'uom': move.product_uom.name,
                        'unit_cost': unit_cost,
                        'subtotal': subtotal,
                        'formatted_unit_cost': self._format_currency(unit_cost),
                        'formatted_subtotal': self._format_currency(subtotal),
                        'status': 'Completed' if mo.state == 'done' else 'Cancelled'
                    })

            # Get operations/work order status
            operations = []
            for workorder in mo.workorder_ids:
                operations.append({
                    'name': workorder.name,
                    'workcenter': workorder.workcenter_id.name,
                    'state': workorder.state,
                    'duration_expected': workorder.duration_expected,
                    'duration': workorder.duration,
                })

            # Determine the appropriate date to display
            display_date = mo.date_start or mo.date_start or mo.create_date

            mo_entry = {
                'mo_name': mo.name,
                'date': display_date,
                'lines': lines,
                'total_qty': total_qty,
                'total_subtotal': total_subtotal,
                'formatted_total_subtotal': self._format_currency(total_subtotal),
                'operations': operations,
                'mo_state': mo.state,
                'has_lines': bool(lines)
            }
            report_data.append(mo_entry)

        return report_data
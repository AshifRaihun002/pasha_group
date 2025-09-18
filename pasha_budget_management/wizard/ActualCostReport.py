from odoo import models, fields, api
from odoo.tools import date_utils
from datetime import datetime, date


class ActualCostPrintReportWizard(models.TransientModel):
    _name = 'actual.cost.print.report.wizard'
    _description = 'Actual Cost Print Report Wizard'

    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company,
        required=True  # Make company selection mandatory
    )
    # partner_id = fields.Many2one(
    #     'res.partner',
    #     string='Customers',
    # )
    project_id = fields.Many2one("project.project", string="Project",  required=True)

    # date_from = fields.Date(string='From Date', default=lambda self: date.today().replace(day=1))
    # date_to = fields.Date(string='To Date', default=lambda self: date.today())

    def action_print_report(self):
        self.ensure_one()

        # Add timeout handling and progress indication
        try:
            report_data = self._get_budget_actual_data() or []

            data = {
                'company_id': self.company_id.id,
                'company': self.company_id.sudo(),
                # 'partner_id': self.partner_id.id,
                # 'date_from': self.date_from,
                # 'date_to': self.date_to,
                'project_id': self.project_id.id,
                'doc_ids': self.ids,
                'doc_model': self._name,
                'docs': self,
                'report_data': report_data,
                'format_currency': self._format_currency,
            }

            return self.env.ref('pasha_budget_management.report_action_actual_cost_print_report').report_action(self,
                                                                                                                data=data)

        except Exception as e:
            # Handle timeout or large data issues gracefully
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Report Generation Error',
                    'message': f'Report generation failed: {str(e)}. Please try with a smaller date range or contact administrator.',
                    'type': 'danger',
                    'sticky': True,
                }
            }

    def _format_currency(self, value, digits=2):
        """Helper method to format currency values"""
        if value is None:
            return "0.00"
        return "{:,.{}f}".format(value, digits)

    def _get_budget_actual_data(self):
        # Use a more efficient domain construction
        domain = [
            # ('company_id', '=', self.company_id.id),
            # ('state', 'in', ['draft', 'confirmed', 'progress', 'done', 'cancel'])
        ]

        if self.project_id:
            domain.append(('project_id', '=', self.project_id.id))

        # Optimize date filtering
        date_domain = []
        # if self.date_from:
        #     date_domain.extend(
        #         ['|', ('date_start', '>=', self.date_from), ('create_date', '>=', self.date_from)])
        # if self.date_to:
        #     date_domain.extend(['|', ('date_start', '<=', self.date_to), ('create_date', '<=', self.date_to)])

        if date_domain:
            domain.append('&')
            domain.extend(date_domain)

        # Use batch processing and limit if needed
        manufacturing_orders = self.env['mrp.production'].search(domain, order='date_start asc')

        # Add a safety limit to prevent timeout
        if len(manufacturing_orders) > 1000:  # Adjust this threshold as needed
            manufacturing_orders = manufacturing_orders[:1000]

        report_data = []
        for mo in manufacturing_orders:
            # Use more efficient data collection methods
            lines = self._get_mo_lines(mo)

            if not lines and mo.state in ['draft', 'confirmed']:
                # Skip empty draft/confirmed orders to reduce report size
                continue

            operations = self._get_mo_operations(mo)

            total_qty = sum(line['quantity'] for line in lines)
            total_subtotal = sum(line['subtotal'] for line in lines)

            display_date = mo.date_start or mo.create_date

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

    def _get_mo_lines(self, mo):
        """Efficiently get MO lines with optimized queries"""
        lines = []

        if not mo.move_raw_ids:
            return lines

        # Prefetch product data to reduce database queries
        product_data = {}
        for move in mo.move_raw_ids:
            product_id = move.product_id.id
            if product_id not in product_data:
                product_data[product_id] = {
                    'name': move.product_id.display_name,
                    'uom': move.product_uom.name,
                    'cost': move.product_id.standard_price
                }

        for move in mo.move_raw_ids:
            product_info = product_data[move.product_id.id]
            unit_cost = product_info['cost']

            if mo.state in ['draft', 'confirmed']:
                quantity = move.product_uom_qty
                status = 'Planned'
            elif mo.state == 'progress':
                planned_quantity = move.product_uom_qty
                actual_quantity = move.quantity
                quantity = actual_quantity if actual_quantity > 0 else planned_quantity
                status = f"In Progress ({actual_quantity}/{planned_quantity})" if actual_quantity > 0 else f"Planned ({planned_quantity})"
            else:  # done or cancel
                quantity = move.quantity
                status = 'Completed' if mo.state == 'done' else 'Cancelled'

            subtotal = unit_cost * quantity

            lines.append({
                'product': product_info['name'],
                'quantity': quantity,
                'uom': product_info['uom'],
                'unit_cost': unit_cost,
                'subtotal': subtotal,
                'formatted_unit_cost': self._format_currency(unit_cost),
                'formatted_subtotal': self._format_currency(subtotal),
                'status': status
            })

        return lines

    def _get_mo_operations(self, mo):
        """Efficiently get MO operations"""
        operations = []
        for workorder in mo.workorder_ids:
            operations.append({
                'name': workorder.name,
                'workcenter': workorder.workcenter_id.name,
                'state': workorder.state,
            })
        return operations
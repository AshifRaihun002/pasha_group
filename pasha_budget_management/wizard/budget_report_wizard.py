from odoo import models, fields, api
from odoo.exceptions import UserError
from io import BytesIO
import base64
from collections import defaultdict
from datetime import datetime
import xlsxwriter

class BudgetedReportWizard(models.TransientModel):
    _name = 'budgeted.report.wizard'
    _description = 'Budgeted Report Wizard'

    company_id = fields.Many2one(
        'res.company',
        default=lambda self: self.env.company,
        required=True
    )
    project_id = fields.Many2one(
        'project.project',
        domain="[('company_id', '=', company_id)]"
    )
    budget_id = fields.Many2one(
        'budget.management',
        domain="[('company_id', '=', company_id)]",
        required=True
    )

    def action_generate_excel_report(self):
        self.ensure_one()

        if not self.budget_id:
            raise UserError("Please select a Budget.")

        # ✅ Filter lines
        lines = self.budget_id.other_cost_budgeted_line_ids
        if self.project_id:
            lines = lines.filtered(lambda l: l.budget_id.project_id.id == self.project_id.id)
        if not lines:
            raise UserError("No budgeted cost lines found for the given criteria.")

        # ✅ Organize lines by cost_type
        grouped_lines = defaultdict(list)
        for line in lines:
            grouped_lines[line.cost_type].append(line)

        if not grouped_lines:
            raise UserError("No budgeted lines found with cost_type.")

        # ✅ Aggregate data by cost_type -> product -> month
        all_months = set()
        final_data = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
        # Structure: final_data[cost_type][product_name][month_label] = subtotal

        for cost_type, cost_lines in grouped_lines.items():
            for line in cost_lines:
                if not line.date_from or not line.date_to:
                    continue

                product_name = line.product_id.display_name.strip() if line.product_id else 'Unknown Product'

                current = line.date_from.replace(day=1)
                end = line.date_to.replace(day=1)
                while current <= end:
                    month_label = current.strftime('%b-%Y')
                    final_data[cost_type][product_name][month_label] += line.subtotal
                    all_months.add(month_label)

                    # Increment month
                    if current.month == 12:
                        current = current.replace(year=current.year + 1, month=1)
                    else:
                        current = current.replace(month=current.month + 1)

        if not final_data:
            raise UserError("No valid budgeted lines with dates found.")

        sorted_months = sorted(all_months, key=lambda x: datetime.strptime(x, '%b-%Y'))

        # ✅ Create Excel
        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet('Budgeted Report')

        header_format = workbook.add_format({'bold': True, 'bg_color': '#DDEBF7', 'border': 1})
        cell_format = workbook.add_format({'border': 1})
        money_format = workbook.add_format({'num_format': '#,##0.00', 'border': 1})
        title_format = workbook.add_format({'bold': True})
        cost_type_format = workbook.add_format({'bold': True, 'font_color': 'black'})  # black header

        total_format = workbook.add_format({
            'bold': True,
            'bg_color': '#FCE4D6',
            'border': 1,
            'num_format': '#,##0.00'
        })

        total_label_format = workbook.add_format({
            'bold': True,
            'bg_color': '#FCE4D6',
            'border': 1
        })

        # Set column widths
        sheet.set_column('A:A', 30)
        for col_letter in ['B','C','D','E','F','G','H','I','J','K','L','M','N','O','P']:
            sheet.set_column(f'{col_letter}:{col_letter}', 15)

        # ✅ 1. First 5 rows: Static Info
        budget = self.budget_id
        sheet.write('A1', 'Company Name:', title_format)
        sheet.write('B1', budget.company_id.display_name or '', cell_format)
        sheet.write('A2', 'Project Name:', title_format)
        sheet.write('B2', budget.project_id.display_name or '', cell_format)
        sheet.write('A3', 'Package Name:', title_format)
        sheet.write('B3', budget.name or '', cell_format)
        sheet.write('A4', 'Contract Date:', title_format)
        contract_date = budget.project_id.date_start.strftime('%d-%m-%Y') if budget.project_id.date_start else ''
        sheet.write('B4', contract_date, cell_format)
        sheet.write('A5', 'Last Date Of Delivery (100%):', title_format)
        delivery_date = budget.project_id.date.strftime('%d-%m-%Y') if budget.project_id.date else ''
        sheet.write('B5', delivery_date, cell_format)

        # ✅ 2. Write Cost Type Groups with separate tables
        current_row = 6
        for cost_type, products in final_data.items():
            # Get cost_type name (assuming cost_type is a recordset)
            cost_type_name = cost_type.name if cost_type and hasattr(cost_type, 'name') else 'Undefined'

            # Cost Type Header (black color)
            sheet.write(current_row, 0, f"Cost Type: {cost_type_name}", cost_type_format)
            current_row += 1

            # Table Header
            col = 0
            sheet.write(current_row, col, 'Product', header_format)
            for idx, month in enumerate(sorted_months):
                sheet.write(current_row, col + 1 + idx, month, header_format)
            sheet.write(current_row, col + 1 + len(sorted_months), 'Total', header_format)
            current_row += 1

            # Prepare to calculate grand totals
            monthly_totals = defaultdict(float)
            grand_total = 0.0

            # Table Data
            for product_name, month_totals in products.items():
                row_total = 0.0
                sheet.write(current_row, 0, product_name, cell_format)
                for idx, month in enumerate(sorted_months):
                    val = month_totals.get(month, 0.0)
                    row_total += val
                    monthly_totals[month] += val
                    sheet.write(current_row, 1 + idx, val, money_format)
                sheet.write(current_row, 1 + len(sorted_months), row_total, money_format)
                grand_total += row_total
                current_row += 1

            # Add Total Row
            sheet.write(current_row, 0, 'TOTAL', total_label_format)
            for idx, month in enumerate(sorted_months):
                val = monthly_totals.get(month, 0.0)
                sheet.write(current_row, 1 + idx, val, total_format)
            sheet.write(current_row, 1 + len(sorted_months), grand_total, total_format)
            current_row += 2

        workbook.close()
        output.seek(0)

        # ✅ 3. Return attachment download link
        report_name = f"Budgeted_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        attachment = self.env['ir.attachment'].create({
            'name': report_name,
            'type': 'binary',
            'datas': base64.b64encode(output.read()),
            'res_model': 'budgeted.report.wizard',
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }

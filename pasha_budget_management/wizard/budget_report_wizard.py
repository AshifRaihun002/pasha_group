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

        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet('Budgeted Report')

        # Formats
        header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#DDEBF7',
            'border': 1,
            'align': 'center',
            'valign': 'vcenter'
        })
        cell_format = workbook.add_format({'border': 1})
        sn_format = workbook.add_format({'border': 1, 'align': 'center', 'valign': 'vcenter'})

        money_format = workbook.add_format({'num_format': '#,##0.00', 'border': 1})
        qty_format = workbook.add_format({'num_format': '#,##0.00', 'border': 1})
        title_format = workbook.add_format({'bold': True})
        group_header_format = workbook.add_format({'bold': True, 'font_color': 'black'})
        total_format = workbook.add_format({
            'bold': True,
            'bg_color': '#FCE4D6',
            'border': 1,
            'num_format': '#,##0.00',

        })
        total_qty_format = workbook.add_format({
            'bold': True,
            'bg_color': '#FCE4D6',
            'border': 1,
            'num_format': '#,##0.00'
        })
        total_label_format = workbook.add_format({
            'bold': True,
            'bg_color': '#FCE4D6',
            'border': 1,
            'align': 'center',
            'valign': 'vcenter'
        })

        # Column Widths
        sheet.set_column('A:A', 8)  # SL. NO.
        sheet.set_column('B:B', 30)  # Product
        for col_letter in ['C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P', 'Q', 'R']:
            sheet.set_column(f'{col_letter}:{col_letter}', 15)

        # Header Info
        budget = self.budget_id
        sheet.merge_range('A1:B1', 'Company Name:', title_format)
        sheet.merge_range('C1:D1', budget.company_id.display_name or '', cell_format)

        sheet.merge_range('A2:B2', 'Project Name:', title_format)
        sheet.merge_range('C2:D2', budget.project_id.display_name or '', cell_format)

        sheet.merge_range('A3:B3', 'Package Name:', title_format)
        sheet.merge_range('C3:D3', budget.name or '', cell_format)

        sheet.merge_range('A4:B4', 'Contract Date:', title_format)
        contract_date = budget.project_id.date_start.strftime('%d-%m-%Y') if budget.project_id.date_start else ''
        sheet.merge_range('C4:D4', contract_date, cell_format)

        sheet.merge_range('A5:B5', 'Last Date Of Delivery (100%):', title_format)
        delivery_date = budget.project_id.date.strftime('%d-%m-%Y') if budget.project_id.date else ''
        sheet.merge_range('C5:D5', delivery_date, cell_format)

        current_row = 7
        all_months = set()

        # === MATERIAL CONSUMPTION ===
        material_lines = self.budget_id.material_consumption_line_ids
        if self.project_id:
            material_lines = material_lines.filtered(lambda l: l.budget_id.project_id.id == self.project_id.id)

        grouped_material = defaultdict(list)
        for line in material_lines:
            grouped_material[line.item_origin].append(line)

        material_data = defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: {'qty': 0.0, 'amount': 0.0})))
        for item_origin, lines in grouped_material.items():
            for line in lines:
                if not line.from_date or not line.to_date:
                    continue
                product_name = line.product_id.display_name.strip() if line.product_id else 'Unknown Product'
                current = line.from_date.replace(day=1)
                end = line.to_date.replace(day=1)
                while current <= end:
                    month_label = current.strftime('%b-%Y')
                    material_data[item_origin][product_name][month_label]['qty'] += line.quantity
                    material_data[item_origin][product_name][month_label]['amount'] += line.subtotal
                    all_months.add(month_label)
                    if current.month == 12:
                        current = current.replace(year=current.year + 1, month=1)
                    else:
                        current = current.replace(month=current.month + 1)

        # === OTHER COSTS ===
        cost_lines = self.budget_id.other_cost_budgeted_line_ids
        if self.project_id:
            cost_lines = cost_lines.filtered(lambda l: l.budget_id.project_id.id == self.project_id.id)

        grouped_costs = defaultdict(list)
        for line in cost_lines:
            grouped_costs[line.cost_type].append(line)

        cost_data = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
        for cost_type, lines in grouped_costs.items():
            for line in lines:
                if not line.date_from or not line.date_to:
                    continue
                product_name = line.product_id.display_name.strip() if line.product_id else 'Unknown Product'
                current = line.date_from.replace(day=1)
                end = line.date_to.replace(day=1)
                while current <= end:
                    month_label = current.strftime('%b-%Y')
                    cost_data[cost_type][product_name][month_label] += line.subtotal
                    all_months.add(month_label)
                    if current.month == 12:
                        current = current.replace(year=current.year + 1, month=1)
                    else:
                        current = current.replace(month=current.month + 1)

        if not all_months:
            raise UserError("No budgeted lines with dates found.")

        sorted_months = sorted(all_months, key=lambda x: datetime.strptime(x, '%b-%Y'))

        # === MATERIAL TABLES ===
        for item_origin, products in material_data.items():
            sheet.write(current_row, 0, f"{item_origin.capitalize() or 'Undefined'} Materials Cost Budget", group_header_format)
            current_row += 1

            # Multi-level Header
            sheet.merge_range(current_row, 0, current_row + 1, 0, 'SL. NO.', header_format)
            sheet.merge_range(current_row, 1, current_row + 1, 1, 'Material Name', header_format)
            for idx, month in enumerate(sorted_months):
                start_col = 2 + idx * 2
                end_col = start_col + 1
                sheet.merge_range(current_row, start_col, current_row, end_col, month, header_format)
            total_qty_col = 2 + len(sorted_months) * 2
            total_amt_col = total_qty_col + 1
            sheet.merge_range(current_row, total_qty_col, current_row + 1, total_qty_col, 'Total Qty', header_format)
            sheet.merge_range(current_row, total_amt_col, current_row + 1, total_amt_col, 'Total Amt', header_format)

            # Second header row
            current_row += 1
            for idx, month in enumerate(sorted_months):
                start_col = 2 + idx * 2
                sheet.write(current_row, start_col, 'Qty', header_format)
                sheet.write(current_row, start_col + 1, 'Amount', header_format)

            current_row += 1

            monthly_totals = defaultdict(lambda: {'qty': 0.0, 'amount': 0.0})
            grand_qty = 0.0
            grand_amt = 0.0
            sl_no = 1

            for product, months in products.items():
                row_qty = 0.0
                row_amt = 0.0
                sheet.write(current_row, 0, sl_no, sn_format)
                sheet.write(current_row, 1, product, cell_format)
                for idx, month in enumerate(sorted_months):
                    qty = months[month]['qty']
                    amt = months[month]['amount']
                    sheet.write(current_row, 2 + idx * 2, qty, qty_format)
                    sheet.write(current_row, 3 + idx * 2, amt, money_format)
                    monthly_totals[month]['qty'] += qty
                    monthly_totals[month]['amount'] += amt
                    row_qty += qty
                    row_amt += amt
                sheet.write(current_row, total_qty_col, row_qty, qty_format)
                sheet.write(current_row, total_amt_col, row_amt, money_format)
                grand_qty += row_qty
                grand_amt += row_amt
                current_row += 1
                sl_no += 1

            # Totals row
            sheet.write(current_row, 0, '', total_label_format)
            sheet.write(current_row, 1, 'TOTAL', total_label_format)
            for idx, month in enumerate(sorted_months):
                sheet.write(current_row, 2 + idx * 2, monthly_totals[month]['qty'], total_qty_format)
                sheet.write(current_row, 3 + idx * 2, monthly_totals[month]['amount'], total_format)
            sheet.write(current_row, total_qty_col, grand_qty, total_qty_format)
            sheet.write(current_row, total_amt_col, grand_amt, total_format)
            current_row += 2

        # === COST TABLES ===
        for cost_type, products in cost_data.items():
            cost_type_name = cost_type.name if cost_type and hasattr(cost_type, 'name') else 'Undefined'
            sheet.write(current_row, 0, f"{cost_type_name.capitalize()} Budget", group_header_format)
            current_row += 1

            sheet.write(current_row, 0, 'SL. NO.', header_format)
            sheet.write(current_row, 1, 'Particulars', header_format)
            for idx, month in enumerate(sorted_months):
                sheet.write(current_row, 2 + idx, month, header_format)
            sheet.write(current_row, 2 + len(sorted_months), 'Total', header_format)
            current_row += 1

            monthly_totals = defaultdict(float)
            grand_total = 0.0
            sl_no = 1

            for product, months in products.items():
                row_total = 0.0
                sheet.write(current_row, 0, sl_no, sn_format)
                sheet.write(current_row, 1, product, cell_format)
                for idx, month in enumerate(sorted_months):
                    val = months[month]
                    sheet.write(current_row, 2 + idx, val, money_format)
                    monthly_totals[month] += val
                    row_total += val
                sheet.write(current_row, 2 + len(sorted_months), row_total, money_format)
                grand_total += row_total
                current_row += 1
                sl_no += 1

            # Totals row
            sheet.write(current_row, 0, '', total_label_format)
            sheet.write(current_row, 1, 'TOTAL', total_label_format)
            for idx, month in enumerate(sorted_months):
                sheet.write(current_row, 2 + idx, monthly_totals[month], total_format)
            sheet.write(current_row, 2 + len(sorted_months), grand_total, total_format)
            current_row += 2

        workbook.close()
        output.seek(0)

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

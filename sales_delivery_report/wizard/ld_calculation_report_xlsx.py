from odoo import models
from datetime import datetime
import math
from collections import defaultdict
from itertools import groupby

class LDReportXlsx(models.AbstractModel):
    _name = 'report.sales_delivery_report.ld_delivery_schedule_xlsx_report'
    _inherit = 'report.report_xlsx.abstract'
    _description = 'LD Delivery Report XLSX'

    def generate_xlsx_report(self, workbook, data, wizard):
        worksheet = workbook.add_worksheet("LD Report")

        company_id = wizard.company_id

        # Formats
        bold = workbook.add_format({'bold': True, 'text_wrap': True})
        center = workbook.add_format({'align': 'center', 'border': 1, 'text_wrap': True})
        right = workbook.add_format({'align': 'right', 'border': 1})
        money = workbook.add_format({'num_format': '$#,##0.00', 'border': 1, 'align': 'right'})
        date_format = workbook.add_format({'num_format': 'dd-mmm-yy', 'align': 'center', 'border': 1})
        arrival_date_format = workbook.add_format({'num_format': 'dd-mmm-yy', 'align': 'center', 'bg_color': '#FFFDD0', 'border': 1})
        header = workbook.add_format({'bold': True, 'bg_color': 'cyan', 'border': 1, 'align': 'center', 'text_wrap': True})
        section_header = workbook.add_format({'bold': True, 'bg_color': '#BDD7EE', 'border': 1, 'align': 'center'})

        row = 0
        worksheet.merge_range(row, 0, row, 9, "LD Calculation Report", bold)
        row += 1
        worksheet.write(row, 0, "Project ID or Package No:", bold)
        worksheet.write(row, 1, wizard.project_id.name)
        worksheet.write(row, 9, "Date:", bold)
        worksheet.write(row, 10, datetime.today().strftime("%d-%m-%Y"))
        row += 2

        worksheet.merge_range(row, 0, row, 4, "Contractual Details", section_header)
        worksheet.merge_range(row, 5, row, 10, "LD Details", section_header)
        row += 1

        headers = [
            "Delivery Schedule",
            "Contractual Qty(%-wise)",
            "Item",
            "Unit Price (USD)",
            "Delivery Date(Last Date of Delivery)",
            "Warehouse Arrival Date",
            "Delay Days",
            "Delivered Qty",
            "Total LD Amount in USD",
            "Chalnan No",
            "Warehouse Name"
        ]
        for col, h in enumerate(headers):
            worksheet.write(row, col, h, header)
            worksheet.set_column(col, col, 13)
        worksheet.set_column(0, 0, 23)
        worksheet.set_column(2, 2, 26)
        worksheet.set_column(6, 6, 23)
        worksheet.set_column(9, 9, 23)
        worksheet.set_column(10, 10, 23)

        worksheet.set_row(row, 27)
        row += 1

        total_grand_qty = 0
        total_grand_ld = 0.0

        for product in wizard.product_ids:
            variant_rows = []
            so_lines = self.env['sale.order.line'].search([
                ('order_id.project_id', '=', wizard.project_id.id),
                ('product_id', '=', product.id),
                ('order_id.state', 'in', ['sale', 'done']),
                ('order_id.company_id', '=', company_id.id),
            ])

            for line in so_lines:
                sched_lines = line.order_id.sale_delivery_schedule_line_ids.sorted('delivery_date')
                delivered_qty_accum = 0

                for sched in sched_lines:
                    split_qty = line.product_uom_qty * (sched.percentage / 100)
                    fractional, _ = math.modf(split_qty)
                    sched_qty = math.ceil(split_qty) if fractional > 0.5 else round(split_qty)

                    delivery_date = sched.delivery_date
                    origin = line.order_id.name
                    price_unit = line.price_unit

                    pickings = self.env['stock.picking'].search([
                        ('origin', '=', origin),
                        ('state', '=', 'done'),
                        ('move_ids_without_package.product_id', '=', product.id)
                    ], order='date_done')

                    schedule_str = f"{sched.percentage or 0:.0f}%-{sched.weeks or 0}W - ({delivery_date.strftime('%d-%b-%y')})"
                    remaining_sched_qty = sched_qty
                    for picking in pickings:
                        if remaining_sched_qty <= 0:
                            break
                        move_lines = picking.move_ids_without_package.filtered(lambda l: l.product_id == product)
                        qty_available = sum(move_lines.mapped('quantity'))
                        if qty_available <= 0:
                            continue
                        qty_to_consume = min(qty_available, remaining_sched_qty)
                        date_done = picking.date_done.date()
                        delay_days = max(0, (date_done - delivery_date).days)
                        ld_amount = round(0.00075 * delay_days * price_unit * qty_to_consume, 2)

                        variant_rows.append({
                            'schedule_str': schedule_str,
                            'contractual_qty': sched_qty,
                            'item': product.display_name,
                            'unit_price': price_unit,
                            'delivery_date': delivery_date,
                            'arrival_date': date_done,
                            'delay_days': delay_days,
                            'delivered_qty': qty_to_consume,
                            'ld_amount': ld_amount,
                            'challan_ref': picking.challan_ref if picking.challan_ref else '',
                            'warehouse': picking.picking_type_id.warehouse_id.name or ''
                        })
                        remaining_sched_qty -= qty_to_consume

            # Group rows by schedule string for merging

            for key, group in groupby(variant_rows, key=lambda x: x['schedule_str']):
                group_list = list(group)
                row_start = row
                for line in group_list:
                    worksheet.write(row, 2, line['item'], center)
                    worksheet.write_number(row, 3, line['unit_price'], money)
                    worksheet.write_datetime(row, 4, line['delivery_date'], date_format)
                    worksheet.write_datetime(row, 5, line['arrival_date'], arrival_date_format)
                    worksheet.write_number(row, 6, line['delay_days'], center)
                    worksheet.write_number(row, 7, line['delivered_qty'], right)
                    worksheet.write_number(row, 8, line['ld_amount'], money)
                    worksheet.write(row, 9, line['challan_ref'], center)
                    worksheet.write(row, 10, line['warehouse'], center)
                    row += 1

                if len(group_list) > 1:
                    worksheet.merge_range(row_start, 0, row - 1, 0, key, center)
                    worksheet.merge_range(row_start, 1, row - 1, 1, group_list[0]['contractual_qty'], right)
                else:
                    worksheet.write(row_start, 0, key, center)
                    worksheet.write_number(row_start, 1, group_list[0]['contractual_qty'], right)

            # Subtotal per variant
            variant_total_qty = sum(r['delivered_qty'] for r in variant_rows)
            variant_total_ld = sum(r['ld_amount'] for r in variant_rows)
            worksheet.write(row, 6, f"Subtotal: {product.display_name}", bold)
            worksheet.write_number(row, 7, variant_total_qty, bold)
            worksheet.write_number(row, 8, variant_total_ld, money)
            worksheet.set_row(row, 27)
            row += 1

            total_grand_qty += variant_total_qty
            total_grand_ld += variant_total_ld

        worksheet.write(row, 6, "Grand Total", bold)
        worksheet.write_number(row, 7, total_grand_qty, bold)
        worksheet.write_number(row, 8, total_grand_ld, money)

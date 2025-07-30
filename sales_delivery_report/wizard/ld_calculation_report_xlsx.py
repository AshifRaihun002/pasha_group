from odoo import models
from datetime import datetime
import math


class LDReportXlsx(models.AbstractModel):
    _name = 'report.sales_delivery_report.ld_delivery_schedule_xlsx_report'
    _inherit = 'report.report_xlsx.abstract'
    _description = 'LD Delivery Report XLSX'

    def generate_xlsx_report(self, workbook, data, wizard):
        worksheet = workbook.add_worksheet("LD Report")

        company_id = wizard.company_id

        # Formats
        bold = workbook.add_format({'bold': True})
        center = workbook.add_format({'align': 'center', 'border': 1, 'text_wrap': True})
        right = workbook.add_format({'align': 'right', 'border': 1})
        money = workbook.add_format({'num_format': '$#,##0.00', 'border': 1, 'align': 'right'})
        date_format = workbook.add_format({'num_format': 'dd-mmm-yy', 'align': 'center', 'border': 1})
        arrival_date_format = workbook.add_format({
            'num_format': 'dd-mmm-yy',
            'align': 'center',
            'bg_color': '#FFFDD0',
            'border': 1
        })
        header = workbook.add_format({
            'bold': True,
            'bg_color': 'cyan',
            'border': 1,
            'align': 'center',
            'text_wrap': True
        })
        section_header = workbook.add_format({
            'bold': True,
            'bg_color': '#BDD7EE',
            'border': 1,
            'align': 'center'
        })

        # Sheet title and headers
        row = 0
        worksheet.merge_range(row, 0, row, 9, "LD Calculation Report", bold)
        row += 1
        worksheet.write(row, 0, "Project ID or Package No:", bold)
        worksheet.write(row, 1, wizard.project_id.name)
        worksheet.write(row, 8, "Date:", bold)
        worksheet.write(row, 9, datetime.today().strftime("%d-%m-%Y"))
        row += 2

        worksheet.merge_range(row, 0, row, 4, "Contractual Details", section_header)
        worksheet.merge_range(row, 5, row, 9, "LD Details", section_header)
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
            "Warehouse Name"
        ]
        for col, h in enumerate(headers):
            worksheet.write(row, col, h, header)
            worksheet.set_column(col, col, 13)
        worksheet.set_column(0, 0, 25)
        worksheet.set_column(2, 2, 28)
        worksheet.set_column(9, 9, 25)
        worksheet.set_row(row, 27)
        row += 1

        total_qty = 0
        total_ld = 0.0

        for product in wizard.product_ids:
            so_lines = self.env['sale.order.line'].search([
                ('order_id.project_id', '=', wizard.project_id.id),
                ('product_id', '=', product.id),
                ('order_id.state', 'in', ['sale', 'done']),
                ('order_id.company_id', '=', company_id.id),
            ])

            for line in so_lines:
                sched_lines = line.order_id.sale_delivery_schedule_line_ids.sorted('delivery_date')
                full_delivered_qty = 0

                pickings = self.env['stock.picking'].search([
                    ('origin', '=', line.order_id.name),
                    ('state', '=', 'done'),
                    ('move_ids_without_package.product_id', '=', product.id)
                ], order='date_done')

                picking_moves = []
                for picking in pickings:
                    for move_line in picking.move_ids_without_package.filtered(lambda l: l.product_id == product):
                        picking_moves.append({
                            'date_done': picking.date_done.date(),
                            'qty': move_line.quantity,
                            'warehouse': picking.picking_type_id.warehouse_id.name or ''
                        })

                sched_data = []
                for sched in sched_lines:
                    split_qty = line.product_uom_qty * (sched.percentage / 100)
                    fractional, _ = math.modf(split_qty)
                    sched_qty = math.ceil(split_qty) if fractional > 0.5 else round(split_qty)
                    sched_data.append({
                        'schedule_str': f"{sched.percentage or 0:.0f}%-{sched.weeks or 0}W - ({sched.delivery_date.strftime('%d-%b-%y')})",
                        'contractual_qty': sched_qty,
                        'delivery_date': sched.delivery_date,
                        'item': product.display_name,
                        'unit_price': line.price_unit
                    })

                for sched in sched_data:
                    delivered_block_qty = 0
                    ld_block_rows = []
                    remaining_qty = sched['contractual_qty']

                    while picking_moves and remaining_qty > 0:
                        move = picking_moves[0]
                        used_qty = min(move['qty'], remaining_qty)
                        delay_days = max(0, (move['date_done'] - sched['delivery_date']).days)
                        ld_amount = round(0.00075 * delay_days * sched['unit_price'] * used_qty, 2)

                        ld_block_rows.append({
                            'arrival_date': move['date_done'],
                            'delay_days': delay_days,
                            'delivered_qty': used_qty,
                            'ld_amount': ld_amount,
                            'warehouse': move['warehouse']
                        })

                        delivered_block_qty += used_qty
                        remaining_qty -= used_qty
                        move['qty'] -= used_qty

                        if move['qty'] == 0:
                            picking_moves.pop(0)

                    start_row = row
                    for d in ld_block_rows:
                        worksheet.write(row, 2, sched['item'], center)
                        worksheet.write_number(row, 3, sched['unit_price'], money)
                        worksheet.write_datetime(row, 4, sched['delivery_date'], date_format)
                        worksheet.write_datetime(row, 5, d['arrival_date'], arrival_date_format)
                        worksheet.write_number(row, 6, d['delay_days'], center)
                        worksheet.write_number(row, 7, d['delivered_qty'], right)
                        worksheet.write_number(row, 8, d['ld_amount'], money)
                        worksheet.write(row, 9, d['warehouse'], center)

                        total_qty += d['delivered_qty']
                        total_ld += d['ld_amount']
                        row += 1

                    if ld_block_rows:
                        if len(ld_block_rows) > 1:
                            worksheet.merge_range(start_row, 0, row - 1, 0, sched['schedule_str'], center)
                            worksheet.merge_range(start_row, 1, row - 1, 1, sched['contractual_qty'], right)
                        else:
                            worksheet.write(start_row, 0, sched['schedule_str'], center)
                            worksheet.write_number(start_row, 1, sched['contractual_qty'], right)

        # Subtotal row
        worksheet.write(row, 6, "Sub-Total", bold)
        worksheet.write_number(row, 7, total_qty, bold)
        worksheet.write_number(row, 8, total_ld, money)

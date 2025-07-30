# -*- coding: utf-8 -*-

from odoo import models
import logging

_logger = logging.getLogger(__name__)


class SalesCollectionExcelReport(models.AbstractModel):
    _name = 'report.sales_delivery_report.sales_collection_excel_report'
    _inherit = 'report.report_xlsx.abstract'
    _description = 'Sales Collection Excel Report'

    def generate_xlsx_report(self, workbook, data, objs):
        """Generate Excel report for sales collection"""

        # Get report data
        wizard = objs
        report_data = wizard._get_sales_collection_data()

        # Create worksheet
        sheet = workbook.add_worksheet('Sales Collection Report')

        # Define formats
        title_format = workbook.add_format({
            'bold': True,
            'font_size': 16,
            'align': 'center',
            'valign': 'vcenter',
            'bg_color': '#D7E4BC',
            'border': 1
        })

        header_format = workbook.add_format({
            'bold': True,
            'font_size': 11,
            'align': 'center',
            'valign': 'vcenter',
            'bg_color': '#FFC000',
            'border': 1,
            'text_wrap': True
        })

        cell_format = workbook.add_format({
            'font_size': 10,
            'border': 1,
            'align': 'left',
            'valign': 'vcenter'
        })

        number_format = workbook.add_format({
            'font_size': 10,
            'border': 1,
            'align': 'right',
            'valign': 'vcenter',
            'num_format': '#,##0'
        })

        date_format = workbook.add_format({
            'font_size': 10,
            'border': 1,
            'align': 'center',
            'valign': 'vcenter',
            'num_format': 'dd.mm.yy'
        })

        # Set column widths
        sheet.set_column('A:A', 8)   # Sl. no
        sheet.set_column('B:B', 25)  # Client Name
        sheet.set_column('C:C', 20)  # Description
        sheet.set_column('D:D', 15)  # Sale Amount
        sheet.set_column('E:E', 18)  # Collection Amount
        sheet.set_column('F:F', 15)  # Collection Date
        sheet.set_column('G:G', 15)  # Due Amount
        sheet.set_column('H:H', 25)  # Remarks
        sheet.set_column('I:I', 20)  # Sales Person Name

        # Write date header
        date_from_str = wizard.date_from.strftime('%b-%d') if wizard.date_from else ''
        date_to_str = wizard.date_to.strftime('%b-%d') if wizard.date_to else ''
        date_header = f"Date: {wizard.date_to.strftime('%B %d, %Y')}" if wizard.date_to else "Date: "

        sheet.write(0, 0, date_header, cell_format)

        # Calculate total amount for top right
        total_amount = sum([item['sale_amount'] for item in report_data])
        sheet.write(0, 7, total_amount, number_format)

        # Write report title
        report_title = f"Sales and Collection report {date_from_str} to {date_to_str}"
        sheet.merge_range('A3:I3', report_title, title_format)

        # Write headers
        headers = [
            'Sl. no',
            'Client Name',
            'Description of items',
            'Sale Amount in Tk.',
            'Collection Amount in Tk',
            'Collection Date',
            'Due Amount in Tk',
            'Remarks',
            'Sales Person Name'
        ]

        for col, header in enumerate(headers):
            sheet.write(4, col, header, header_format)

        # Write data rows
        row = 5
        total_sale_amount = 0
        total_collection_amount = 0
        total_due_amount = 0

        # Group data by status/category if needed
        work_orders = []
        achievements = []

        for item in report_data:
            if item['state'] in ['sale', 'done']:
                if item['due_amount'] > 0:
                    work_orders.append(item)
                else:
                    achievements.append(item)

        # Write "Work order in Hand" section
        if work_orders:
            sheet.write(row, 0, 'Work order in Hand', header_format)
            row += 1

            for idx, item in enumerate(work_orders, 1):
                sheet.write(row, 0, idx, cell_format)
                sheet.write(row, 1, item['client_name'], cell_format)
                sheet.write(row, 2, item['description'], cell_format)
                sheet.write(row, 3, item['sale_amount'], number_format)
                sheet.write(row, 4, item['collection_amount'], number_format)

                if item['collection_date']:
                    if isinstance(item['collection_date'], str):
                        sheet.write(row, 5, item['collection_date'], cell_format)
                    else:
                        sheet.write(row, 5, item['collection_date'], date_format)
                else:
                    sheet.write(row, 5, '', cell_format)

                sheet.write(row, 6, item['due_amount'], number_format)
                sheet.write(row, 7, item['remarks'], cell_format)
                sheet.write(row, 8, item['salesperson'], cell_format)
                row += 1

                total_sale_amount += item['sale_amount']
                total_collection_amount += item['collection_amount']
                total_due_amount += item['due_amount']

            # Write subtotal for work orders
            sheet.write(row, 2, 'Total amount in Tk.', header_format)
            sheet.write(row, 3, sum([item['sale_amount'] for item in work_orders]), number_format)
            sheet.write(row, 4, sum([item['collection_amount'] for item in work_orders]), number_format)
            sheet.write(row, 6, sum([item['due_amount'] for item in work_orders]), number_format)
            row += 2

        # Write "Sales and Collection achievement" section
        if achievements:
            sheet.write(row, 0, 'Sales and Collection achievement', header_format)
            row += 1

            for idx, item in enumerate(achievements, 1):
                sheet.write(row, 0, len(work_orders) + idx, cell_format)
                sheet.write(row, 1, item['client_name'], cell_format)
                sheet.write(row, 2, item['description'], cell_format)
                sheet.write(row, 3, item['sale_amount'], number_format)
                sheet.write(row, 4, item['collection_amount'], number_format)

                if item['collection_date']:
                    if isinstance(item['collection_date'], str):
                        sheet.write(row, 5, item['collection_date'], cell_format)
                    else:
                        sheet.write(row, 5, item['collection_date'], date_format)
                else:
                    sheet.write(row, 5, '', cell_format)

                sheet.write(row, 6, item['due_amount'], number_format)
                sheet.write(row, 7, item['remarks'], cell_format)
                sheet.write(row, 8, item['salesperson'], cell_format)
                row += 1

            # Write subtotal for achievements
            sheet.write(row, 2, 'Total amount in Tk.', header_format)
            sheet.write(row, 3, sum([item['sale_amount'] for item in achievements]), number_format)
            sheet.write(row, 4, sum([item['collection_amount'] for item in achievements]), number_format)
            sheet.write(row, 6, sum([item['due_amount'] for item in achievements]), number_format)
            row += 2

        # Write grand total
        sheet.write(row, 2, 'Grand Total amount in Tk.', header_format)
        sheet.write(row, 3, total_sale_amount, number_format)
        sheet.write(row, 4, total_collection_amount, number_format)
        sheet.write(row, 6, total_due_amount, number_format)

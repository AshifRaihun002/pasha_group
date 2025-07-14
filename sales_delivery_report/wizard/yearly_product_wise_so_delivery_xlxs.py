from odoo import models
from datetime import datetime
import io
import xlsxwriter

class ProductYearlyDeliveryReportXLSX(models.AbstractModel):
    _name = 'sales_delivery_report.yearly_product_wise_so_delivery_xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, wizard):
        report_data = wizard.get_detailed_report_data()
        worksheet = workbook.add_worksheet("Yearly Delivery Report")
        company = report_data['company']

        # Formatting
        header_format = workbook.add_format({'bold': True, 'align': 'center', 'bg_color': '#85f2ef', 'border': 1})
        title_format = workbook.add_format({'bold': True, 'font_size': 14, 'align': 'center'})
        center_format = workbook.add_format({'align': 'center', 'border': 1})
        number_format = workbook.add_format({'align': 'right', 'border': 1})

        # Company & Report Title
        worksheet.merge_range('A1:D1', company.name, title_format)
        worksheet.merge_range('A2:D2', 'Completed Project\'s Delivery Report', title_format)
        worksheet.write('A3', 'Project:', header_format)
        worksheet.write('B3', report_data['project'])

        # Headers
        worksheet.write('A5', 'Product', header_format)
        for col, year in enumerate(report_data['years'], start=1):
            worksheet.write(4, col, year, header_format)

        row = 5
        for product in report_data['products']:
            worksheet.write(row, 0, product.display_name, center_format)
            for col, year in enumerate(report_data['years'], start=1):
                worksheet.write(row, col, report_data['report_data'][product][year], number_format)
            row += 1

        worksheet.set_column(0, 0, 30)
        worksheet.set_column(1, len(report_data['years']), 18)

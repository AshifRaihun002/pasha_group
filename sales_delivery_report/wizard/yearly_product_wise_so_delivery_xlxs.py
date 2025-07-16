from odoo import models
from collections import defaultdict

class ProductYearlyDeliveryReportXLSX(models.AbstractModel):
    _name = 'report.sales_delivery_report.yearly_so_delivery_xlsx'
    _description = 'Product wise Delivery xlxs reports'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, wizard):
        report_data = data['report_data']
        company = data['company']

        worksheet = workbook.add_worksheet("Yearly Delivery Report")
        worksheet_2 = workbook.add_worksheet("test Delivery Report")

        title_format = workbook.add_format({
            'bold': True, 'font_size': 14, 'align': 'center', 'valign': 'vcenter'})
        company_title_format = workbook.add_format({
            'bold': True, 'font_size': 14, 'align': 'center', 'valign': 'vcenter', 'bg_color': '#FF474C'})
        header_format = workbook.add_format({
            'bold': True, 'align': 'center', 'valign': 'vcenter',
            'bg_color': '#d3d3d3', 'border': 1, 'text_wrap': True, 'bg_color': 'cyan'})
        center_format = workbook.add_format({
            'align': 'center', 'valign': 'vcenter', 'border': 1})
        number_format = workbook.add_format({
            'align': 'right', 'valign': 'vcenter', 'border': 1})
        total_format = workbook.add_format({
            'bold': True, 'align': 'right', 'valign': 'vcenter',
            'border': 1, 'bg_color': '#dff0d8'})

        worksheet.set_column(0, 0, 10)  # Year
        worksheet.set_column(1, 1, 30)  # Product
        worksheet.set_column(2, 2, 30)  # Project
        worksheet.set_column(3, 4, 20)  # Contract + Last Delivery
        worksheet.set_column(5, 8, 20)  # Quantity columns

        worksheet.merge_range(0, 0, 0, 8, company, company_title_format)
        worksheet.merge_range(1, 0, 1, 8, "Completed Project's Delivery Report", title_format)

        headers = [
            'Year', 'Product Name', 'Project Name', 'Contract Date',
            'Last Date of Delivery as Per Contract',
            'Contract Qty', 'Inspection Completed', 'Delivered', 'Remaining Qty for Delivery'
        ]
        for col, header in enumerate(headers):
            worksheet.write(3, col, header, header_format)
        worksheet.set_row(3, 25)

        row = 4
        total_contract = total_delivered = total_remaining = 0

        for year, product_map in report_data.items():
            for product_name, project_lines in product_map.items():
                line_count = len(project_lines)
                start_row = row

                for line in project_lines:
                    # Columns with no merge
                    worksheet.write(row, 2, line['project_name'], center_format)
                    worksheet.write(row, 3, line['contract_date'], center_format)
                    worksheet.write(row, 4, line['last_delivery_date'], center_format)
                    worksheet.write(row, 5, line['contract_qty'], number_format)
                    worksheet.write(row, 6, line['inspection_completed'], number_format)
                    worksheet.write(row, 7, line['delivered'], number_format)
                    worksheet.write(row, 8, line['remaining_qty'], number_format)

                    total_contract += line['contract_qty']
                    total_delivered += line['delivered']
                    total_remaining += line['remaining_qty']
                    row += 1

                if line_count > 1:
                    worksheet.merge_range(start_row, 0, start_row + line_count - 1, 0, year, center_format)
                    worksheet.merge_range(start_row, 1, start_row + line_count - 1, 1, product_name, center_format)
                else:
                    worksheet.write(start_row, 0, year, center_format)
                    worksheet.write(start_row, 1, product_name, center_format)


        worksheet.write(row, 0, 'Total', total_format)
        worksheet.merge_range(row, 1, row, 4, '', total_format)
        worksheet.write(row, 5, total_contract, total_format)
        worksheet.write(row, 6, total_delivered, total_format)
        worksheet.write(row, 7, total_delivered, total_format)
        worksheet.write(row, 8, total_remaining, total_format)

from odoo import models
from collections import defaultdict

class ProjectWiseDeliveryReportXLSX(models.AbstractModel):
    _name = 'report.sales_delivery_report.yearly_so_delivery_xlsx'
    _description = 'Project wise Product Delivery Report XLSX'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, wizard):
        report_data = data['report_data']
        company = data['company']
        product_unit_id = data['product_unit_id']

        worksheet = workbook.add_worksheet("Completed (Yearly) Delivery Report")
        ongoing_worksheet_2 = workbook.add_worksheet("Ongoing Project")
        summary_worksheet_3 = workbook.add_worksheet("Summary Project")

        title_format = workbook.add_format({
            'bold': True, 'font_size': 14, 'align': 'center', 'valign': 'vcenter'})
        company_title_format = workbook.add_format({
            'bold': True, 'font_size': 14, 'align': 'center', 'valign': 'vcenter', 'bg_color': '#FF474C'})
        header_format = workbook.add_format({
            'bold': True, 'align': 'center', 'valign': 'vcenter',
            'border': 1, 'text_wrap': True, 'bg_color': 'cyan'})
        center_format = workbook.add_format({
            'align': 'center', 'valign': 'vcenter', 'border': 1})
        number_format = workbook.add_format({
            'align': 'right', 'valign': 'vcenter', 'border': 1})
        total_format = workbook.add_format({
            'bold': True, 'align': 'right', 'valign': 'vcenter',
            'border': 1, 'bg_color': '#dff0d8'})

        worksheet.set_column(0, 0, 10)  # Year
        worksheet.set_column(1, 1, 30)  # Project
        worksheet.set_column(2, 2, 30)  # Product
        worksheet.set_column(3, 4, 20)
        worksheet.set_column(5, 8, 20)

        headers = [
            'Year', 'Package No (Project)', 'Product Name',
            'Last Date of Delivery (Per Contract)',
            'Contract Qty', 'Inspection Completed', 'Delivered', 'Remaining Qty for Delivery'
        ]
        # 'Contract Date',
        worksheet.merge_range(0, 0, 0, len(headers), company, company_title_format)
        worksheet.merge_range(1, 0, 1, len(headers), "Completed Project's Delivery Report", title_format)
        worksheet.set_row(3, 27)
        for col, header in enumerate(headers):
            worksheet.write(3, col, header, header_format)

        row = 4
        total_contract = total_delivered = total_remaining = total_inspection_completed = 0

        # Group by Project → Product
        for year, project_map in report_data.items():
            for project_name, product_lines in project_map.items():
                filtered_lines = [
                    line for line in product_lines if line['remaining_qty'] <= 0 and line['contract_qty'] > 0
                ]
                if not filtered_lines:
                    continue

                start_row = row
                line_count = 0

                for line in filtered_lines:
                    worksheet.write(row, 2, line['product_name'], center_format)
                    # worksheet.write(row, 3, line['contract_date'], center_format)
                    worksheet.write(row, 3, line['last_delivery_date'], center_format)
                    worksheet.write(row, 4, line['contract_qty'], number_format)
                    worksheet.write(row, 5, line['inspection_completed'], number_format)
                    worksheet.write(row, 6, line['delivered'], number_format)
                    worksheet.write(row, 7, line['remaining_qty'], number_format)

                    total_contract += line['contract_qty']
                    total_inspection_completed += line['inspection_completed']
                    total_delivered += line['delivered']
                    total_remaining += line['remaining_qty']

                    row += 1
                    line_count += 1

                # Merge year & project columns
                if line_count > 1:
                    worksheet.merge_range(start_row, 0, start_row + line_count - 1, 0, year, center_format)
                    worksheet.merge_range(start_row, 1, start_row + line_count - 1, 1, project_name, center_format)
                else:
                    worksheet.write(start_row, 0, year, center_format)
                    worksheet.write(start_row, 1, project_name, center_format)

        worksheet.write(row, 0, 'Total', total_format)
        worksheet.merge_range(row, 1, row, 3, '', total_format)
        worksheet.write(row, 4, total_contract, total_format)
        worksheet.write(row, 5, total_inspection_completed, total_format)
        worksheet.write(row, 6, total_delivered, total_format)
        worksheet.write(row, 7, total_remaining, total_format)


        # Ongoing Project Report

        ongoing_worksheet_2.set_column(0, 0, 30)
        ongoing_worksheet_2.set_column(1, 1, 30)
        ongoing_worksheet_2.set_column(2, 4, 20)
        ongoing_worksheet_2.set_column(4, 7, 20)

        ongoing_headers = [
            'Package No (Project)', 'Product Name',
            'Last Date of Delivery 50%', 'Last Date of Delivery 100%',
            'Contract Qty', 'Inspection Completed', 'Delivered', 'Remaining Qty'
        ]
        # 'Contract Date',

        ongoing_worksheet_2.merge_range(0, 0, 0, len(ongoing_headers), company, company_title_format)
        ongoing_worksheet_2.merge_range(1, 0, 1, len(ongoing_headers), "Ongoing Project's Delivery Report", title_format)

        ongoing_worksheet_2.set_row(3, 27)

        for col, header in enumerate(ongoing_headers):
            ongoing_worksheet_2.write(3, col, header, header_format)

        ongoing_row = 4
        ongoing_total_contract = ongoing_total_delivered = ongoing_total_remaining = ongoing_total_inspection_completed = 0

        for year, project_map in report_data.items():
            for project_name, product_lines in project_map.items():
                filtered_lines = [
                    line for line in product_lines if line['remaining_qty'] > 0 and line['contract_qty'] > 0
                ]
                if not filtered_lines:
                    continue

                start_row = ongoing_row
                line_count = 0

                for line in filtered_lines:
                    ongoing_worksheet_2.write(ongoing_row, 1, line['product_name'], center_format)
                    # ongoing_worksheet_2.write(ongoing_row, 2, line['contract_date'], center_format)
                    ongoing_worksheet_2.write(ongoing_row, 2, line['last_delivery_date'], center_format)
                    ongoing_worksheet_2.write(ongoing_row, 3, line['last_delivery_date_100'], center_format)
                    ongoing_worksheet_2.write(ongoing_row, 4, line['contract_qty'], number_format)
                    ongoing_worksheet_2.write(ongoing_row, 5, line['inspection_completed'], number_format)
                    ongoing_worksheet_2.write(ongoing_row, 6, line['delivered'], number_format)
                    ongoing_worksheet_2.write(ongoing_row, 7, line['remaining_qty'], number_format)

                    ongoing_total_contract += line['contract_qty']
                    ongoing_total_delivered += line['delivered']
                    ongoing_total_inspection_completed += line['inspection_completed']
                    ongoing_total_remaining += line['remaining_qty']

                    ongoing_row += 1
                    line_count += 1

                # Merge Project column
                if line_count > 1:
                    ongoing_worksheet_2.merge_range(start_row, 0, start_row + line_count - 1, 0, project_name, center_format)
                else:
                    ongoing_worksheet_2.write(start_row, 0, project_name, center_format)

        ongoing_worksheet_2.write(ongoing_row, 0, f'Ongoing Total ({product_unit_id})' if product_unit_id else 'Ongoing Total', total_format)
        ongoing_worksheet_2.merge_range(ongoing_row, 1, ongoing_row, 3, '', total_format)
        ongoing_worksheet_2.write(ongoing_row, 4, ongoing_total_contract, total_format)
        ongoing_worksheet_2.write(ongoing_row, 5, ongoing_total_inspection_completed, total_format)
        ongoing_worksheet_2.write(ongoing_row, 6, ongoing_total_delivered, total_format)
        ongoing_worksheet_2.write(ongoing_row, 7, ongoing_total_remaining, total_format)


        # Summary Report
        summary_worksheet_3.set_column(0, 4, 25)
        summary_worksheet_3.merge_range(0, 0, 0, 4, company, company_title_format)
        summary_worksheet_3.merge_range(1, 0, 1, 4, "Summary Project's Delivery Report", title_format)

        summary_headers = [
            'Report Type', 'Contract Qty', 'Inspection Completed', 'Delivered', 'Remaining Qty'
        ]
        summary_worksheet_3.set_row(3, 27)

        for col, header in enumerate(summary_headers):
            summary_worksheet_3.write(3, col, header, header_format)

        summary_row = 4
        summary_worksheet_3.write(summary_row, 0, "Completed Projects", center_format)
        summary_worksheet_3.write(summary_row, 1, total_contract, number_format)
        summary_worksheet_3.write(summary_row, 2, total_inspection_completed, number_format)
        summary_worksheet_3.write(summary_row, 3, total_delivered, number_format)
        summary_worksheet_3.write(summary_row, 4, total_remaining, number_format)

        summary_row += 1
        summary_worksheet_3.write(summary_row, 0, "Ongoing Projects", center_format)
        summary_worksheet_3.write(summary_row, 1, ongoing_total_contract, number_format)
        summary_worksheet_3.write(summary_row, 2, ongoing_total_inspection_completed, number_format)
        summary_worksheet_3.write(summary_row, 3, ongoing_total_delivered, number_format)
        summary_worksheet_3.write(summary_row, 4, ongoing_total_remaining, number_format)

        summary_row += 1
        summary_worksheet_3.write(summary_row, 0, "Grand Total", total_format)
        summary_worksheet_3.write(summary_row, 1, total_contract + ongoing_total_contract, total_format)
        summary_worksheet_3.write(summary_row, 2, total_inspection_completed + ongoing_total_inspection_completed, total_format)
        summary_worksheet_3.write(summary_row, 3, total_delivered + ongoing_total_delivered, total_format)
        summary_worksheet_3.write(summary_row, 4, total_remaining + ongoing_total_remaining, total_format)

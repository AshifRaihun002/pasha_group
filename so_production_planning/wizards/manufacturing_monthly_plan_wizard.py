# -*- coding: utf-8 -*-
import io
import base64
import xlsxwriter
from calendar import month_name
from datetime import date, timedelta
from collections import defaultdict

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class ManufacturingMonthlyPlanWizard(models.TransientModel):
    _name = 'manufacturing.monthly.plan.wizard'
    _description = 'Manufacturing Monthly Plan'

    from_date = fields.Date(string="From Date", required=True)
    to_date = fields.Date(string="To Date", required=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, default=lambda self: self.env.company)

    def _prepare_manufacturing_monthly_plan_data(self):
        # Domain
        domain = [
            ('from_date', '>=', self.from_date),
            ('to_date', '<=', self.to_date),

        ]
        if self.company_id:
            domain.append(('planning_id.company_id', '=', self.company_id.id))

        lines = self.env['so.production.planning.line'].sudo().search(domain, order='product_id')
        if not lines:
            raise UserError("No planning lines found in the selected date range.")

        return lines

    def generate_xlsx(self):
        data = self._prepare_manufacturing_monthly_plan_data()
        # Process the data to prepare the sheet data
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})

        self.generate_xlsx_report(workbook, data)

        workbook.close()
        output.seek(0)
        # Remove this line: output.read()  # This consumes the buffer!
        attachment_id = self.env['ir.attachment'].create([{
            'name': f"{_('Manufacturing Monthly Plan Report')}.xlsx",  # Add .xlsx extension
            'datas': base64.encodebytes(output.getvalue())
        }])
        return {
            "type": "ir.actions.act_url",
            "url": f"/web/content/{attachment_id.id}",
            "target": "download",
        }

    def get_week_of_month(self, dt):
        """Return week number (1–4) in month for a date"""
        first_day = dt.replace(day=1)
        adjusted_dom = dt.day + first_day.weekday()
        return int((adjusted_dom - 1) / 7) + 1

    def generate_xlsx_report(self, workbook, lines):
        # 📊 Data structure: product_id → {(month, week): qty, …}
        product_data = defaultdict(lambda: defaultdict(float))
        product_meta = {}  # product_id → (order_qty, NOA date, last delivery date)

        months_set = set()

        for line in lines:
            current = line.from_date
            while current <= line.to_date:
                month_key = f"{month_name[current.month]} {current.year}"
                months_set.add(month_key)
                week = self.get_week_of_month(current)
                product_data[line.product_id.id][(month_key, week)] += line.target_quantity / (
                        (line.to_date - line.from_date).days + 1)
                current += timedelta(days=1)

            # 📊 Compute total planned qty for each product across all relevant plannings
            planning_ids = lines.mapped('planning_id').ids
            planned_products = self.env['so.production.planning'].sudo().browse(planning_ids).mapped('planned_product_ids')

            planned_qty_by_product = defaultdict(float)
            for planned in planned_products:
                planned_qty_by_product[planned.product_id.id] += planned.quantity

            # store meta info per product
            meta = product_meta.get(line.product_id.id)
            if meta:
                # update NOA and Last Delivery dates if needed
                meta['noa_date'] = min(meta['noa_date'], line.from_date)
                meta['last_delivery'] = max(meta['last_delivery'], line.to_date)
            else:
                product_meta[line.product_id.id] = {
                    'name': line.product_id.display_name,
                    'order_qty': planned_qty_by_product.get(line.product_id.id, 0.0),
                    'noa_date': line.from_date,
                    'last_delivery': line.to_date,
                }

        months = sorted(months_set, reverse=True)
        sheet = workbook.add_worksheet("Manufacturing Plan")

        # Format definitions
        header_fmt = workbook.add_format({
            'bold': True,
            'bg_color': '#DCE6F1',
            'border': 1,
            'align': 'center',
            'valign': 'vcenter'
        })
        cell_fmt = workbook.add_format({'border': 1, 'align': 'center'})
        total_fmt = workbook.add_format({
            'bold': True,
            'bg_color': '#F4CCCC',
            'border': 1,
            'align': 'center'
        })
        title_format = workbook.add_format({
            "bold": True,
            "font_size": 16,
            "align": "center",
            "valign": "vcenter"
        })
        company_format = workbook.add_format({
            "bold": True,
            "font_size": 14,
            "align": "center"
        })
        info_format = workbook.add_format({
            "font_size": 12,
            "align": "center"
        })

        # Company header information
        company = self.env.company
        row = 0

        # Company Logo (if available)
        if company.logo:
            try:
                image_data = base64.b64decode(company.logo)
                image_io = io.BytesIO(image_data)
                sheet.insert_image(row, 5, 'company_logo.png', {
                    'image_data': image_io,
                    'x_scale': 0.05,
                    'y_scale': 0.05
                })
            except:
                pass
            row += 5

        # Company Name and Address
        sheet.merge_range(row, 0, row, 10, company.name or '', company_format)
        row += 1
        address_lines = []
        if company.street:
            address_lines.append(company.street)
        if company.street2:
            address_lines.append(company.street2)
        if company.city or company.state_id.name or company.zip:
            city_state_zip = f"{company.city or ''}, {company.state_id.name or ''} {company.zip or ''}".strip()
            address_lines.append(city_state_zip)
        if company.country_id:
            address_lines.append(company.country_id.name or '')

        for address_line in address_lines:
            sheet.merge_range(row, 0, row, 10, address_line, info_format)
            row += 1

        row += 1  # Empty row

        # Report Title
        sheet.merge_range(row, 0, row, 10, 'MANUFACTURING MONTHLY PLAN REPORT', title_format)
        row += 1

        # Report Period (if available in context)
        if hasattr(self, 'date_from') and hasattr(self, 'date_to'):
            period_info = f"Period: {self.date_from.strftime('%d/%m/%Y')} to {self.date_to.strftime('%d/%m/%Y')}"
            sheet.merge_range(row, 0, row, 10, period_info, info_format)
            row += 1

        row += 2  # Space before table headers

        # Set column widths
        sheet.set_column(0, 0, 8)  # Sl No.
        sheet.set_column(1, 1, 30)  # Product
        sheet.set_column(2, 2, 12)  # Order Qty
        sheet.set_column(3, 3, 15)  # NOA Date
        sheet.set_column(4, 4, 20)  # Last Delivery Date

        # Set dynamic column widths for months/weeks
        week_col_width = 10
        month_total_col_width = 15
        grand_total_col_width = 25

        # 📄 Static headers
        static_headers = ["Sl No.", "Product", "Order Qty", "NOA Date", "Last Delivery Date"]
        col = 0
        for h in static_headers:
            sheet.write(row, col, h, header_fmt)
            col += 1

        # 📅 Dynamic month/week headers
        month_start_col = col
        month_weeks = {}
        for month in months:
            # Set column widths for week columns
            for w in range(1, 5):
                sheet.set_column(col, col, week_col_width)
                col += 1
            sheet.set_column(col, col, month_total_col_width)  # Month total column
            col += 1

            # Write month header (centered across 5 columns)
            sheet.merge_range(row, month_start_col, row, month_start_col + 4, month, header_fmt)

            # Write week headers
            week_col = month_start_col
            for w in range(1, 5):
                sheet.write(row + 1, week_col, f"W{w}", header_fmt)
                month_weeks[(month, w)] = week_col
                week_col += 1

            # Write month total header
            sheet.write(row + 1, week_col, "Month Total", header_fmt)
            month_weeks[(month, 'total')] = week_col
            month_start_col = week_col + 1

        # Set width for grand total column
        sheet.set_column(col, col, grand_total_col_width)
        sheet.merge_range(row, col, row + 1, col, "Total Production", header_fmt)

        row += 2  # Move to data rows
        sl_no = 1
        grand_totals = defaultdict(float)

        for product_id, weekly_data in product_data.items():
            meta = product_meta[product_id]

            sheet.write(row, 0, sl_no, cell_fmt)
            sheet.write(row, 1, meta['name'], cell_fmt)
            sheet.write(row, 2, meta['order_qty'], cell_fmt)
            sheet.write(row, 3, meta['noa_date'].strftime('%d/%m/%Y') if meta['noa_date'] else '', cell_fmt)
            sheet.write(row, 4, meta['last_delivery'].strftime('%d/%m/%Y') if meta['last_delivery'] else '', cell_fmt)

            month_totals = defaultdict(float)
            col = 5  # Start after static columns

            for month in months:
                month_qty = 0
                for w in range(1, 5):
                    week_qty = weekly_data.get((month, w), 0)
                    sheet.write(row, col, round(week_qty, 2), cell_fmt)
                    month_qty += week_qty
                    grand_totals[(month, w)] += week_qty
                    col += 1

                # Write month total
                sheet.write(row, col, round(month_qty, 2), cell_fmt)
                grand_totals[(month, 'total')] += month_qty
                col += 1

            # Write grand total for the product
            product_total = sum(month_totals.values())
            sheet.write(row, col, round(product_total, 2), header_fmt)

            row += 1
            sl_no += 1

        # 🔷 Totals row
        sheet.write(row, 0, "Grand Total", total_fmt)
        sheet.write(row, 1, "", total_fmt)
        sheet.write(row, 2, "", total_fmt)
        sheet.write(row, 3, "", total_fmt)
        sheet.write(row, 4, "", total_fmt)

        col = 5
        grand_total_all = 0
        for month in months:
            month_total = 0
            for w in range(1, 5):
                sheet.write(row, col, round(grand_totals[(month, w)], 2), total_fmt)
                month_total += grand_totals[(month, w)]
                col += 1
            sheet.write(row, col, round(month_total, 2), total_fmt)
            grand_total_all += month_total
            col += 1

        sheet.write(row, col, round(grand_total_all, 2), total_fmt)
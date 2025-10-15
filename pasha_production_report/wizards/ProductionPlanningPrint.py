from datetime import datetime
from odoo import models, fields, api, _
from odoo.exceptions import UserError
import io
import base64
import xlsxwriter
from datetime import date


class ProductionPlanningPrintReportWizard(models.TransientModel):
    _name = "production.planning.print.report.wizard"
    _description = "Production Planning Report Generator"

    date_from = fields.Date(
        string='From Date',
        required=True,
        default=lambda self: date.today().replace(day=1)
    )
    date_to = fields.Date(string='To Date', required=True, default=fields.Date.context_today)
    plan_ids = fields.Many2many(
        'so.production.planning',
        string='Plans',
        relation='prod_plan_wiz_so_plan_rel',
        column1='wizard_id',
        column2='plan_id',
        domain="[('plan_start_date', '>=', date_from), ('plan_end_date', '<=', date_to)]"
    )
    product_ids = fields.Many2many('product.product', string='Products')
    company_id = fields.Many2one("res.company", string="Company", required=True, default=lambda self: self.env.company)

    lines = fields.Binary(compute="_compute_report_data")
    ctx = fields.Binary(compute="_compute_report_data")

    def _compute_report_data(self):
        for record in self:
            query = """
                SELECT 
                    row_number() OVER (ORDER BY pl.id) AS sn,
                    pp.name AS plan_ref,
                    so.name AS so_ref,
                    pt.name->>'en_US' AS product,
                    pl.from_date AS start_date,
                    pl.to_date AS end_date,
                    pl.target_quantity,
                    pl.shift AS shift_id,
                    -- Find MO by matching planning, product and approximate quantity
                    (
                        SELECT mp.name 
                        FROM mrp_production mp 
                        WHERE mp.so_planning_id = pp.id 
                        AND mp.product_id = pl.product_id
                        AND ABS(mp.product_qty - pl.target_quantity) < 0.01  -- Match by quantity
                        ORDER BY mp.id  -- Get the most relevant MO
                        LIMIT 1
                    ) AS mo_ref,
                    (
                        SELECT mp.state 
                        FROM mrp_production mp 
                        WHERE mp.so_planning_id = pp.id 
                        AND mp.product_id = pl.product_id
                        AND ABS(mp.product_qty - pl.target_quantity) < 0.01
                        ORDER BY mp.id
                        LIMIT 1
                    ) AS mo_state,
                    pl.remarks
                FROM so_production_planning_line pl
                LEFT JOIN so_production_planning pp ON pl.planning_id = pp.id
                LEFT JOIN sale_order so ON pp.sale_order_id = so.id
                LEFT JOIN product_product pr ON pl.product_id = pr.id
                LEFT JOIN product_template pt ON pr.product_tmpl_id = pt.id
                WHERE pp.state = 'confirmed'
                AND pp.company_id = %s
                AND pl.from_date BETWEEN %s AND %s
            """

            params = [record.company_id.id, record.date_from, record.date_to]
            conditions = []

            if record.plan_ids:
                plan_ids = tuple(record.plan_ids.ids)
                conditions.append("pl.planning_id IN %s")
                params.append(plan_ids)

            if record.product_ids:
                product_ids = tuple(record.product_ids.ids)
                conditions.append("pl.product_id IN %s")
                params.append(product_ids)

            if conditions:
                query += " AND " + " AND ".join(conditions)

            query += " ORDER BY pl.id"

            self.env.cr.execute(query, params)
            results = self.env.cr.dictfetchall()

            # Get shift names using ORM for computed field
            shift_ids = list(set([res['shift_id'] for res in results if res['shift_id']]))
            shift_names = {}
            if shift_ids:
                shifts = self.env['planning.slot.template'].browse(shift_ids)
                shift_names = {shift.id: shift.name for shift in shifts}

            # Add shift names to results
            for res in results:
                res['shift'] = shift_names.get(res['shift_id'], 'No Shift')

            record.lines = results
            record.ctx = {
                "company": record.company_id.name,
                "start": record.date_from.strftime('%d/%m/%Y'),
                "end": record.date_to.strftime('%d/%m/%Y')
            }

    def print_preview(self, report_type="qweb-html"):
        report = self.env.ref("pasha_production_report.production_planning_print_report_preview_action")
        report.sudo().write({"report_type": report_type})
        return report.report_action(self)

    def print_pdf(self):
        return self.print_preview("qweb-pdf")

    def print_xl(self):
        self.ensure_one()
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})

        # Generate Excel report
        self.generate_xlsx_report(workbook, self.lines)

        workbook.close()
        output.seek(0)
        attachment = self.env['ir.attachment'].create({
            'name': f"Production_Plan_{datetime.now().strftime('%Y%m%d')}.xlsx",
            'datas': base64.encodebytes(output.getvalue())
        })

        return {
            "type": "ir.actions.act_url",
            "url": f"/web/content/{attachment.id}",
            "target": "download",
        }

    def generate_xlsx_report(self, workbook, lines):
        sheet = workbook.add_worksheet('Production Plan')

        # Format definitions
        header_format = workbook.add_format({
            "bold": True,
            "bg_color": "#DCE6F1",  # Changed to match previous report
            "border": 1,
            "align": "center",
            "valign": "vcenter",
            "font_size": 11
        })
        date_format = workbook.add_format({
            "num_format": "dd/mm/yyyy",
            "font_size": 11,
            "border": 1,
            "align": "center"
        })
        amount_format = workbook.add_format({
            "num_format": "#,##0",
            "font_size": 11,
            "border": 1,
            "align": "center"
        })
        cell_format = workbook.add_format({
            "border": 1,
            "align": "center",
            "font_size": 11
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
        total_format = workbook.add_format({
            "bold": True,
            "bg_color": "#F4CCCC",  # Matching previous report's total style
            "border": 1,
            "align": "center",
            "font_size": 11
        })

        # Company header information
        company = self.company_id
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
            row += 6

        # Company Name and Address - Centered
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

        # Report Title - Centered
        sheet.merge_range(row, 0, row, 10, 'PRODUCTION PLANNING REPORT', title_format)
        row += 1

        # Report Period - Centered
        period_info = f"Period: {self.date_from.strftime('%d/%m/%Y')} to {self.date_to.strftime('%d/%m/%Y')}"
        sheet.merge_range(row, 0, row, 10, period_info, info_format)
        row += 2

        # Header setup with proper styling
        headers = [
            ("SL No.", 8),
            ("Plan Ref", 15),
            ("SO Ref", 15),
            ("Product", 25),
            ("Start Date", 12),
            ("End Date", 12),
            ("Target Qty", 12),
            ("Shift", 20),
            ("MO Ref", 15),
            ("Status", 12),
            ("Remarks", 30)
        ]

        for col, (header, width) in enumerate(headers):
            sheet.set_column(col, col, width)
            sheet.write(row, col, header, header_format)

        row += 1  # Move to data rows

        # Write data with borders
        for line in lines:
            sheet.write_number(row, 0, line['sn'], cell_format)
            sheet.write(row, 1, line['plan_ref'] or '', cell_format)
            sheet.write(row, 2, line['so_ref'] or '', cell_format)
            sheet.write(row, 3, line['product'] or '', cell_format)

            # Handle date formatting
            if line['start_date']:
                sheet.write_datetime(row, 4, line['start_date'], date_format)
            else:
                sheet.write(row, 4, '', cell_format)

            if line['end_date']:
                sheet.write_datetime(row, 5, line['end_date'], date_format)
            else:
                sheet.write(row, 5, '', cell_format)

            sheet.write_number(row, 6, line['target_quantity'], amount_format)
            sheet.write(row, 7, line['shift'] or '-', cell_format)
            sheet.write(row, 8, line['mo_ref'] or '-', cell_format)

            # Status formatting
            status = line['mo_state'].capitalize() if line['mo_state'] else '-'
            sheet.write(row, 9, status, cell_format)

            sheet.write(row, 10, line['remarks'] or '', cell_format)
            row += 1

        # Add totals row at the bottom with matching style
        sheet.write(row, 0, "Total", total_format)

        # Calculate totals for numeric columns
        total_qty = sum(line['target_quantity'] for line in lines)

        # Write empty cells for non-numeric columns with borders
        for col in range(1, 6):  # Columns 1-5 (non-numeric)
            sheet.write(row, col, "", total_format)

        # Write total quantity
        sheet.write_number(row, 6, total_qty, total_format)

        # Write empty cells for remaining columns with borders
        for col in range(7, 11):  # Columns 7-10
            sheet.write(row, col, "", total_format)
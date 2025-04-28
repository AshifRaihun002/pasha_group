from datetime import datetime, date
from odoo.exceptions import UserError

import io
import base64
import xlsxwriter
from odoo import api, fields, models, _

from odoo import models, fields, api
from odoo.exceptions import UserError
from datetime import date, datetime
import io
import base64
import xlsxwriter

class ProductionPlanningPrintReportWizard(models.TransientModel):
    _name = "production.planning.print.report.wizard"
    _description = "Production Planning Print"

    date_from = fields.Date(string='From Date', required=True, default=fields.Date.context_today)
    date_to = fields.Date(string='To Date', required=True, default=fields.Date.context_today)
    # plan_ids = fields.Many2many('so.production.planning', string='Plans')
    product_ids = fields.Many2many('product.product', string='Products')

    company_id = fields.Many2one("res.company", string="Company", required=True, default=lambda self: self.env.company)
    lines = fields.Binary(compute="_compute_report_data")
    ctx = fields.Binary(compute="_compute_report_data")

    def _get_from_date(self):
        company = self.env.user.company_id
        current_date = date.today()
        from_date = company.compute_fiscalyear_dates(current_date)["date_from"]
        return from_date



    def _compute_report_data(self):
        # Construct domain based on input
        domain = []
        # if self.product_id:
        #     domain.append(f"product_id_purchase = {self.product_id.id}")
        # if self.brand_id:
        #     domain.append(f"brand_id = {self.brand_id.id}")

        # Convert domain list to a single string
        # domain_str = " AND ".join(domain) if domain else ""
        #
        # # Date filters
        # purchase_qty_date = f"AND po.date_order::date BETWEEN '{self.date_from}'::date AND '{self.date_to}'::date"
        # sold_qty_date = f"AND sale_order.date_order::date BETWEEN '{self.date_from}'::date AND '{self.date_to}'::date"
        # sold_qty_date_at_date = f"WHERE so.date_order::date BETWEEN '{self.date_from}'::date AND '{self.date_to}'::date"
        # uuq_qty_date = f"AND po.date_order::date BETWEEN '{self.date_from}'::date AND '{self.date_to}'::date"
        # forecasted_qty_date = f"AND so.date_order::date BETWEEN '{self.date_from}'::date AND '{self.date_to}'::date"
        #
        # # Base query
        # query = f"""
        #             SELECT row_number() OVER (ORDER BY product_id_purchase) AS sn,
        #                    product_id_purchase,
        #                    brand,
        #                    item_desc,
        #                    part_no,
        #                    uom,
        #                    tax_amount,
        #                    COALESCE(total_purchase_qty, 0) AS total_purchase_qty_round,
        #                    COALESCE(total_purchase_price, 0) AS total_purchase_price_round_wo_vat,
        #                    COALESCE(total_purchase_price_with_vat, 0) AS total_purchase_price_round_with_vat,
        #                    COALESCE(total_sold_qty, 0) AS total_sold_qty_round,
        #                    COALESCE(total_sold_price, 0) AS total_sold_price_round,
        #                    COALESCE(available_qty, 0) AS available_qty_round,
        #                    COALESCE(total_purchase_qty, 0) - COALESCE(total_sold_qty, 0) AS available_qty_at_date,
        #                    CASE
        #                        WHEN total_purchase_qty = 0.00 THEN 0.00
        #                        WHEN total_purchase_qty > 0.00 THEN
        #                            (COALESCE(total_purchase_qty, 0) - COALESCE(total_sold_qty, 0)) *
        #                            (total_purchase_price_with_vat / total_purchase_qty)
        #                    END AS available_product_price_with_vat,
        #                    COALESCE(last_price_unit, 0) AS last_price_unit_round_wo_vat,
        #                    COALESCE(last_price_unit_with_vat, 0) AS last_price_unit_round_with_vat,
        #                    uuq_product_qty,
        #                    COALESCE(forecasted_qty, 0) AS forecasted_qty_round,
        #                    COALESCE(available_qty, 0) AS total_stock_qty  -- Changed to use only available_qty
        #             FROM (
        #                 SELECT pb.name AS brand,
        #                        pb.id AS brand_id,
        #                        pp.id AS product_id_purchase,
        #                        pt.name->'en_US' AS item_desc,
        #                        uo.name->'en_US' AS uom,
        #                        pp.default_code AS part_no,
        #                        tax.amount AS tax_amount,
        #                        SUM(pol.qty_received) AS total_purchase_qty,
        #                        SUM(pol.price_subtotal) AS total_purchase_price,
        #                        SUM(pol.price_total) AS total_purchase_price_with_vat,
        #                        SUM(pol.price_total / pol.qty_received) AS unit_price_with_vat
        #                 FROM purchase_order_line pol
        #                 LEFT JOIN purchase_order po ON po.id = pol.order_id
        #                 LEFT JOIN product_product pp ON pol.product_id = pp.id
        #                 LEFT JOIN product_brand pb ON pb.id = pol.brand_id
        #                 LEFT JOIN product_template pt ON pt.id = pp.product_tmpl_id
        #                 LEFT JOIN uom_uom uo ON uo.id = pt.uom_po_id
        #                 LEFT JOIN account_tax_purchase_order_line_rel pol_tax_rel ON pol_tax_rel.purchase_order_line_id = pol.id
        #                 LEFT JOIN account_tax tax ON pol_tax_rel.account_tax_id = tax.id
        #                 WHERE pol.product_qty > 0 {purchase_qty_date}
        #                 GROUP BY pp.id, pb.name, pt.name, uo.name, pb.id, tax.amount
        #             ) AS new_purchase_table
        #             LEFT JOIN (
        #                 SELECT pp.id AS product_id_sales,
        #                        SUM(sol.qty_delivered) AS total_sold_qty,
        #                        SUM(sol.price_subtotal) AS total_sold_price
        #                 FROM sale_order_line sol
        #                 LEFT JOIN product_product pp ON sol.product_id = pp.id
        #                 LEFT JOIN sale_order so ON so.id = sol.order_id {sold_qty_date_at_date}
        #                 GROUP BY pp.id
        #             ) AS new_sales_table ON new_purchase_table.product_id_purchase = new_sales_table.product_id_sales
        #             LEFT JOIN (
        #                 SELECT pp.id AS product_id_quant,
        #                        pt.name,
        #                        SUM(sq.quantity) AS available_qty,
        #                        sl.usage AS location_type
        #                 FROM product_product pp
        #                 LEFT JOIN product_template pt ON pt.id = pp.product_tmpl_id
        #                 LEFT JOIN stock_quant sq ON sq.product_id = pp.id
        #                 LEFT JOIN stock_location sl ON sl.id = sq.location_id
        #                 WHERE sl.usage = 'internal'
        #                 GROUP BY pp.id, sl.usage, pt.name
        #             ) AS available_qty_table ON new_purchase_table.product_id_purchase = available_qty_table.product_id_quant
        #             LEFT JOIN (
        #                 SELECT DISTINCT ON (sale_order_line.product_id)
        #                        sale_order_line.product_id AS product_id_sale_line,
        #                        sale_order_line.price_unit AS last_price_unit,
        #                        sale_order_line.price_total / sale_order_line.product_uom_qty AS last_price_unit_with_vat,
        #                        sale_order.date_order AS date_of_order
        #                 FROM sale_order_line
        #                 LEFT JOIN sale_order ON sale_order.id = sale_order_line.order_id
        #                 WHERE sale_order_line.product_uom_qty > 0 {sold_qty_date}
        #                 ORDER BY sale_order_line.product_id, sale_order.date_order DESC
        #             ) AS sale_order_line_table ON sale_order_line_table.product_id_sale_line = new_purchase_table.product_id_purchase
        #             LEFT JOIN (
        #                 SELECT pol.product_id AS uuq_product_id,
        #                        SUM(pol.product_qty - pol.qty_received) AS uuq_product_qty,
        #                        po.state AS po_state
        #                 FROM purchase_order_line pol
        #                 LEFT JOIN purchase_order po ON po.id = pol.order_id
        #                 WHERE po.state IN ('purchase', 'done') {uuq_qty_date}
        #                 GROUP BY pol.product_id, po.state
        #             ) AS uuq_table ON uuq_table.uuq_product_id = new_purchase_table.product_id_purchase
        #             LEFT JOIN (
        #                 SELECT sol.product_id AS forecast_product_id,
        #                        SUM(sol.product_uom_qty - sol.qty_delivered) AS forecasted_qty,
        #                        so.state AS so_state
        #                 FROM sale_order_line sol
        #                 LEFT JOIN sale_order so ON sol.order_id = so.id
        #                 WHERE so.state IN ('sale', 'done') {forecasted_qty_date}
        #                 GROUP BY sol.product_id, so.state
        #             ) AS sale_forecast_table ON sale_forecast_table.forecast_product_id = new_purchase_table.product_id_purchase
        #             {f"WHERE {domain_str}" if domain_str else ""}
        #         """
        #
        # # Debugging: Print the final query
        # # print("Final Query:", query)
        #
        # # Execute the query
        # self.env.cr.execute(query)
        # lines = self.env.cr.dictfetchall()

        # if not lines:
        #     raise UserError("No matching record found")
        #
        # self.lines = lines
        self.ctx = {
            "company": self.company_id.name,
            "start": self.date_from,
            "end": self.date_to,
        }

    # def print_xl(self):
    #     data = {}
    #     output = io.BytesIO()
    #     workbook = xlsxwriter.Workbook(output, {'in_memory': True})
    #
    #     self._compute_report_data()
    #
    #     self.generate_xlsx_report(workbook, data)
    #     workbook.close()
    #     output.seek(0)
    #     output.read()
    #     attachment_id = self.env['ir.attachment'].create({
    #         'name': f"{_('Inventory Statement (Stock Out Report)')}",
    #         'datas': base64.encodebytes(output.getvalue())
    #     })
    #     return {
    #         "type": "ir.actions.act_url",
    #         "url": f"/web/content/{attachment_id.id}",
    #         "target": "download",
    #     }

    def print_preview(self, report_type: str = "qweb-html"):
        report = self.env.ref(
            "pasha_production_report.production_planning_print_report_preview_action"
        )
        report.sudo().write({"report_type": report_type})

        self = self._compute_report_data()
        action = report.report_action(self)
        action.update({"close_on_report_download": True})

        return action

    def print_pdf(self):
        return self.print_preview("qweb-pdf")

    # def generate_xlsx_report(self, workbook, data):
    #     lines = self[0].lines
    #     ctx = self[0].ctx
    #
    #     sheet = workbook.add_worksheet('company')
    #
    #     sheet.set_default_row(20)
    #     sheet.set_column(0, 13, 15)
    #     workbook.formats[0].set_font_size(11)
    #
    #     bold = workbook.add_format({"bold": True, "font_size": 11})
    #     th_format = workbook.add_format({"bold": True, "font_size": 11})
    #     th_format.set_align("center")
    #     th_format.set_align("vcenter")
    #     date_format = workbook.add_format({"num_format": "d/m/yyyy", "font_size": 11})
    #     header_format = workbook.add_format(
    #         {"align": "center", "font_size": 16, "bold": True}
    #     )
    #     header_format.set_align("center")
    #     header_format.set_align("vcenter")
    #
    #     amount_format = workbook.add_format({"num_format": "#,##0.00", "align": "right", "font_size": 11})
    #
    #     sheet.set_row(0, 40)
    #     sheet.merge_range(0, 0, 0, 13, "Inventory Statement", header_format)
    #
    #     sheet.write(2, 0, "Company:", bold)
    #     sheet.write(2, 1, ctx.get("company"), bold)
    #
    #     sheet.write(3, 0, "From:", bold)
    #     sheet.write_datetime(3, 1, ctx.get("start"), date_format)
    #     sheet.write(3, 12, "To:", bold)
    #     sheet.write_datetime(3, 13, ctx.get("end"), date_format)
    #
    #     sheet.set_row(5, 30)
    #     sheet.write(5, 0, "SL No.", th_format)
    #     sheet.write(5, 1, "Brand", th_format)
    #     sheet.write(5, 2, "Item Description", th_format)
    #     sheet.write(5, 3, "Part No.", th_format)
    #     sheet.write(5, 4, "UoM", th_format)
    #     sheet.write(5, 5, "Total Purchase Qty", th_format)
    #     sheet.write(5, 6, "Total Sold Qty", th_format)
    #     sheet.write(5, 7, "Total Purchase Price (With VAT)", th_format)
    #     sheet.write(5, 8, "Available Product Price (With VAT)", th_format)
    #     sheet.write(5, 9, "Last Selling Unit Price (With VAT)", th_format)
    #     sheet.write(5, 10, "Available Qty", th_format)
    #     sheet.write(5, 11, "Available Qty At Date", th_format)
    #     sheet.write(5, 12, "Purchase UUQ", th_format)
    #     sheet.write(5, 13, "Booked Qty / Sales Forecast", th_format)
    #     sheet.write(5, 14, "Total Stock Qty", th_format)
    #
    #     row = 6
    #
    #     for line in lines:
    #         sheet.write_number(row, 0, line.get('sn'))
    #         sheet.write(row, 1, line.get('brand'))
    #         sheet.write(row, 2, line.get('item_desc'))
    #         sheet.write(row, 3, line.get('part_no'))
    #         sheet.write(row, 4, line.get('uom'))
    #         sheet.write(row, 5, line.get('total_purchase_qty_round'))
    #         sheet.write(row, 6, line.get('total_sold_qty_round'))
    #         sheet.write(row, 7, line.get('total_purchase_price_round_with_vat'), amount_format)
    #         sheet.write(row, 8, line.get('available_product_price_with_vat'), amount_format)
    #         sheet.write(row, 9, line.get('last_price_unit_round_with_vat'), amount_format)
    #         sheet.write(row, 10, line.get('available_qty_round'))
    #         sheet.write(row, 11, line.get('available_qty_at_date'))
    #         sheet.write(row, 12, line.get('uuq_product_qty'))
    #         sheet.write(row, 13, line.get('forecasted_qty'))
    #         sheet.write(row, 14, line.get('total_stock_qty'))
    #
    #         row += 1
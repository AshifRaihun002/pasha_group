# wizards/upcoming_tender_report_wizard.py

import base64
import io
import xlsxwriter
from collections import OrderedDict
from datetime import datetime as dt
from decimal import Decimal

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class UpcomingTenderReportWizard(models.TransientModel):
    _name = 'upcoming.tender.report.wizard'
    _description = 'Upcoming Tender Report Wizard'

    upcoming_tender_ids = fields.Many2many('upcoming.tender', string='Select Tenders')
    all_upcoming_tenders = fields.Boolean(string='All Tenders', default=True)

    def prepare_xls_data(self):
        UpcomingTender = self.env['upcoming.tender']

        if self.all_upcoming_tenders:
            domain = []
        else:
            if not self.upcoming_tender_ids:
                raise UserError(_("Please select at least one Upcoming Tender, or enable All Tenders."))
            domain = [('id', 'in', self.upcoming_tender_ids.ids)]

        # Sort by product first so groups are contiguous, then any tie-breakers
        records = UpcomingTender.search(domain, order='product_id asc, id desc')
        if not records:
            raise UserError(_("No upcoming tender records found for the selected criteria."))

        # Group by product (preserve order)
        groups = OrderedDict()
        for rec in records:
            key = rec.product_id.display_name if rec.product_id else _('(No Product)')
            if key not in groups:
                groups[key] = rec
            else:
                groups[key] |= rec

        return {'records': records, 'groups': groups}

    def generate_xlsx_report(self):
        data = self.prepare_xls_data()

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})

        self.prepare_xlsx_report_sheet(workbook, data)

        workbook.close()
        output.seek(0)

        attachment = self.env['ir.attachment'].create({
            'name': _("Upcoming Tender Report") + '.xlsx',
            'type': 'binary',
            'datas': base64.b64encode(output.read()),
            'res_model': self._name,
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })

        return {
            "type": "ir.actions.act_url",
            "url": f"/web/content/{attachment.id}?download=true",
            "target": "self",
        }


    def prepare_xlsx_report_sheet(self, workbook, data):
        """
        Build the XLSX sheet for upcoming tenders:
        - Grouped by description
        - Same background color within each group
        - Per-group subtotal row (Qty, BG Amount, Estimated Total)
        - Grand total row at the end
        """
        groups = data['groups']

        ws = workbook.add_worksheet(_('Upcoming Tenders'))

        # Header formats
        header_fmt = workbook.add_format({
            'bold': True, 'align': 'center', 'valign': 'vcenter',
            'bg_color': '#D9D9D9', 'border': 1
        })  # [8]
        # Group header (fixed)
        group_hdr_fixed_fmt = workbook.add_format({
            'bold': True, 'align': 'center', 'valign': 'vcenter',
            'bg_color': '#B7DEE8', 'border': 1
        })  # [2]

        # Subtotal formats
        subtotal_lbl_fmt = workbook.add_format({
            'bold': True, 'align': 'right', 'valign': 'vcenter',
            'bg_color': '#F2F2F2', 'border': 1
        })  # [8]
        subtotal_qty_fmt = workbook.add_format({
            'bold': True, 'align': 'right', 'valign': 'vcenter',
            'bg_color': '#F2F2F2', 'border': 1, 'num_format': '#,##0.######'
        })  # [8]
        subtotal_money_fmt = workbook.add_format({
            'bold': True, 'align': 'right', 'valign': 'vcenter',
            'bg_color': '#F2F2F2', 'border': 1, 'num_format': '#,##0'
        })  # [8]

        # Columns
        columns = [
            _('PE'),
            _('BID Package'),
            _('Description of Item'),
            _('Quantity'),
            _('Unit of Measure'),
            _('Estd. Unit Price (BDT)'),
            _('Estimated Total Price (BDT)'),
            _('Source of Fund'),
            _('Bank Guarantee Amount'),
            _('Pre-bid Meeting Date & Time'),
            _('Submission Date & Time'),
        ]
        for col, title in enumerate(columns):
            ws.write(0, col, title, header_fmt)  # [3]
        ws.freeze_panes(1, 0)  # [3]
        widths = [16, 18, 38, 12, 16, 22, 26, 20, 22, 24, 24]
        for i, w in enumerate(widths):
            ws.set_column(i, i, w)  # [3]
        ws.set_row(0, 22)  # [3]

        # Row formats per color
        group_colors = ['#E1F0FE', '#FDEBD0', '#E8F8F5', '#F9EBEA', '#F5EEF8', '#F2F2F2']

        _fmt_by_color = {}

        def get_color_formats(hex_color):
            if hex_color in _fmt_by_color:
                return _fmt_by_color[hex_color]
            text_fmt = workbook.add_format({'align': 'left', 'valign': 'vcenter', 'border': 1, 'bg_color': hex_color})
            center_fmt = workbook.add_format(
                {'align': 'center', 'valign': 'vcenter', 'border': 1, 'bg_color': hex_color})
            qty_fmt = workbook.add_format({'align': 'right', 'valign': 'vcenter', 'border': 1, 'bg_color': hex_color,
                                           'num_format': '#,##0.######'})
            money_fmt = workbook.add_format(
                {'align': 'right', 'valign': 'vcenter', 'border': 1, 'bg_color': hex_color, 'num_format': '#,##0'})
            datetime_fmt = workbook.add_format(
                {'align': 'center', 'valign': 'vcenter', 'border': 1, 'bg_color': hex_color,
                 'num_format': 'm/d/yyyy h:mm AM/PM'})  # [4]
            _fmt_by_color[hex_color] = (text_fmt, center_fmt, qty_fmt, money_fmt, datetime_fmt)
            return _fmt_by_color[hex_color]

        row = 1
        total_cols = len(columns)
        group_idx = 0

        # Track grand totals using explicit ranges
        grand_qty_ranges = []
        grand_bg_ranges = []
        grand_total_ranges = []

        for desc, recs in groups.items():
            group_color = group_colors[group_idx % len(group_colors)]
            text_fmt, center_fmt, qty_fmt, money_fmt, datetime_fmt = get_color_formats(group_color)

            # Group header across all columns
            ws.merge_range(row, 0, row, total_cols - 1, desc or _('Blank Description'), group_hdr_fixed_fmt)  # [2]
            row += 1

            quality_sum = 0.0
            estimated_total_price_sum = 0.0
            bg_amount_sum = 0.0

            data_start = row  # first detail row for this group

            # Details
            for t in recs:
                ws.write(row, 0, t.name or '', text_fmt)  # [3]
                ws.write(row, 1, t.bid_package_no or '', text_fmt)  # [3]
                ws.write(row, 2, t.description or '', center_fmt)  # [3]

                if t.quantity is not None:
                    quality_sum += t.quantity
                    ws.write_number(row, 3, t.quantity, qty_fmt)  # [3]
                else:
                    ws.write(row, 3, '', qty_fmt)  # [3]

                ws.write(row, 4, t.uom_id.name or '', center_fmt)  # [3]

                if t.estimated_unit_price is not None:
                    ws.write_number(row, 5, t.estimated_unit_price, money_fmt)  # [3]
                else:
                    ws.write(row, 5, '', money_fmt)  # [3]

                if t.estimated_total_price is not None:
                    estimated_total_price_sum += t.estimated_total_price
                    ws.write_number(row, 6, t.estimated_total_price, money_fmt)  # [3]
                else:
                    # leave empty; could also compute F*I if desired
                    ws.write(row, 6, '', money_fmt)  # [3]

                ws.write(row, 7, t.source_of_fund or '', text_fmt)  # [3]

                if t.bg_amount is not None:
                    bg_amount_sum += t.bg_amount
                    ws.write_number(row, 8, t.bg_amount, money_fmt)  # [3]
                else:
                    ws.write(row, 8, '', money_fmt)  # [3]

                if t.pre_bid_meeting_datetime:
                    dt_val = t.pre_bid_meeting_datetime.replace(tzinfo=None) if getattr(t.pre_bid_meeting_datetime,
                                                                                        'tzinfo',
                                                                                        None) else t.pre_bid_meeting_datetime
                    ws.write_datetime(row, 9, dt_val, datetime_fmt)  # [4]
                else:
                    ws.write(row, 9, '', datetime_fmt)  # [4]

                if t.submission_datetime:
                    dt_val = t.submission_datetime.replace(tzinfo=None) if getattr(t.submission_datetime, 'tzinfo',
                                                                                   None) else t.submission_datetime
                    ws.write_datetime(row, 10, dt_val, datetime_fmt)  # [4]
                else:
                    ws.write(row, 10, '', datetime_fmt)  # [4]

                row += 1

            data_end = row - 1  # last detail row for this group

            # Subtotal row (uses SUBTOTAL so filtering still counts visible rows) [5][6][7]
            ws.merge_range(row, 0, row, 2, _('Total ='), subtotal_lbl_fmt)  # [2]
            # Qty subtotal in column D (index 3)
            ws.write(row, 3, str(quality_sum), subtotal_qty_fmt)  # [5][7]
            # UoM cell blank
            ws.write(row, 4, '', subtotal_lbl_fmt)  # [3]
            # Unit Price blank
            ws.write(row, 5, '', subtotal_lbl_fmt)  # [3]
            # Estimated Total subtotal (column G index 6)
            ws.write(row, 6, str(estimated_total_price_sum), subtotal_money_fmt)  # [5][7]
            # Source blank
            ws.write(row, 7, '', subtotal_lbl_fmt)  # [3]
            # BG subtotal (column I index 8)
            ws.write(row, 8, str(bg_amount_sum), subtotal_money_fmt)  # [5][7]
            # Pre-bid, Submission blank
            ws.write(row, 9, '', subtotal_lbl_fmt)  # [3]
            ws.write(row, 10, '', subtotal_lbl_fmt)  # [3]

            # Collect ranges for grand totals (use the subtotal cells so filters are respected)
            grand_qty_ranges.append(f"D{row + 1}")  # subtotal cell itself
            grand_total_ranges.append(f"G{row + 1}")  # subtotal cell
            grand_bg_ranges.append(f"I{row + 1}")  # subtotal cell

            row += 2  # spacer line
            group_idx += 1


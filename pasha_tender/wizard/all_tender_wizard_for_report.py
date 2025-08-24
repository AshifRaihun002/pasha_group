import base64
import io
import xlsxwriter
from datetime import datetime
from collections import OrderedDict

from odoo import models, fields, api, _
from odoo.exceptions import UserError

class TenderReportWizard(models.TransientModel):
    _name = 'all.tender.list.report.wizard'
    _description = 'Tender Report Wizard'

    # Field to select multiple Tender Opening Status records
    tender_ids = fields.Many2many('tender.list', string='Select Tenders')
    all_tender = fields.Boolean(string='All Tenders')

    def prepare_xls_data(self):
        Tender = self.env['tender.list']

        if self.all_tender:
            domain = []
        else:
            if not self.tender_ids:
                raise UserError(_("Please select at least one Tender, or enable All Tenders."))
            domain = [('id', 'in', self.tender_ids.ids)]

        records = Tender.search(domain, order='description asc, id desc')
        if not records:
            raise UserError(_("No tender records found for the selected criteria."))

        # Group by description (preserve order)
        groups = OrderedDict()
        for rec in records:
            key = rec.description or ''
            if key not in groups:
                groups[key] = rec
            else:
                groups[key] |= rec

        return {'records': records, 'groups': groups}

    def generate_xlsx_report(self):
        datas = self.prepare_xls_data()

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})

        self.prepare_xlsx_report_sheet(workbook, datas)

        workbook.close()
        output.seek(0)
        output.read()
        attachment_id = self.env['ir.attachment'].create([{
            'name': f"{_('Participated tender update Report')}",
            'datas': base64.encodebytes(output.getvalue())
        }])

        return {
            "type": "ir.actions.act_url",
            "url": f"/web/content/{attachment_id.id}",
            "target": "download",
        }

    def _selection_label(self, model_name, field_name, value):
        """Return the display label for a selection value using fields_get."""
        if not value:
            return ''
        Model = self.env[model_name]
        fdefs = Model.fields_get([field_name], attributes=['selection'])
        sel = dict(fdefs.get(field_name, {}).get('selection') or [])
        return sel.get(value, value)


    # def prepare_xlsx_report_sheet(self, workbook, data):
    #     groups = data['groups']
    #     ws = workbook.add_worksheet(_('Tenders'))
    #
    #     # Header and group header formats (keep as you have)
    #     header_fmt = workbook.add_format({
    #         'bold': True, 'align': 'center', 'valign': 'vcenter',
    #         'bg_color': '#D9D9D9', 'border': 1
    #     })
    #     group_hdr_fmt = workbook.add_format({
    #         'bold': True, 'align': 'left', 'valign': 'vcenter',
    #         'bg_color': '#B7DEE8', 'border': 1
    #     })
    #
    #     # Column headers
    #     columns = [
    #         _('PE'), _('Bid Package No'), _('Sub-Package No'), _('Description of Goods'),
    #         _('Unit'), _('Qty'), _('Estd Cost in BDT'), _('Procurement Method'),
    #         _('Tender Opening Date'), _('Remarks'),
    #     ]
    #     for c, t in enumerate(columns):
    #         ws.write(0, c, t, header_fmt)
    #     ws.freeze_panes(1, 0)
    #     widths = [10, 20, 18, 40, 8, 12, 18, 22, 18, 18]
    #     for i, w in enumerate(widths):
    #         ws.set_column(i, i, w)
    #     ws.set_row(0, 22)
    #
    #     # 1) Define a palette to cycle through (edit as desired)
    #     color_cycle = [
    #         '#FFFFFF',  # white
    #         '#F2F2F2',  # light gray
    #         '#EAF2F8',  # light blue
    #         '#FDEBD0',  # light orange
    #         '#E8F8F5',  # mint
    #         '#F9EBEA',  # light red
    #         '#F5EEF8',  # light purple
    #     ]
    #
    #     # 2) Build and cache formats for each color
    #     fmt_cache = []
    #     for col in color_cycle:
    #         text_fmt   = workbook.add_format({'align': 'left',   'valign': 'vcenter', 'border': 1, 'bg_color': col})
    #         center_fmt = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'border': 1, 'bg_color': col})
    #         qty_fmt    = workbook.add_format({'align': 'right',  'valign': 'vcenter', 'border': 1, 'bg_color': col, 'num_format': '#,##0.######'})
    #         money_fmt  = workbook.add_format({'align': 'right',  'valign': 'vcenter', 'border': 1, 'bg_color': col, 'num_format': '#,##0'})
    #         date_fmt   = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'border': 1, 'bg_color': col, 'num_format': 'm/d/yyyy'})
    #         fmt_cache.append((text_fmt, center_fmt, qty_fmt, money_fmt, date_fmt))
    #
    #     # 3) Write grouped data and rotate colors globally across all rows
    #     row = 1
    #     color_idx = 0  # global index into color_cycle
    #
    #     from datetime import datetime as dt
    #
    #     for desc, recs in data['groups'].items():
    #         # group header (fixed color)
    #         ws.merge_range(row, 0, row, len(columns) - 1, desc or _('Blank Description'), group_hdr_fmt)
    #         row += 1
    #
    #         for t in recs:
    #             text_fmt, center_fmt, qty_fmt, money_fmt, date_fmt = fmt_cache[color_idx]
    #
    #             pm_label = self._selection_label('tender.list', 'procurement_method', t.procurement_method)
    #             remarks_label = self._selection_label('tender.list', 'remarks', t.remarks)
    #
    #             ws.write(row, 0, t.name or '', text_fmt)
    #             ws.write(row, 1, t.bid_package_no or '', text_fmt)
    #             ws.write(row, 2, t.sub_package_no or '', text_fmt)
    #             ws.write(row, 3, t.description or '', text_fmt)
    #             ws.write(row, 4, t.uom_id.name or '', center_fmt)
    #
    #             ws.write_number(row, 5, t.quantity or 0.0, qty_fmt) if t.quantity is not None else ws.write(row, 5, '', qty_fmt)
    #             ws.write_number(row, 6, t.estimated_unit_cost or 0.0, money_fmt) if t.estimated_unit_cost is not None else ws.write(row, 6, '', money_fmt)
    #
    #             ws.write(row, 7, pm_label, center_fmt)
    #
    #             if t.tender_opening_date:
    #                 ws.write_datetime(row, 8, dt.combine(t.tender_opening_date, dt.min.time()), date_fmt)
    #             else:
    #                 ws.write(row, 8, '', date_fmt)
    #
    #             ws.write(row, 9, remarks_label, center_fmt)
    #
    #             row += 1
    #             # rotate color for next row
    #             color_idx = (color_idx + 1) % len(fmt_cache)

    def prepare_xlsx_report_sheet(self, workbook, data):
        """
        Build the XLSX sheet:
        - Group rows by Description of Goods (data['groups'] = OrderedDict[str, recordset])
        - Each group has a merged header row
        - All rows inside the same group share the same background color
        - Groups rotate through a predefined color palette
        """
        groups = data['groups']  # OrderedDict: {description: recordset}

        ws = workbook.add_worksheet(_('Tenders'))

        # ========= Formats (headers) =========
        header_fmt = workbook.add_format({
            'bold': True, 'align': 'center', 'valign': 'vcenter',
            'bg_color': '#D9D9D9', 'border': 1
        })
        # Group header (fixed color). If you want group header to match group color,
        # create it dynamically per group below instead of using this format.
        group_hdr_fixed_fmt = workbook.add_format({
            'bold': True, 'align': 'left', 'valign': 'vcenter',
            'bg_color': '#B7DEE8', 'border': 1
        })

        # ========= Columns =========
        columns = [
            _('PE'),
            _('Bid Package No'),
            _('Sub-Package No'),
            _('Description of Goods'),
            _('Unit'),
            _('Qty'),
            _('Estd Cost in BDT'),
            _('Procurement Method'),
            _('Tender Opening Date'),
            _('Remarks'),
        ]
        for col, title in enumerate(columns):
            ws.write(0, col, title, header_fmt)

        # Freeze header, widths, row height
        ws.freeze_panes(1, 0)
        widths = [10, 20, 18, 40, 8, 12, 18, 22, 18, 18]
        for i, w in enumerate(widths):
            ws.set_column(i, i, w)
        ws.set_row(0, 22)

        # ========= Color palette to rotate per group =========
        group_colors = [
            '#E1F0FE',  # light blue
            '#FDEBD0',  # light orange
            '#E8F8F5',  # mint
            '#F9EBEA',  # light red
            '#F5EEF8',  # light purple
            '#F2F2F2',  # light gray
        ]

        # Cache data-row formats per color to avoid re-creating formats
        _fmt_by_color = {}

        def get_color_formats(hex_color):
            """Return tuple of formats (text, center, qty, money, date) for a given bg color."""
            if hex_color in _fmt_by_color:
                return _fmt_by_color[hex_color]
            text_fmt = workbook.add_format({
                'align': 'left', 'valign': 'vcenter', 'border': 1, 'bg_color': hex_color
            })
            center_fmt = workbook.add_format({
                'align': 'center', 'valign': 'vcenter', 'border': 1, 'bg_color': hex_color
            })
            qty_fmt = workbook.add_format({
                'align': 'right', 'valign': 'vcenter', 'border': 1,
                'bg_color': hex_color, 'num_format': '#,##0.######'
            })
            money_fmt = workbook.add_format({
                'align': 'right', 'valign': 'vcenter', 'border': 1,
                'bg_color': hex_color, 'num_format': '#,##0'
            })
            date_fmt = workbook.add_format({
                'align': 'center', 'valign': 'vcenter', 'border': 1,
                'bg_color': hex_color, 'num_format': 'm/d/yyyy'
            })
            _fmt_by_color[hex_color] = (text_fmt, center_fmt, qty_fmt, money_fmt, date_fmt)
            return _fmt_by_color[hex_color]

        # Optional: build a matching group header per color.
        # If you want group header to use the same color as the group's rows, set:
        # use_group_header_same_color = True
        use_group_header_same_color = False
        group_hdr_by_color = {}
        def get_group_header_fmt(hex_color):
            if hex_color in group_hdr_by_color:
                return group_hdr_by_color[hex_color]
            fmt = workbook.add_format({
                'bold': True, 'align': 'left', 'valign': 'vcenter',
                'bg_color': hex_color, 'border': 1
            })
            group_hdr_by_color[hex_color] = fmt
            return fmt

        # ========= Write grouped data =========
        row = 1
        total_cols = len(columns)
        group_idx = 0
        from datetime import datetime as dt

        for desc, recs in groups.items():
            # Decide color for this group
            group_color = group_colors[group_idx % len(group_colors)]
            text_fmt, center_fmt, qty_fmt, money_fmt, date_fmt = get_color_formats(group_color)

            # Group header row (merged)
            if use_group_header_same_color:
                gh_fmt = get_group_header_fmt(group_color)
            else:
                gh_fmt = group_hdr_fixed_fmt

            ws.merge_range(row, 0, row, total_cols - 1, desc or _('Blank Description'), gh_fmt)
            row += 1

            # Detail rows: all same color within the group
            for t in recs:
                pm_label = self._selection_label('tender.list', 'procurement_method', t.procurement_method)
                remarks_label = self._selection_label('tender.list', 'remarks', t.remarks)

                ws.write(row, 0, t.name or '', text_fmt)
                ws.write(row, 1, t.bid_package_no or '', text_fmt)
                ws.write(row, 2, t.sub_package_no or '', text_fmt)
                ws.write(row, 3, t.description or '', text_fmt)
                ws.write(row, 4, t.uom_id.name or '', center_fmt)

                if t.quantity is not None:
                    ws.write_number(row, 5, t.quantity, qty_fmt)
                else:
                    ws.write(row, 5, '', qty_fmt)

                if t.estimated_unit_cost is not None:
                    ws.write_number(row, 6, t.estimated_unit_cost, money_fmt)
                else:
                    ws.write(row, 6, '', money_fmt)

                ws.write(row, 7, pm_label, center_fmt)

                if t.tender_opening_date:
                    ws.write_datetime(row, 8, dt.combine(t.tender_opening_date, dt.min.time()), date_fmt)
                else:
                    ws.write(row, 8, '', date_fmt)

                ws.write(row, 9, remarks_label, center_fmt)

                row += 1

            # Next group's color
            group_idx += 1
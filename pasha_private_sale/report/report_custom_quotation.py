from odoo import api, models
from collections import defaultdict

class CustomOfferQuotation(models.AbstractModel):
    _name = 'report.pasha_private_sale.sales_quotation'

    def _get_report_values(self, docids, data=None):
        docs = self.env['sale.order'].browse(docids)
        section_lines = defaultdict(list)
        for line in docs.order_line:
            section_lines[line.part_section].append(line)

        part_wise_descriptions = {}
        descriptions = self.env['quotation.selection.description'].search([
            ('sale_order_id', 'in', docids)
        ])
        for part_key in section_lines.keys():
            part_wise_descriptions[part_key] = descriptions.filtered(
                lambda d: d.part_section == part_key
            )
        part_descriptions = {
            part_key: descs[0].description if descs else ''
            for part_key, descs in part_wise_descriptions.items()
        }
        # Calculate subtotal for each part
        part_subtotals = {
            part_key: sum(line.price_subtotal for line in lines)
            for part_key, lines in section_lines.items()
        }
        return {
            'doc_ids': docids,
            'doc_model': 'sale.order',
            'docs': docs,
            'section_lines': dict(section_lines),
            'part_descriptions': part_descriptions,
            'part_subtotals': part_subtotals,  # Pass to QWeb
        }
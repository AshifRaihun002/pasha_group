from odoo import api, models, fields, _
from odoo.exceptions import ValidationError


class PostInspectionSummary(models.Model):
    _inherit = 'stock.picking'

    post_inspection_line_ids = fields.One2many(
        'stock.picking.post.inspection.line', 'post_sale_stock_picking_id',
        string="Post Inspection Summary Lines"
    )
    external_inspection_line_ids = fields.One2many(
        'stock.picking.external.inspection.line', 'external_sale_stock_picking_id',
        string="External Inspection Lines"
    )

    def action_confirm(self):
        res = super().action_confirm()

        for order in self:
            post_inspection_lines = []
            ext_inspection_lines = []
            receiving_report_lines = []

            for line in order.move_ids_without_package:
                if line.product_id:
                    post_inspection_lines.append((0, 0, {
                        'product_id': line.product_id.id,
                        'product_uom_qty': line.product_uom_qty,
                        'quantity': line.quantity,
                        'uom_id': line.product_uom.id,
                    }))

                    # External Lines generation
                    ext_inspection_lines.append((0, 0, {
                        'product_id': line.product_id.id,
                        'product_uom_qty': line.product_uom_qty,
                        # 'quantity': line.quantity,
                        'uom_id': line.product_uom.id,
                    }))

                    #receiving_report_lines
                    receiving_report_lines.append((0, 0, {
                        'product_id': line.product_id.id,
                        # 'uom_id': line.product_uom.id,
                    }))

            if post_inspection_lines:
                order.post_inspection_line_ids = [(5, 0, 0)] + post_inspection_lines

            # External Lines data [clear and adding data]
            if ext_inspection_lines:
                order.external_inspection_line_ids = [(5, 0, 0)] + ext_inspection_lines

            # Receiving Lines data [clear and adding data]
            if receiving_report_lines:
                order.receiving_inspection_line_ids = [(5, 0, 0)] + receiving_report_lines

        return res


class PostStockPickingInspectionLine(models.Model):
    _name = 'stock.picking.post.inspection.line'
    _description = 'Post Sale Order Inspection Line'

    post_sale_stock_picking_id = fields.Many2one('stock.picking', string="Sale Orders", ondelete='cascade')
    product_id = fields.Many2one('product.product', string="Product", required=True)
    product_uom_qty = fields.Float(string="Ordered Quantity")
    quantity = fields.Float(string="Received Quantity")
    post_inspected_pass_qty = fields.Float(string="Inspected Pass")
    post_inspected_fail_qty = fields.Float(string="Inspected Fail")
    uom_id = fields.Many2one('uom.uom', string="Unit of Measure")

class ExternalStockPickingInspectionLine(models.Model):
    _name = 'stock.picking.external.inspection.line'
    _description = 'External Sale Order Inspection Line'

    external_sale_stock_picking_id = fields.Many2one('stock.picking', string="Sale Orders", ondelete='cascade')
    product_id = fields.Many2one('product.product', string="Product", required=True)
    product_uom_qty = fields.Float(string="Ordered Quantity")

    sent_to_lab = fields.Float(string="Sent To Lab")
    quantity = fields.Float(string="Received From Lab")
    external_inspected_pass_qty = fields.Float(string="Inspected Pass")
    external_inspected_fail_qty = fields.Float(string="Inspected Fail")
    uom_id = fields.Many2one('uom.uom', string="Unit of Measure")
    ext_notes = fields.Char(string='External Notes')


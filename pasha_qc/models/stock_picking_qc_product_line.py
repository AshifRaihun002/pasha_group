from odoo import fields, models


class StockPickingQCProductLine(models.Model):
    _name = "stock.picking.qc.product.line"
    _description = "Stock Picking QC Product Line"

    picking_id = fields.Many2one("stock.picking", string="Picking", required=True)
    product_id = fields.Many2one("product.product", string="Product", required=True)
    pass_quantity = fields.Float(string="Pass Quantity")
    fail_quantity = fields.Float(string="Fail Quantity")
    hold_quantity = fields.Float(string="Hold Quantity")

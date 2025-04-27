from odoo import fields, models, api


class RFQWizard(models.TransientModel):
    _name = "request.for.quotation.wizard"
    _description = "RFQ Wizard"

    purchase_requisition_ids = fields.Many2many(
        "requisition.master", "Purchase Requisition"
    )
    rfq_wizard_line_ids = fields.One2many(
        "request.for.quotation.line.wizard", "rfq_wizard_id"
    )
    company_id = fields.Many2one(
        "res.company",
        "Company",
        default=lambda self: self.env.company,
        index=True,
    )


class RFQWizardLine(models.TransientModel):
    _name = "request.for.quotation.line.wizard"
    _description = "RFQ Line Wizard"

    rfq_wizard_id = fields.Many2one("request.for.quotation.wizard", "RFQ Wizard")
    requisition_id = fields.Many2one("requisition.master")
    requisition_line_id = fields.Many2one("requisition.product.service")
    product_id = fields.Many2one(
        comodel_name="product.product",
        string="Product",
        required=True,
        ondelete="restrict",
    )
    product_uom_qty = fields.Float(string="Quantity", required=True, tracking=True)
    uom_id = fields.Many2one(
        comodel_name="uom.uom", string="Unit of Measure", store=True
    )
    received_qty = fields.Float(string="Received Quantity")
    remaining_qty = fields.Float(string="Remaining Quantity")
    remarks = fields.Text(string="Remarks", translate=True)
    specification = fields.Text(string="Specification")
    on_hand_qty = fields.Float(
        string="On Hand Quantity (Project)", digits="Product Unit of Measure"
    )

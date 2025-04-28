from odoo import fields, models, api, _


class RFQWizard(models.TransientModel):
    _name = "purchase.requisition.wizard"
    _description = "PR Wizard"

    purchase_requisition_ids = fields.Many2many(
        "requisition.master", string="Purchase Requisition"
    )
    pr_wizard_line_ids = fields.One2many(
        "purchase.requisition.line.wizard", "rfq_wizard_id"
    )
    company_id = fields.Many2one(
        "res.company",
        "Company",
        default=lambda self: self.env.company,
        index=True,
    )

    def generate_rfq(self):
        """Generate RFQ Wizard action"""
        # Prepare lines from all requisitions
        rfq_lines = []
        for req in self:
            rfq_lines.extend([(0, 0, {
                'requisition_id': line.requisition_id.id,
                'requisition_line_id': line.requisition_line_id.id,
                'product_id': line.product_id.id,
                'product_uom_qty': line.product_uom_qty,
                'uom_id': line.uom_id.id,
                'received_qty': line.received_qty,
                'remaining_qty': line.remaining_qty,
                'specification': line.product_id.name,
                'remarks': line.remarks,
                'on_hand_qty': line.on_hand_qty,
            }) for line in req.pr_wizard_line_ids])

        return {
            'type': 'ir.actions.act_window',
            'name': _('Generate RFQ'),
            'res_model': 'request.for.quotation',
            'target': 'current',
            'view_mode': 'form',
            'context': {
                'default_requisition_master_ids': self.purchase_requisition_ids.ids,
                'default_company_id': self.company_id.id,
                'default_line_ids': rfq_lines,
            }
        }


class RFQWizardLine(models.TransientModel):
    _name = "purchase.requisition.line.wizard"
    _description = "PR Line Wizard"

    rfq_wizard_id = fields.Many2one("purchase.requisition.wizard", "RFQ Wizard")
    requisition_id = fields.Many2one("requisition.master", string="Purchase Requisition")
    requisition_line_id = fields.Many2one("requisition.product.service", string="Purchase Requisition Line")
    product_id = fields.Many2one(
        comodel_name="product.product",
        string="Product",
        required=True,
        ondelete="restrict",
    )
    product_uom_qty = fields.Float(string="Quantity", required=True)
    uom_id = fields.Many2one(
        comodel_name="uom.uom", string="Unit of Measure", store=True
    )
    received_qty = fields.Float(string="Received Quantity")
    remaining_qty = fields.Float(string="Remaining Quantity")
    remarks = fields.Text(string="Remarks")
    specification = fields.Text(string="Specification")
    on_hand_qty = fields.Float(
        string="On Hand Quantity (Project)", digits="Product Unit of Measure"
    )

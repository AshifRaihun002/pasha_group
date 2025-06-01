from email.policy import default

from odoo import api, models, fields, _
from odoo.exceptions import UserError


class InheritedAccountMove(models.Model):
    _inherit = 'account.move'
    # _description = 'Inherited Account Move for Money Requisition appearance on Billing Form View'

    all_money_requisitions_ids = fields.Many2many(
        'money.requisition',
        string='Money Requisitions',
        compute='_compute_money_req_to_bill',
        store=False
    )
    purchase_requisition_type = fields.Selection(
        [('cash_purchase', 'Cash Purchase'), ('credit_purchase', 'Credit Purchase')], string="Purchase Type",
        default="cash_purchase", required=True, tracking=True)

    def _compute_money_req_to_bill(self):
        for rec in self:
            rec.all_money_requisitions_ids = self.env['money.requisition'].browse([])

            if rec.invoice_origin:
                po_id = self.env['purchase.order'].search([('name', '=', rec.invoice_origin)], limit=1)
                if po_id and po_id.all_money_requisitions_ids:
                    rec.all_money_requisitions_ids = po_id.all_money_requisitions_ids


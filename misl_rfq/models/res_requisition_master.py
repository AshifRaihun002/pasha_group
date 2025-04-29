from datetime import datetime
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class RequisitionMasterExt(models.Model):
    _inherit = "requisition.master"

    rfq_count = fields.Integer(string='RFQ count', default=0, compute='compute_rfq_count')

    """NOTE:: Comment for testing"""

    # def generate_rfq_with_multiple_requisition(self):
    #     """Generate RFQ for multiple or single requisition"""
    #     # Prepare lines from all requisitions
    #     rfq_lines = []
    #     for req in self:
    #         if req.requisition_type != 'purchase':
    #             raise ValidationError("Generate the RFQ only when you're in the Purchase Requisition stage.")
    #         rfq_lines.extend([(0, 0, {
    #             'requisition_id': req.id,
    #             'requisition_line_id': line.id,
    #             'product_id': line.product_id.id,
    #             'product_uom_qty': line.product_qty,
    #             'uom_id': line.product_uom_id.id,
    #             'received_qty': line.received_qty,
    #             'remaining_qty': line.remaining_qty,
    #             'specification': line.product_id.name,
    #             'remarks': line.reason,
    #             'on_hand_qty': line.on_hand_qty,
    #         }) for line in req.product_service_req_id])
    #     first_requisition = self[0]
    #     return {
    #         'type': 'ir.actions.act_window',
    #         'name': _('Generate RFQ'),
    #         'res_model': 'request.for.quotation',
    #         'target': 'current',
    #         'view_mode': 'form',
    #         'context': {
    #             'default_requisition_master_id': first_requisition.id,
    #             'default_requisition_master_ids': self.ids,
    #             'default_company_id': self.company_id.id,
    #             'default_line_ids': rfq_lines,
    #         }
    #     }

    def generate_rfq_with_multiple_requisition(self):
        """Generate RFQ for multiple or single requisition"""
        if any(requisition_type != 'purchase' for requisition_type in self.mapped('requisition_type')):
            raise ValidationError("You can't Generate the RFQ, If selected items Requistion type are not Purchase.")

        if not all(state == 'approved' for state in self.mapped('state')):
            raise ValidationError(_("You can create purchase requisitions only for Approved Requisitions!"))

        # Prepare lines from all requisitions
        pr_lines = []
        for req in self:
            if req.requisition_type != 'purchase':
                raise ValidationError("Generate the RFQ only when you're in the Purchase Requisition stage.")
            pr_lines.extend([(0, 0, {
                'requisition_id': req.id,
                'requisition_line_id': line.id,
                'product_id': line.product_id.id,
                'product_uom_qty': line.product_qty,
                'uom_id': line.product_uom_id.id,
                'received_qty': line.received_qty,
                'remaining_qty': line.remaining_qty,
                'specification': line.product_id.name,
                'remarks': line.reason,
                'on_hand_qty': line.on_hand_qty,
            }) for line in req.product_service_req_id])
        return {
            'type': 'ir.actions.act_window',
            'name': _('Purchase Requisition Wizard'),
            'res_model': 'purchase.requisition.wizard',
            'target': 'new',
            'view_mode': 'form',
            'context': {
                # 'default_requisition_master_id': first_requisition.id,
                'default_purchase_requisition_ids': self.ids,
                'default_company_id': self.company_id.id,
                'default_pr_wizard_line_ids': pr_lines,
            }
        }

    def compute_rfq_count(self):
        for rec in self:
            rec.rfq_count = self.env['request.for.quotation'].search_count(
                [('requisition_master_ids', '=', self.id)]
            )

    def action_get_rfq(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'RFQ',
            'view_mode': 'list,form',
            'res_model': 'request.for.quotation',
            'domain': [('requisition_master_ids', 'in', self.id)],
            'context': "{'create': False}"
        }

    def action_for_generate_quotation_po(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Generate PO'),
            'res_model': 'purchase.order',
            'target': 'current',
            'view_mode': 'form',
            'context': {
                'default_custom_requisition_id': self.id,
                # 'default_requisition_master_ids': self.master_requisition_linked_ids.ids
            }
        }


class RequisitionLineExt(models.Model):
    """This mode used for Master Requisition line."""
    _inherit = "requisition.product.service"

    unit_price = fields.Float(string="Unit Price", default=1.0)
    price_subtotal = fields.Float(string="Subtotal", compute='_compute_price_subtotal')
    last_vendor_id = fields.Many2one('res.partner', string='Vendor', compute='_get_po_last_vendor_id')
    last_cs_id = fields.Many2one('comparative.statement', string="Comparative Statement",
                                 compute='_get_po_last_cs_id')
    po_unit_price = fields.Float(string="Last PO Price", default=0.0, compute='_get_po_unit_price')
    po_subtotal_price = fields.Float(string="Last PO Price", default=0.0, compute='_get_po_subtotal_price')

    @api.depends('product_qty', 'unit_price')
    def _compute_price_subtotal(self):
        for rec in self:
            if rec.product_qty and rec.unit_price:
                rec.price_subtotal = rec.product_qty * rec.unit_price

    def _get_po_line_obj_by_pr_id(self, req_line_id):
        """Get Purchase Order line object filter by Purchase Requisition line id."""
        po_obj = self.env['purchase.order.line'].search([('requisition_line_id', '=', req_line_id)])
        return po_obj

    def _get_po_last_vendor_id(self):
        for rec in self:
            po_obj = self._get_po_line_obj_by_pr_id(rec.id)
            rec.last_vendor_id = po_obj.order_id.partner_id.id

    def _get_po_last_cs_id(self):
        for rec in self:
            po_obj = self._get_po_line_obj_by_pr_id(rec.id)
            rec.last_cs_id = po_obj.order_id.comparative_statement_id.id

    def _get_po_unit_price(self):
        for rec in self:
            po_obj = self._get_po_line_obj_by_pr_id(rec.id)
            rec.po_unit_price = po_obj.price_unit

    def _get_po_subtotal_price(self):
        for rec in self:
            po_obj = self._get_po_line_obj_by_pr_id(rec.id)
            rec.po_subtotal_price = po_obj.price_subtotal

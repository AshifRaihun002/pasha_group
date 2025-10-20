from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class QuotationOrder(models.Model):
    _name = 'quotation.order'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Quotation Order'
    _order = 'id desc'

    name = fields.Char(string="Quotation No.", readonly=True, default='New', required=True, copy=False)
    quotation_date = fields.Date(string="Quotation Date", default=fields.Date.context_today, required=True)
    requester_id = fields.Many2one('res.users', string="Requester", default=lambda self: self.env.user)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    state = fields.Selection(
        [('draft', 'Draft'), ('confirm', 'Confirm'), ('approved', 'Approved'), ('cancel', 'Cancelled')],
        default='draft', string="Status", tracking=True, readonly=True
    )
    quotation_line_ids = fields.One2many(
        'quotation.order.line', 'quotation_id', string="Quotation Lines"
    )
    rfq_id = fields.Many2one('request.for.quotation', string="Request for Quotation", domain=[('state', '=', 'done'), ('comparative_statement_id', '=', False)])
    partner_id = fields.Many2one('res.partner', string="Vendor")
    total_price = fields.Float(string="Total Price", compute='_compute_total_price', store=True)
    purchase_order_id = fields.Many2one('purchase.order', string="Purchase Order")
    terms_and_condition = fields.Html(string='Terms & Condition')
    purchase_requisition_ids = fields.Many2many('requisition.master', string="Purchase Requisition")

    def action_view_rfq(self):
        return {
            'name': 'Request for Quotation',
            'type': 'ir.actions.act_window',
            'res_model': 'request.for.quotation',
            'view_mode': 'form',
            'res_id': self.rfq_id.id,
            'target': 'current',
        }

    @api.onchange('rfq_id')
    def onchange_quotation_order(self):
        qo_lines = []
        for rec in self:
            if rec.rfq_id.comparative_statement_id:
                raise ValidationError("Comparative Statement is already created for this RFQ.")

            rec.quotation_line_ids = None
            qo_lines.extend([(0, 0, {
                'rfq_id': rec.rfq_id.id,
                'rfq_line_id': line.id,
                'purchase_requisition_id': line.requisition_id.id,
                'pr_line_id': line.requisition_line_id.id,
                'product_id': line.product_id.id,
                'specification': line.specification,
                'quantity': line.product_uom_qty,
                'uom_id': line.uom_id.id,
                'unit_price': line.unit_price,
                'price_subtotal': line.price_subtotal,
            }) for line in rec.rfq_id.line_ids if not rec.rfq_id.comparative_statement_id])

            rec.quotation_line_ids = qo_lines
            rec.rfq_id = rec.rfq_id.id
            rec.purchase_requisition_ids = rec.rfq_id.requisition_master_ids.ids


    def unlink(self):
        for rec in self:
            if rec.state not in ('draft', 'cancel'):
                raise UserError(_('Quotation can only be deleted in draft and cancel stage!'))
        return super().unlink()

    def button_view_purchase_order(self):
        self.ensure_one()
        return {
            'name': _('Purchase Order'),
            'type': 'ir.actions.act_window',
            'res_model': 'purchase.order',
            'view_mode': 'form',
            'res_id': self.purchase_order_id.id,
            'target': 'current',
        }

    @api.depends('quotation_line_ids.price_subtotal')
    def _compute_total_price(self):
        for rec in self:
            rec.total_price = sum(rec.mapped('quotation_line_ids').mapped('price_subtotal'))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('quotation.order') or _('New')
        return super(QuotationOrder, self).create(vals_list)

    def button_cancel(self):
        for rec in self:
            rec.state = 'cancel'

    def button_confirm(self):
        for rec in self:
            if rec.state == 'draft':
                rec.state = 'confirm'

    def button_approve(self):
        for rec in self:
            if rec.state == 'confirm':
                rec.state = 'approved'


class QuotationOrderLine(models.Model):
    _name = 'quotation.order.line'
    _description = 'Quotation Order Line'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _order = 'id desc'

    quotation_id = fields.Many2one('quotation.order', string="Quotation Order")
    product_id = fields.Many2one('product.product', string="Product", required=True)
    specification = fields.Text(string="Specification")
    quantity = fields.Float(string="Quantity", required=True)
    unit_price = fields.Float(string="Unit Price", default=1.0)
    price_subtotal = fields.Float(string="Price Subtotal")
    uom_id = fields.Many2one('uom.uom', related='product_id.uom_id', string="UoM")
    rfq_id = fields.Many2one('request.for.quotation', string="Request for Quotation")
    rfq_line_id = fields.Many2one('request.for.quotation.line', string="RFQ Line")
    qo_partner_id = fields.Many2one('res.partner', related='quotation_id.partner_id', string="QO Vendor")
    remarks = fields.Text(string="Remarks")
    purchase_requisition_id = fields.Many2one('requisition.master', string="Purchase Requisition")
    pr_line_id = fields.Many2one('requisition.product.service')
    status = fields.Selection(
        [("chosen", "Chosen"), ("not_chosen", "Not Chosen")],
        default="not_chosen",
        string="Status",
    )
    delivery_date = fields.Date(string="Delivery Date", default=fields.Date.context_today, tracking=True)

    @api.onchange('quantity', 'unit_price')
    def _onchange_price_subtotal(self):
        for rec in self:
            rec.price_subtotal = rec.quantity * rec.unit_price

    @api.constrains('quantity')
    def _check_quantity(self):
        for rec in self:
            if rec.quantity <= 0:
                raise UserError("Quantity must be greater than zero.")

    def button_choose(self):
        for line in self:
            # Search all quotation lines for the same product and rfq
            all_quotation_lines = self.env['quotation.order.line'].search([
                ('rfq_id', '=', line.rfq_id.id),
                ('product_id', '=', line.product_id.id)
            ])

            # Find the lowest price line
            lowest_line = min(all_quotation_lines, key=lambda l: l.unit_price if l.unit_price > 0 else float('inf'))

            # Get cs.product.line to update
            cs_product_line_obj = self.env['cs.product.line'].search([
                ('rfq_id', '=', line.rfq_id.id),
                ('product_id', '=', line.product_id.id)
            ], limit=1, order="id desc")

            if cs_product_line_obj and cs_product_line_obj.status == "chosen":
                raise UserError("Vendor is already choosen for this product.")
            else:
                cs_product_line_obj.write({
                    'selected_partner_id': line.qo_partner_id.id,
                    'unit_price': line.unit_price,
                    'price_subtotal': line.price_subtotal,
                    'lowest_bidding_price': lowest_line.unit_price,
                    'lowest_bidder_id': lowest_line.qo_partner_id.id,
                    'status': "chosen"
                })
                line.status = "chosen"

    def button_unselect(self):
        for line in self:
            cs_product_line_obj = self.env['cs.product.line'].search([
                ('rfq_id', '=', line.rfq_id.id),
                ('product_id', '=', line.product_id.id)
            ], limit=1, order="id desc")

            if cs_product_line_obj and cs_product_line_obj.status == "not_chosen":
                raise UserError("This Vendor has already been not_chosen.")
            else:
                cs_product_line_obj.write({
                    'selected_partner_id': None,
                    'unit_price': 0.0,
                    'price_subtotal': 0.0,
                    'lowest_bidding_price': None,
                    'lowest_bidder_id': None,
                    'status': "not_chosen"
                })
                line.status = "not_chosen"

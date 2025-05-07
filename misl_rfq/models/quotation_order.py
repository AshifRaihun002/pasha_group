from odoo import models, fields, api, _
from odoo.exceptions import UserError


class QuotationOrder(models.Model):
    _name = 'quotation.order'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Quotation Order'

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
    rfq_id = fields.Many2one('request.for.quotation', string="Request for Quotation", readonly=True)
    partner_id = fields.Many2one('res.partner', string="Vendor")
    total_price = fields.Float(string="Total Price", compute='_compute_total_price', store=True)
    vat_and_tax = fields.Selection(
        [('including', 'Including'), ('excluding', 'Excluding')],
        string="VAT and Tax", tracking=True
    )
    payment_terms = fields.Text(string="Payment Terms")
    purchase_order_id = fields.Many2one('purchase.order', string="Purchase Order")
    terms_and_condition = fields.Html(string='Terms & Condition')
    purchase_requisition_ids = fields.Many2many('requisition.master', string="Purchase Requisition")
    purchase_payment_type = fields.Selection(
        [
            ('cash_purchase', 'Cash Purchase'),
            ('credit_purchase', 'Credit Purchase')
        ], string="Purchase Payment Type",
        default="cash_purchase", required=True, tracking=True
    )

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

    quotation_id = fields.Many2one('quotation.order', string="Quotation Order")
    product_id = fields.Many2one('product.product', string="Product", required=True)
    specification = fields.Text(string="Specification")
    quantity = fields.Float(string="Quantity", required=True)
    unit_price = fields.Float(string="Unit Price", default=1.0)
    price_subtotal = fields.Float(string="Price Subtotal", compute='_compute_price_subtotal', store=True)
    uom_id = fields.Many2one('uom.uom', related='product_id.uom_id', string="UoM")
    partner_ids = fields.Many2many('res.partner', string="Vendors")
    rfq_id = fields.Many2one('request.for.quotation', string="Request for Quotation", readonly=True)
    rfq_line_id = fields.Many2one('request.for.quotation.line', string="RFQ Line", readonly=True)
    # qo_payment_method = fields.Selection(related='quotation_id.payment_method', string="Payment Method")
    qo_payment_terms = fields.Text(related='quotation_id.payment_terms', string="Payment Terms")
    qo_vat_tax = fields.Selection(related='quotation_id.vat_and_tax', string="VAT and Tax")
    qo_partner_id = fields.Many2one('res.partner', related='quotation_id.partner_id', string="QO Vendor")
    remarks = fields.Text(string="Remarks")
    purchase_requisition_id = fields.Many2one('requisition.master', string="Purchase Requisition")
    pr_line_id = fields.Many2one('requisition.product.service')

    @api.depends('quantity', 'unit_price')
    def _compute_price_subtotal(self):
        for rec in self:
            if rec.quantity and rec.unit_price:
                rec.price_subtotal = rec.quantity * rec.unit_price

    @api.constrains('quantity')
    def _check_quantity(self):
        for rec in self:
            if rec.quantity <= 0:
                raise UserError("Quantity must be greater than zero.")
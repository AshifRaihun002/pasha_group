from datetime import datetime

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class TenderPurchase(models.Model):
    _name = 'tender.purchase'
    _description = 'Tender Purchase'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Tender Purchase', default="New", required=True, tracking=True, index=True)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company, tracking=True)
    requested_by = fields.Many2one('res.users', string='Requested By', default=lambda self: self.env.user,
                                   tracking=True)
    tender_id = fields.Many2one('tender.floating', string='Tender Floating', required=True, tracking=True)
    vendor_id = fields.Many2one('res.partner', string='Vendor', required=True, domain=[('is_company', '=', True)],
                                tracking=True)
    purchase_date = fields.Date(string='Purchase Date', default=fields.Date.context_today, tracking=True)
    amount_paid = fields.Monetary(string='Amount Paid', tracking=True)
    total_amount = fields.Monetary(string='Total Amount', compute='_compute_total_amount', tracking=True)
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, tracking=True)
    payment_status = fields.Selection([
        ('unpaid', 'Unpaid'),
        ('partially_paid', 'Partially Paid'),
        ('paid', 'Paid'),
    ], default='unpaid', string='Payment Status', tracking=True)
    payment_reference = fields.Char(string='Payment Reference / Invoice', tracking=True)
    payment_date = fields.Date(string='Payment Date')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('paid', 'Paid'),
        ('cancel', 'Cancel')
    ],
        default='draft',
        string='State',
        tracking=True
    )
    purchase_line_ids = fields.One2many(
        'tender.purchase.line',
        'purchase_id',
        string='Purchase Lines'
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _("New")) == _("New"):
                requested_date = datetime.today().date()
                new_seq = self.env['ir.sequence'].next_by_code(self._name, requested_date) or '/'
                vals['name'] = new_seq
        return super(TenderPurchase, self).create(vals_list)

    def action_create_tender_selection(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Generate TS'),
            'res_model': 'tender.selection',
            'target': 'current',
            'view_mode': 'form',
            'context': {
                'default_tender_id': self.tender_id.id,
                'default_tender_purchase_id': self.id,
            }
        }

    def action_create_bank_guarantee(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Bank Guarantee'),
            'res_model': 'bank.guarantee',
            'target': 'current',
            'view_mode': 'form',
            'context': {
                'default_tender_id': self.tender_id.id,
                'default_tender_purchase_id': self.id,
            }
        }

    @api.depends('purchase_line_ids.price_subtotal')
    def _compute_total_amount(self):
        for purchase in self:
            purchase.total_amount = sum(line.price_subtotal for line in purchase.purchase_line_ids)

    def action_mark_paid(self):
        for purchase in self:
            purchase.state = 'paid'
            purchase.payment_status = 'paid'
            purchase.payment_date = fields.Date.today()
            purchase.message_post(body=_("Purchase has been marked as paid."))

    def action_cancel(self):
        for purchase in self:
            if purchase.state not in ['paid']:
                raise ValidationError(_("Only confirmed or paid purchases can be closed."))
            purchase.state = 'cancel'
            purchase.message_post(body=_("Purchase has been Cancel."))


class TenderPurchaseLine(models.Model):
    _name = 'tender.purchase.line'
    _description = 'Tender Purchase Line'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    purchase_id = fields.Many2one(
        'tender.purchase',
        string='Purchase Reference',
        ondelete='cascade',
        index=True
    )
    tender_id = fields.Many2one(
        'tender.floating',
        string='Tender Floating',
        required=True,
        tracking=True
    )
    product_id = fields.Many2one(
        'product.product',
        string='Product',
        required=True
    )
    description = fields.Text(string='Description')
    quantity = fields.Float(
        string='Quantity',
        digits='Product Unit of Measure',
        default=1.0
    )
    uom_id = fields.Many2one(
        'uom.uom',
        string='Unit of Measure',
        related='product_id.uom_id',
        store=True
    )
    price_unit = fields.Float(
        string='Unit Price',
        digits='Product Price'
    )
    price_subtotal = fields.Monetary(
        string='Subtotal',
        compute='_compute_price_subtotal',
        store=True
    )
    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        tracking=True
    )

    @api.depends('quantity', 'price_unit')
    def _compute_price_subtotal(self):
        for line in self:
            line.price_subtotal = line.quantity * line.price_unit

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id:
            self.description = self.product_id.name
            self.price_unit = self.product_id.standard_price

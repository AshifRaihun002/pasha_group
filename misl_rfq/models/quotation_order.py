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
    # payment_method = fields.Selection(
    #     [('cod', 'Cash on Delivery'), ('full_advance', 'Full Advance'), ('others', 'Others')],
    #     string="Payment Method", tracking=True
    # )
    vat_and_tax = fields.Selection(
        [('including', 'Including'), ('excluding', 'Excluding')],
        string="VAT and Tax", tracking=True
    )
    payment_terms = fields.Text(string="Payment Terms")
    purchase_order_id = fields.Many2one('purchase.order', string="Purchase Order")
    terms_and_condition = fields.Html(string='Terms & Condition')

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

    @api.onchange('partner_id')
    def _onchange_partner_id(self):
        """
        Update the unit price for all lines based on the selected vendor.
        """
        for line in self.quotation_line_ids:
            if self.partner_id and line.product_id:
                # Search for supplierinfo records for the selected product and vendor
                supplierinfos = self.env['product.supplierinfo'].search([
                    ('product_tmpl_id', '=', line.product_id.product_tmpl_id.id),
                    ('partner_id', '=', self.partner_id.id)  # Filter for the selected vendor
                ])
                if supplierinfos:
                    # Find the lowest price among the vendor-specific supplierinfos
                    lowest_price = min(supplierinfos.mapped('price'))
                    line.unit_price = lowest_price
                else:
                    line.unit_price = 0.0  # No price found for the vendor-product combination
            elif line.product_id:
                # If no vendor is selected, consider all vendors for the product and get the lowest price
                supplierinfos = self.env['product.supplierinfo'].search([
                    ('product_tmpl_id', '=', line.product_id.product_tmpl_id.id)
                ])
                if supplierinfos:
                    lowest_price = min(supplierinfos.mapped('price'))
                    line.unit_price = lowest_price
                else:
                    line.unit_price = 0.0
            else:
                line.unit_price = 0.0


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
    # qo_delivery_lead_time = fields.Selection(related='quotation_id.delivery_lead_time', string="Delivery Lead Time")
    # qo_loading = fields.Selection(related='quotation_id.loading', string="Loading")
    # qo_unloading = fields.Selection(related='quotation_id.unloading', string="Unloading")
    # qo_transportation = fields.Selection(related='quotation_id.transportation', string="Transportation")
    # qo_shipment_location = fields.Char(related='quotation_id.shipment_location', string="Shipment Location")
    # qo_warranty = fields.Selection(related='quotation_id.warranty', string="Warranty")
    qo_partner_id = fields.Many2one('res.partner', related='quotation_id.partner_id', string="Vendor")
    remarks = fields.Text(string="Remarks")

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
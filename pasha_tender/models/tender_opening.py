from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError


class TenderOpening(models.Model):
    _name = 'tender.opening'
    _description = 'Tender Opening'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(string='Name', copy=False, default='New')
    tender_id = fields.Many2one('tender.floating', string='Tender')
    pe_name = fields.Char(related='tender_id.pe_name', store=True)
    pe_id = fields.Many2one('procuring.entity', related='tender_id.pe_id', store=True, string='Procuring Entity')
    opening_date = fields.Date(string='Opening Date')
    company_id = fields.Many2one('res.company', domain="[('id', '=', company_id)]", string='Company', default=lambda self: self.env.company)
    create_by = fields.Many2one('res.users', string='Created By', default=lambda self: self.env.user)
    tender_opening_line_ids = fields.One2many('tender.opening.line', 'tender_opening_id', string='Tender Opening Lines')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('closed', 'Closed')
    ],
        default='draft',
        string='Status',
        tracking=True
    )
    # estimated_total_cost_price = fields.Float(
    #     string='Estimated Cost Total Price',
    #     related='tender_id.estimated_total_cost_price',
    #     store=True, tracking=True
    # )
    actual_est_total_price = fields.Float(
        string='Actual Estimated Total Price',
        related='tender_id.actual_est_total_price',
        store=True, tracking=True
    )
    total_quantity = fields.Float(
        string='Total Quantity',
        related='tender_id.total_quantity',
        store=True, tracking=True
    )
    tender_product_line_ids = fields.One2many('tender.opening.product.line', 'tender_opening_id', string='Tender Opening Product Lines')
    # contract_number = fields.Char(string='Contract Number')
    # contract_price = fields.Float(string='Contract Price')
    # contract_document = fields.Binary(string='Contract Document')
    # contract_date = fields.Date(string='Contract Date')
    # is_cron_send_mail = fields.Boolean(string='Is Cron Send Mail', default=False)

    # @api.model
    # def contact_mail_send(self):


    def action_view_tender(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Tender',
            'res_model': 'tender.floating',
            'view_mode': 'list,form',
            'domain': [('tender_opening_ids', 'in', self.ids)],
            'context': {'create': False, 'delete': False}
        }

    def action_confirmed(self):
        for rec in self:
            rec.state = 'confirmed'

    def action_close(self):
        for rec in self:
            rec.state = 'closed'

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", _("New")) == _("New"):
                vals["name"] = self.env["ir.sequence"].next_by_code(self._name) or _("New")

        records = super(TenderOpening, self).create(vals_list)

        for rec in records:
            self.env['tender.opening.status'].sudo().create({
                'opening_date': rec.opening_date,
                'company_id': rec.company_id.id,
                'tender_id': rec.tender_id.id,
                # 'name': rec.pe_name,
                'pe_id': rec.pe_id.id,
                'quantity': rec.total_quantity,
                'tender_opening_id': rec.id,
                'tender_opening_status_line_ids': [(0, 0, {
                    'bidder_id': l.bidder_id.id,
                    'quoted_price': l.quoted_price
                }) for l in rec.tender_opening_line_ids]
            })
        return records

    def button_re_tender(self):
        self.ensure_one()
        tf = self.env['tender.floating'].sudo().create({
            'pe_id': self.pe_id.id or False,
            'client_id': self.tender_id.client_id.id,
        })

        if tf:
            self.message_post(body=_(f"Tender has been re-tendered. Floating Ref: {tf.name}"))
            tf.message_post(body=_(f"Tender has been re-tendered from opening: {self.name}"))


class TenderOpeningLine(models.Model):
    _name = 'tender.opening.line'
    _description = 'Tender Opening Line'

    all_tenders_id = fields.Many2one('all.tenders', string='All APP')
    type = fields.Selection([
        ('distribution', 'Distribution Transformer'),
        ('power', 'Power Transformer'),
        ('other', 'Other')
    ], string='Type', default='distribution')
    tender_opening_id = fields.Many2one('tender.opening', string='Tender Opening')
    bidder_id = fields.Many2one('res.partner', string='Bidder')
    quoted_price = fields.Float(string='Total Quoted Price')
    unit_price = fields.Float(string='Quoted Unit Price')
    total_evaluated_loss_capital_price = fields.Float(string='Total Evaluated Loss Capitalization',
                                                      compute='_compute_total_evaluated_loss_capital_price', store=True)
    estimated_amount = fields.Float(string='Estimated Amount')
    difference = fields.Float(string='Difference in %(+/-)')
    status_decision = fields.Selection([
        ('qualified', 'Qualified'),
        ('disqualified', 'Disqualified')
    ], string='Status')
    remarks = fields.Text(string='Remarks')
    iron_loss = fields.Float(string='Iron Loss')
    copper_loss = fields.Float(string='Copper Loss')
    avg_sell_price = fields.Float(string='Average Sell Price')
    evaluated_unit_price = fields.Float(string='Evaluated Unit Price', compute='_compute_evaluated_unit_price', store=True)
    evaluated_total_price = fields.Float(string='Evaluated Total Price', compute='_compute_evaluated_total_price', store=True)
    dollar = fields.Float(string='Dollar')
    nll_dollar = fields.Float(string='NLL/W $')
    ll_dollar = fields.Float(string='LL/W $')
    nll = fields.Float(string='NLL')
    fll = fields.Float(string='FLL')
    nl = fields.Float(string='NL', compute='_compute_nl', store=True, default=0.0)
    fl = fields.Float(string='FL', compute='_compute_fl', store=True, default=0.0)
    total_loss_price = fields.Float(string='Total Loss Price', compute='_compute_total_loss_price', store=True, default=0.0)
    uni_capitalization_price = fields.Float(string='Unit Capitalization Price', compute='_compute_unit_capitalization_price', store=True, default=0.0)
    tender_opening_bidder_ids = fields.One2many('tender.opening.bidder', 'tender_opening_line_id', string='Tender Opening Bidder')

    @api.onchange('tender_opening_id')
    def onchange_tender_opening_id(self):
        for record in self:
            if product_line := record.tender_opening_id.tender_product_line_ids:
                record.tender_opening_bidder_ids = [(0, 0, {
                    'tender_opening_id': product_line.tender_opening_id.id,
                    'tender_opening_line_id': record.id,
                    'product_id': product.product_id.id,
                    'quantity': product.quantity,
                    'uom_id': product.uom_id.id,
                    'unit_price': product.unit_price,
                    'total_price': product.total_price,
                }) for product in product_line]


    @api.depends('type', 'dollar', 'nll_dollar', 'nll')
    def _compute_nl(self):
        for rec in self:
            if rec.type == 'power':
                if rec.dollar and rec.nll_dollar and rec.nll:
                    rec.nl = (rec.nll * 1000 * rec.dollar * rec.nll_dollar)
                else:
                    rec.nl = 0.0
            else:
                rec.nl = 0.0

    @api.depends('type', 'dollar', 'll_dollar', 'fll')
    def _compute_fl(self):
        for rec in self:
            if rec.type == 'power':
                if rec.dollar and rec.ll_dollar and rec.fll:
                    rec.fl = (rec.fll * 1000 * rec.dollar * rec.ll_dollar)
                else:
                    rec.fl = 0.0
            else:
                rec.fl = 0.0

    @api.depends('nl', 'fl')
    def _compute_total_loss_price(self):
        for rec in self:
            rec.total_loss_price = rec.nl + rec.fl

    @api.depends('total_loss_price', 'unit_price')
    def _compute_unit_capitalization_price(self):
        for rec in self:
            rec.uni_capitalization_price = rec.total_loss_price + rec.unit_price

    @api.depends('iron_loss', 'copper_loss', 'avg_sell_price')
    def _compute_evaluated_unit_price(self):
        for rec in self:
            if rec.iron_loss and rec.copper_loss and rec.avg_sell_price:
                rec.evaluated_unit_price = (65432 * rec.avg_sell_price * rec.iron_loss) + (26173 * rec.avg_sell_price * rec.copper_loss)
            else:
                rec.evaluated_unit_price = 0

    @api.depends('tender_opening_id.total_quantity', 'evaluated_unit_price')
    def _compute_evaluated_total_price(self):
        for rec in self:
            if rec.tender_opening_id.total_quantity and rec.tender_opening_id.total_quantity != 0 and rec.evaluated_unit_price:
                rec.evaluated_total_price = rec.evaluated_unit_price * rec.tender_opening_id.total_quantity
            else:
                rec.evaluated_total_price = 0

    @api.depends('quoted_price', 'evaluated_total_price', 'type', 'tender_opening_id.total_quantity')
    def _compute_total_evaluated_loss_capital_price(self):
        for rec in self:
            if rec.type == 'distribution':
                if rec.quoted_price or rec.evaluated_total_price:
                    rec.total_evaluated_loss_capital_price = rec.quoted_price + rec.evaluated_total_price
            elif rec.type == 'power':
                if rec.tender_opening_id.total_quantity and rec.uni_capitalization_price:
                    rec.total_evaluated_loss_capital_price = rec.tender_opening_id.total_quantity * rec.uni_capitalization_price
            else:
                rec.total_evaluated_loss_capital_price = 0

    @api.onchange('quoted_price', 'estimated_amount', 'tender_opening_id.total_quantity')
    def _onchange_quoted_price(self):
        try:
            for rec in self:
                if rec.tender_opening_id.total_quantity and rec.tender_opening_id.total_quantity != 0:
                    rec.unit_price = rec.quoted_price / rec.tender_opening_id.total_quantity
                else:
                    rec.unit_price = 0.0

                if rec.estimated_amount and rec.estimated_amount != 0:
                    rec.difference = ((rec.quoted_price - rec.estimated_amount) / rec.estimated_amount) * 100
                else:
                    rec.difference = 0.0
        except ZeroDivisionError as e:
            raise ValidationError(f"Total Quantity cannot be zero. {e}")


class TenderOpeningProductLine(models.Model):
    _name = 'tender.opening.product.line'
    _description = 'Tender Opening Product Line'

    tender_opening_id = fields.Many2one('tender.opening', string='Tender Opening')
    product_id = fields.Many2one(comodel_name='product.product', string='Product')
    quantity = fields.Float(string='Quantity')
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', related='product_id.uom_id', store=True)
    unit_price = fields.Float(string='Unit Price')
    total_price = fields.Float(string='Total Price')


class TenderOpeningBidder(models.Model):
    _name = 'tender.opening.bidder'
    _description = 'Tender Opening Bidder'

    tender_opening_id = fields.Many2one('tender.opening', string='Tender Opening')
    tender_opening_line_id = fields.Many2one('tender.opening.line')
    product_id = fields.Many2one('product.product', string='Product')
    quantity = fields.Float(string='Quantity')
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', related='product_id.uom_id', store=True)
    unit_price = fields.Float(string='Unit Price')
    total_price = fields.Float(string='Total Price')



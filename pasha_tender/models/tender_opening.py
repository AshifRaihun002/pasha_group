from num2words import num2words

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
    pe_id = fields.Many2one('procuring.entity', string='Procuring Entity')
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
        string='Actual Estimated Total Price', tracking=True
    )
    total_quantity = fields.Float(
        string='Total Quantity', tracking=True
    )
    avg_elec_sell_price = fields.Float(string='Avg. Elec. Sell. Price')
    tender_product_line_ids = fields.One2many(
        'tender.opening.product.line',
        'tender_opening_id',
        string='Tender Opening Product Lines'
    )
    type = fields.Selection([
        ('distribution', 'Distribution Transformer'),
        ('power', 'Power Transformer'),
        ('other', 'Other')
    ], string='Type', default='distribution')
    tender_opening_status_id = fields.Many2one('tender.opening.status', string='Tender Opening Status')
    bid_package_no = fields.Char(string='Bid Package', tracking=True)
    product_id = fields.Many2one('product.product', string='Product', tracking=True)
    dollar = fields.Float(string='Dollar', tracking=True)
    nll_dollar = fields.Float(string='NLL/W $', tracking=True)
    ll_dollar = fields.Float(string='LL/W $', tracking=True)

    @api.onchange('tender_id', 'tender_product_line_ids')
    def _onchange_tender_id(self):
        for rec in self:
            if rec.tender_id:
                rec.pe_id = rec.tender_id.pe_id
                rec.actual_est_total_price = rec.tender_id.actual_est_total_price
                rec.total_quantity = rec.tender_id.total_quantity
                rec.bid_package_no = rec.tender_id.bid_package_no
                rec.product_id = rec.tender_id.product_id
            elif rec.tender_product_line_ids:
                rec.actual_est_total_price  = sum(rec.tender_product_line_ids.mapped('total_price'))
                rec.total_quantity = sum(rec.tender_product_line_ids.mapped('quantity'))
            else:
                rec.actual_est_total_price = 0.0
                rec.total_quantity = 0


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
            status = self.env['tender.opening.status'].sudo().create({
                'opening_date': rec.opening_date,
                'company_id': rec.company_id.id,
                'tender_id': rec.tender_id.id,
                'pe_id': rec.pe_id.id,
                'quantity': rec.total_quantity,
                'tender_opening_id': rec.id,
            })

            rec.tender_opening_status_id = status.id
            rec.tender_opening_line_ids.write({
                'tender_opening_status_id': status.id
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
    tender_opening_id = fields.Many2one('tender.opening', string='Tender Opening')
    product_id = fields.Many2one('product.product', string='Product', related='tender_opening_id.product_id', store=True)
    type = fields.Selection(related='tender_opening_id.type', string='Type', store=True)
    bid_package_no = fields.Char(related='tender_opening_id.bid_package_no', string='Bid Package', store=True)
    bidder_id = fields.Many2one('res.partner', string='Bidder')
    quoted_price = fields.Float(string='Total Quoted Price')
    unit_price = fields.Float(string='Quoted Unit Price')
    total_evaluated_loss_capital_price = fields.Float(string='Total Evaluated Loss Capitalization',
                                                      compute='_compute_total_evaluated_loss_capital_price', store=True)
    estimated_amount = fields.Float(string='Estimated Amount')
    difference = fields.Float(string='Difference in %(+/-)')
    status_decision = fields.Selection([
        ('qualified', 'Qualified'),
        ('disqualified', 'Disqualified'),
        ('awarded', 'Awarded'),
    ], string='Status')
    remarks = fields.Text(string='Remarks')
    iron_loss = fields.Float(string='Iron Loss')
    copper_loss = fields.Float(string='Copper Loss')
    avg_sell_price = fields.Float(string='Average Sell Price')
    avg_elec_sell_price = fields.Float(string='Average Sell Price', related='tender_opening_id.avg_elec_sell_price', store=True)
    evaluated_unit_price = fields.Float(string='Evaluated Unit Price', compute='_compute_evaluated_unit_price', store=True)
    evaluated_total_price = fields.Float(string='Evaluated Total Price', compute='_compute_evaluated_total_price', store=True)
    dollar = fields.Float(string='Dollar', related='tender_opening_id.dollar', store=True)
    nll_dollar = fields.Float(string='NLL/W $', related='tender_opening_id.nll_dollar', store=True)
    ll_dollar = fields.Float(string='LL/W $', related='tender_opening_id.ll_dollar', store=True)
    nll = fields.Float(string='NLL')
    fll = fields.Float(string='FLL')
    nl = fields.Float(string='NL', compute='_compute_nl', store=True, default=0.0)
    fl = fields.Float(string='FL', compute='_compute_fl', store=True, default=0.0)
    total_qty = fields.Float(string='Total Qty', default=0.0)
    total_loss_price = fields.Float(string='Total Loss Price', compute='_compute_total_loss_price', store=True, default=0.0)
    uni_capitalization_price = fields.Float(
        string='Unit Capitalization Price',
        compute='_compute_unit_capitalization_price',
        store=True, default=0.0
    )
    tender_opening_bidder_ids = fields.One2many(
        'tender.opening.bidder',
        'tender_opening_line_id',
        string='Tender Opening Bidder'
    )
    position = fields.Float(string='Position', compute='_compute_update_position', store=True)
    # total_Quoted_price = fields.Float(string='Total Quoted Price', default=0.0)
    total_capitalization_cost = fields.Float(string='Total  Capitalization Cost', default=0.0)

    tender_opening_status_id = fields.Many2one('tender.opening.status', string='Tender Opening Status')

    deviation_from_estimate = fields.Float(string='Deviation from Estimate', compute='_compute_deviation_from_estimate',
                                           store=True, default=0.0)

    @api.onchange('tender_opening_status_id')
    def onchange_tender_opening_status_id(self):
        for rec in self:
            if rec.tender_opening_status_id and rec.tender_opening_status_id.tender_opening_id:
                rec.tender_opening_id = rec.tender_opening_status_id.tender_opening_id

    @api.depends('quoted_price', 'tender_opening_id.actual_est_total_price')
    def _compute_deviation_from_estimate(self):
        for rec in self:
            if rec.quoted_price and rec.tender_opening_id.actual_est_total_price:
                rec.deviation_from_estimate = ((rec.quoted_price - rec.tender_opening_id.actual_est_total_price) / rec.tender_opening_id.actual_est_total_price) * 100
            else:
                rec.deviation_from_estimate = 0

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for rec in records:
            if rec.tender_opening_id and rec.tender_opening_id.tender_opening_status_id:
                rec.tender_opening_status_id = rec.tender_opening_id.tender_opening_status_id.id
        return records

    @api.depends('total_capitalization_cost', 'tender_opening_id.tender_opening_line_ids', 'type', 'quoted_price')
    def _compute_update_position(self):
        """Quotation Order position update based on cs_id.quotation_order_ids"""
        for rec in self:
            if rec.tender_opening_id.tender_opening_line_ids and rec.type in ('distribution', 'power'):
                line_ids = rec.tender_opening_id.tender_opening_line_ids
                sorted_line = sorted(line_ids, key=lambda x: x.total_capitalization_cost)
                for idx, line in enumerate(sorted_line, start=1):
                    line.position = idx
            elif rec.tender_opening_id.tender_opening_line_ids and rec.type == 'other':
                line_ids = rec.tender_opening_id.tender_opening_line_ids
                sorted_line = sorted(line_ids, key=lambda x: x.quoted_price)
                for idx, line in enumerate(sorted_line, start=1):
                    line.position = idx
            else:
                rec.position = 0.0

    @api.onchange('tender_opening_bidder_ids', 'uni_capitalization_price')
    def _onchange_total_Quoted_price(self):
        for rec in self:
            if rec.type == 'distribution':
                rec.quoted_price = sum([bidder.total_price for bidder in rec.tender_opening_bidder_ids]) or 0.0
                rec.total_capitalization_cost = sum([bidder.total_Capitalization_cost for bidder in rec.tender_opening_bidder_ids]) or 0.0
                rec.total_qty = rec.tender_opening_id.total_quantity
            elif rec.type == 'power':
                rec.total_qty = rec.tender_opening_id.total_quantity
                rec.total_capitalization_cost = rec.uni_capitalization_price * rec.tender_opening_id.total_quantity
            else:
                rec.total_qty = rec.tender_opening_id.total_quantity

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

    @api.depends('iron_loss', 'copper_loss', 'avg_elec_sell_price')
    def _compute_evaluated_unit_price(self):
        for rec in self:
            if rec.iron_loss and rec.copper_loss and rec.avg_elec_sell_price:
                rec.evaluated_unit_price = (65432 * rec.avg_elec_sell_price * rec.iron_loss) + (26173 * rec.avg_elec_sell_price * rec.copper_loss)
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
    total_price = fields.Float(string='Total Price', compute='_compute_total_price', inverse='_inverse_total_price',
                               store=True, default=0.0, readonly=False)

    @api.depends('quantity', 'unit_price')
    def _compute_total_price(self):
        for rec in self:
            if rec.quantity and rec.unit_price:
                rec.total_price = rec.quantity * rec.unit_price
            else:
                rec.total_price = 0

    def _inverse_total_price(self):
        for rec in self:
            if rec.quantity:
                rec.unit_price = rec.total_price / rec.quantity if rec.total_price else 0.0

class TenderOpeningBidder(models.Model):
    _name = 'tender.opening.bidder'
    _description = 'Tender Opening Bidder'

    tender_opening_id = fields.Many2one('tender.opening', string='Tender Opening')
    tender_opening_line_id = fields.Many2one('tender.opening.line')
    avg_elec_sell_price = fields.Float(related='tender_opening_id.avg_elec_sell_price', store=True)
    product_id = fields.Many2one('product.product', string='Product')
    quantity = fields.Float(string='Qty')
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', related='product_id.uom_id', store=True)
    unit_price = fields.Float(string='Quoted Unit Price', default=0.0)
    total_price = fields.Float(string='Total Quoted Price(Cp)', default=0.0)
    nll_po = fields.Float(string='NLL in KW (Po)', digits=(16,5))
    fll_po = fields.Float(string='FLL in KW (PFL)', digits=(16,5))
    total_Capitalization_cost = fields.Float(string='Total Capitalization Cost in Taka', digits=(16,5))

    @api.onchange('avg_elec_sell_price', 'nll_po', 'fll_po')
    def onchange_total_Capitalization_cost(self):
        for rec in self:
            rec.total_Capitalization_cost = (
                    (
                        (65432 * rec.avg_elec_sell_price * rec.nll_po) + (
                        26173 * rec.avg_elec_sell_price * rec.fll_po)
                    ) * rec.quantity
            ) + rec.total_price

    @api.onchange('quantity', 'total_price')
    def onchange_total_price(self):
        for rec in self:
            rec.unit_price = rec.total_price / rec.quantity if rec.quantity>0 else 0.0



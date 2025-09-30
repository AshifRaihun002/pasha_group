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
    estimated_total_cost_price = fields.Float(
        string='Estimated Cost Total Price',
        related='tender_id.estimated_total_cost_price',
        store=True, tracking=True
    )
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
                'name': rec.pe_name,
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
            'pe_name': self.pe_name,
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
    bidder_id = fields.Many2one('res.partner', string='Bidder')
    quoted_price = fields.Float(string='Quoted Price')
    unit_price = fields.Float(string='Unit Price')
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

    @api.depends('quoted_price', 'evaluated_total_price')
    def _compute_total_evaluated_loss_capital_price(self):
        for rec in self:
            if rec.quoted_price or rec.evaluated_total_price:
                rec.total_evaluated_loss_capital_price = rec.quoted_price + rec.evaluated_total_price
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




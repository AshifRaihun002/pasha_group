from odoo import api, fields, models, _


class TenderOpening(models.Model):
    _name = 'tender.opening'
    _description = 'Tender Opening'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(string='Name', default='New')
    tender_id = fields.Many2one('tender.floating', string='Tender')
    pe_name = fields.Char(related='tender_id.pe_name')
    opening_date = fields.Date(string='Opening Date')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    create_by = fields.Many2one('res.users', string='Created By', default=lambda self: self.env.user)
    tender_opening_line_ids = fields.One2many('tender.opening.line', 'tender_opening_id', string='Tender Opening Lines')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('closed', 'Closed')],
        default='draft',
        string='Status',
        tracking=True
    )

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
        return super(TenderOpening, self).create(vals_list)


class TenderOpeningLine(models.Model):
    _name = 'tender.opening.line'
    _description = 'Tender Opening Line'

    tender_opening_id = fields.Many2one('tender.opening', string='Tender Opening')
    bidder_id = fields.Many2one('res.partner', string='Bidder')
    quoted_price = fields.Float(string='Quoted Price')
    unit_price = fields.Float(string='Unit Price')
    total_evaluated_loss_capital_price = fields.Float(string='Total Evaluated Loss Capital Price')
    estimated_amount = fields.Float(string='Estimated Amount')
    difference = fields.Float(string='Difference in %(+/-)')
    status_decision = fields.Selection([
        ('qualified', 'Qualified'),
        ('disqualified', 'Disqualified')
    ], string='Status Decision')
    remarks = fields.Text(string='Remarks')

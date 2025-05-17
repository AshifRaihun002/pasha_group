from datetime import datetime
from odoo import api, fields, models, _


class TenderSelection(models.Model):
    _name = 'tender.selection'
    _description = 'Tender Selection Process'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name', default="New", required=True)
    company_id = fields.Many2one(
        'res.company', string='Company',
        default=lambda self: self.env.company,
        tracking=True
    )
    requested_by = fields.Many2one(
        'res.users',
        string='Requested By',
        default=lambda self: self.env.user,
        tracking=True
    )
    tender_id = fields.Many2one('tender.floating', required=True)
    tender_purchase_id = fields.Many2one('tender.purchase', required=True)
    bg_id = fields.Many2one('bank.guarantee', string='Bank Guarantee')
    jv_partner_ids = fields.One2many('joint.venture', 'selection_id', string='JV Partners')
    decision = fields.Selection([
        ('participate', 'Participate'),
        ('not_participate', 'Do Not Participate')], string='Decision')
    remarks = fields.Text('Remarks')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('participating', 'Participating'),
        ('done', 'Done'),
        ('cancel', 'Cancel')],
        default='draft'
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _("New")) == _("New"):
                requested_date = datetime.today().date()
                new_seq = self.env['ir.sequence'].next_by_code(self._name, requested_date) or '/'
                vals['name'] = new_seq
        return super(TenderSelection, self).create(vals_list)

    def action_participate(self):
        self.write({'decision': 'participate', 'state': 'participating'})

    def action_not_participate(self):
        self.write({'decision': 'not_participate', 'state': 'done'})
        self.tender_id.write({'state': 'closed'})

    def action_cancel(self):
        self.write({'state': 'cancel'})

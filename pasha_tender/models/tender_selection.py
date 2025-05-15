from odoo import api, fields, models, _


class TenderSelection(models.Model):
    _name = 'tender.selection'
    _description = 'Tender Selection Process'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name', required=True)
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
    decision = fields.Selection([
        ('participate', 'Participate'),
        ('not_participate', 'Do Not Participate')], string='Decision')
    remarks = fields.Text('Remarks')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('participating', 'Participating'),
        ('cancel', 'Cancel')],
        default='draft'
    )

    def action_participate(self):
        self.write({'state': 'participating'})

    def action_cancel(self):
        self.write({'state': 'cancel'})

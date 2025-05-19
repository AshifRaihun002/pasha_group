from datetime import datetime
from odoo import models, fields, api, _


class JointVenture(models.Model):
    _name = 'joint.venture'
    _description = 'Joint Venture/Partner Information'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char('Name', default="New", required=True)
    tender_id = fields.Many2one('tender.floating', string='Tender Reference', required=True)
    tender_ref = fields.Char(related='selection_id.tender_id.bid_package_no')
    selection_id = fields.Many2one('tender.selection', string='Tender Selection', required=True)
    company_id = fields.Many2one('res.partner', string='Company Name')
    user_id = fields.Many2one('res.users', string='Created By', default=lambda self: self.env.user,
                              tracking=True)
    project_name = fields.Char('Project Name')
    address = fields.Text('Address')
    contact_info = fields.Text('Contact Information')
    work_sharing = fields.Float('Work Sharing Percentage')
    terms_conditions = fields.Html('Terms and Conditions')
    profit_sharing = fields.Float('Profit Sharing Percentage')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('approved', 'Approved'),
        ('cancel', 'Cancel')],
        default='draft',
        string='State',
        tracking=True
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _("New")) == _("New"):
                requested_date = datetime.today().date()
                new_seq = self.env['ir.sequence'].next_by_code(self._name, requested_date) or '/'
                vals['name'] = new_seq
        return super(JointVenture, self).create(vals_list)

    def action_done(self):
        self.write({'state': 'approved'})

    def action_cancel(self):
        self.write({'state': 'cancel'})
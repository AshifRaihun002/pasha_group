from odoo import api, fields, models, _


class BracTermsCondition(models.Model):
    _name = 'po.terms.condition'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Terms And Condition'

    name = fields.Char(string='Title', required=True, copy=False, tracking=True, default='/')
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, string='Company')
    assign_user_ids = fields.Many2many('hr.employee', string='Assign Employee')
    responsible_person_copy = fields.Html(string='Responsible Person (Copy)')
    terms_condition = fields.Html(
        'Terms And Conditions',
        help="Press / to open the editor"
    )
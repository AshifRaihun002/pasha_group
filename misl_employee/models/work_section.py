from odoo import models, fields, api, _


class HrSection(models.Model):
    _name = 'hr.section'
    _description = "HR Section"

    name = fields.Char(string='Name', copy=False, required=True)
    company_id = fields.Many2one('res.company', string='Company')
    department_id = fields.Many2one('hr.department', string='Department',
                                    domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]")
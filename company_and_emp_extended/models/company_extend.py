from odoo import Command, api, fields, models,tools
import base64
import os
import io
from PIL import Image
from odoo.modules.module import get_resource_path
from random import randrange
from odoo.exceptions import ValidationError

class Company(models.Model):
    _inherit = "res.company"

    prefix = fields.Char(string="Company Prefix", help="Unique Prefix for Employee ID")

    @api.constrains('prefix')
    def _check_unique_prefix(self):
        """Enforce uniqueness at the ORM level to prevent conflicts in multi-company setups."""
        for record in self:
            if record.prefix:
                existing_company = self.env['res.company'].search([
                    ('prefix', '=', record.prefix),
                    ('id', '!=', record.id)
                ])
                if existing_company:
                    raise ValidationError("The company prefix must be unique!")




class HrPayrollStructure(models.Model):
    _inherit = 'hr.payroll.structure'

    company_id = fields.Many2one(
        'res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company
    )
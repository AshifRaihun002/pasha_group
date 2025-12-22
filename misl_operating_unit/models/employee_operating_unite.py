from odoo import api, fields, models


class InheritHrEmployee(models.Model):

    _inherit = "hr.employee"

    operating_unit_id = fields.Many2one("operating.unit", string="Operating Unit")

    @api.onchange("company_id")
    def _validate_operating_unit_id(self):
        self.operating_unit_id = (
            self.operating_unit_id
            if self.company_id == self.operating_unit_id.company_id
            else None
        )

class InheritHrEmployeePublic(models.Model):

    _inherit = "hr.employee.public"

    operating_unit_id = fields.Many2one("operating.unit", string="Operating Unit", readonly=True)


class HrDepartment(models.Model):
    _inherit = 'hr.department'

    operating_unit_id = fields.Many2one(
        'operating.unit',
        string="Operating Unit",
        domain="[('company_id', '=', company_id)]"
    )
import time
import babel
from odoo import models, fields, api, tools, _
from datetime import datetime

class InheritHrEmployee(models.Model):
    _name = 'hr.employee.grade'


    name = fields.Char(string="Grade")
    food_bill = fields.Float(string="Food Bill")
    mobile_bill = fields.Float(string="Mobile Bill")
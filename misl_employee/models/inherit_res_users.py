from odoo import models,api
from odoo.exceptions import AccessDenied


class ResUsers(models.Model):
    _inherit = "res.users"

    def api_key_wizard(self):
        raise AccessDenied()

    @api.onchange('login')
    def on_change_login(self):
        if self.login:
            self.email = self.login


class APIKeys(models.Model):
    _inherit = "res.users.apikeys"

    def _check_credentials(self, *, scope, key):
        raise AccessDenied()

    def _generate(self, scope, name):
        raise AccessDenied()

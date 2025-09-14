from odoo import _, models
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    def button_validate(self):
        transfer_group_valid_id = self.env.ref('sales_delivery_report.group_internal_transfer_validate')
        if not self.env.user.has_group('sales_delivery_report.group_internal_transfer_validate'):
            raise UserError(_("You are not allowed to validate internal transfers !.\n"
                "Please ask an administrator to add you to the group: %s"
            ) % transfer_group_valid_id.display_name)
        return super().button_validate()
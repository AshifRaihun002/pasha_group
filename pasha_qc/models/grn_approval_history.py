from odoo import fields, models


class PurchaseGRNApproval(models.Model):
    _name = "grn.approval.history"
    _rec_name = "picking_id"
    _description = "Approval History"

    date = fields.Datetime("Date", default=fields.Datetime.now)
    stage_id = fields.Many2one("approval.line", string="Approval Stage")
    user_id = fields.Many2one(
        "res.users", "Action Taken By", default=lambda self: self.env.user
    )
    action_type = fields.Selection(
        [
            ("authorized", "Authorized"),
            ("sent_back", "Sent Back"),
            ("review", "Review"),
        ],
        required=True,
    )
    picking_id = fields.Many2one(
        comodel_name="stock.picking",
        string="Picking ID",
        required=True,
        ondelete="cascade",
        index=True,
        copy=False,
    )
    note = fields.Text("Note", translate=True)

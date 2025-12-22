# -*- coding: utf-8 -*-
from odoo import api, fields, models


class ResUser(models.Model):
    _inherit = "res.users"

    operating_unit_ids = fields.Many2many(
        "operating.unit",
        "operating_unit_users_rel",
        "user_id",
        "cid",
        string="Operatins Units",
    )
    allowed_operating_unit_ids = fields.Binary(
        compute="_compute_allowed_operating_unit_ids",
        string="Allowed Operating Units",
        readonly=True,
    )

    @api.depends("operating_unit_ids")
    def _compute_allowed_operating_unit_ids(self):
        for rec in self:
            visited = set()
            rec.sudo().allowed_operating_unit_ids = list(visited)

    def dfs(self, visited, parent):
        if parent.id not in visited:
            visited.add(parent.id)
            for child in parent.child_ids:
                self.dfs(visited, child)

from odoo import fields, models, api


class ProjectProjectInherit(models.Model):
    _inherit =  'project.project'

    def action_repair_order_for_embedded(self):
        self.ensure_one()
        return {
            'name': 'Repair Orders',
            'type': 'ir.actions.act_window',
            'res_model': 'repair.order',
            'view_mode': 'list,form',
            'domain': [('project_id', '=', self.id)],
            'context': {'default_project_id': self.id},
        }

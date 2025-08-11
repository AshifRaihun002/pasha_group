from odoo import models, fields, api, _

class InheritMasterRequisition(models.Model):
    _inherit = 'requisition.master'

    # server action button show/hide with : get_views in requisition_master.py
    @api.model
    def get_views(self, views, options=None):
        result = super().get_views(views, options)

        if (result['views'].get('list') and options['action_id'] != self.env.ref(
                'misl_requisition.action_requisition_master_type').id and  options['action_id'] != self.env.ref(
                'misl_requisition.action_general_requisition_master_type').id):
            new_action = []
            for i in result['views'].get('list')['toolbar']['action']:
                if i['id'] != self.sudo().env.ref('misl_requisition.requisition_INV_action').id:
                    new_action.append(i)

            result['views'].get('list')['toolbar']['action'] = new_action

        return result

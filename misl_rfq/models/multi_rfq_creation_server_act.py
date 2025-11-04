from odoo import models, fields, api, _

class InheritMasterRequisition(models.Model):
    _inherit = 'requisition.master'

    @api.model
    def get_views(self, views, options=None):
        result = super().get_views(views, options)

        # Ensure options and keys exist safely
        if (
            result.get('views')
            and result['views'].get('list')
            and options
            and options.get('action_id')
        ):
            current_action_id = options['action_id']
            purchase_action_id = self.env.ref(
                'misl_requisition.action_requisition_purchase_list_menu_action'
            ).id

            # Only run your filter logic if it's NOT the purchase list action
            if current_action_id != purchase_action_id:
                list_view = result['views'].get('list')
                toolbar = list_view.get('toolbar', {})
                actions = toolbar.get('action', [])

                new_actions = []
                for act in actions:
                    # Skip specific action
                    if act['id'] != self.sudo().env.ref('misl_rfq.requisition_master_action').id:
                        new_actions.append(act)

                # Assign only if toolbar exists
                if toolbar:
                    toolbar['action'] = new_actions
                    list_view['toolbar'] = toolbar

        return result

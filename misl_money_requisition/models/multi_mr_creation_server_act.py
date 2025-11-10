from odoo import models, api
import logging
_logger = logging.getLogger(__name__)


class InheritMasterRequisition(models.Model):
    _inherit = 'requisition.master'

    @api.model
    def get_views(self, views, options=None):
        result = super().get_views(views, options)

        try:
            # Ensure all keys exist before accessing them
            list_view = result.get('views', {}).get('list', {})
            toolbar = list_view.get('toolbar', {})
            actions = toolbar.get('action', [])

            if (
                list_view
                and options
                and options.get('action_id')
                and options['action_id'] != self.env.ref(
                    'misl_requisition.action_requisition_purchase_list_menu_action'
                ).id
            ):
                filtered_actions = []
                skip_action_id = self.sudo().env.ref(
                    'misl_money_requisition.requisition_store_action'
                ).id

                for action in actions:
                    if action['id'] != skip_action_id:
                        filtered_actions.append(action)

                # Only update toolbar if it exists
                if 'toolbar' in list_view:
                    list_view['toolbar']['action'] = filtered_actions

        except Exception as e:
            # Optional: Log the issue to help debug without crashing
            _logger.warning("Error in get_views for requisition.master: %s", e)

        return result

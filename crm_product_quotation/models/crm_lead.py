from odoo import fields, models, api
from odoo.exceptions import UserError


class CRMLead(models.Model):
    _inherit = 'crm.lead'

    lead_product_ids = fields.One2many(
        'lead.line', 'lead_line_id', string='Products', copy=True)
    crm_count = fields.Integer(
        string="Quotation", compute="get_quotation_count")
    is_crm_quotation = fields.Boolean('Is CRM Quotation')
    is_won_stage = fields.Boolean(
        related='stage_id.is_won',
        string='Is Won Stage',
        store=True
    )

    def write(self, vals):
        """Override write to detect when CRM lead is marked as lost"""
        # Check if this write operation marks the lead as lost
        for lead in self:
            is_being_lost = False
            
            # Check various ways a lead can be marked as lost
            if 'active' in vals and not vals['active']:
                is_being_lost = True
            elif 'probability' in vals and vals['probability'] == 0:
                is_being_lost = True
            # elif 'stage_id' in vals:
            #     new_stage = self.env['crm.stage'].browse(vals['stage_id'])
            #     if new_stage.probability == 0 and new_stage.id != lead.stage_id.id:
            #         is_being_lost = True
            
            # If lead is being marked as lost, mark related sale orders' projects as lost
            if is_being_lost:
                sale_orders = self.env['sale.order'].search([
                    ('opportunity_id', '=', lead.id),
                    ('project_id', '!=', False)
                ])
                for sale_order in sale_orders:
                    try:
                        sale_order.action_mark_project_lost()
                    except Exception as e:
                        # Log error but don't block the CRM update
                        self.env['ir.logging'].sudo().create({
                            'name': 'crm.lead.mark_lost',
                            'type': 'server',
                            'level': 'warning',
                            'message': f'Failed to mark project as lost for SO {sale_order.name}: {str(e)}',
                            'path': 'crm_product_quotation',
                            'line': '0',
                            'func': 'write'
                        })
        
        return super(CRMLead, self).write(vals)

    def action_quotations_view(self):
        order_line = []
        for record in self.lead_product_ids:
            order_line.append((0, 0, {
                'product_id': record.product_id.id,
                'name': record.name,
                'product_uom_qty': record.product_uom_quantity,
                'price_unit': record.price_unit,
                'tax_id': [(6, 0, record.tax_id.ids)],
            }))
        if self.partner_id:
            for record in self.lead_product_ids:
                if record.product_id and record.name:
                    sale_create_obj = self.env['sale.order'].create({
                        'partner_id': self.partner_id.id,
                        'quotation_title': self.name,
                        'opportunity_id': self.id,
                        'state': "draft",
                        'order_line': order_line,
                        'is_private_sale': True,
                        'order_collected_by': self.create_uid.name,
                    })
                return {
                    'name': "Sale Order",
                    'type': 'ir.actions.act_window',
                    'view_type': 'form',
                    'view_mode': 'form',
                    'res_model': 'sale.order',
                    'view_id': self.env.ref('sale.view_order_form').id,
                    # 'target': "new",
                    'res_id': sale_create_obj.id
                }
            else:
                raise UserError('Enter the "Product" and "Description".')
        else:
            raise UserError('Please select the "Customer/Contact".')

    def open_quotation_from_view_action(self):
        action = self.env["ir.actions.actions"]._for_xml_id(
            "sale.action_quotations_with_onboarding")
        action['domain'] = [
            ('partner_id', '=', self.partner_id.id), ('opportunity_id', '=', self.id)]
        return action

    def get_quotation_count(self):
        count = self.env['sale.order'].search_count(
            [('partner_id', '=', self.partner_id.id), ('opportunity_id', '=', self.id)])
        self.crm_count = count

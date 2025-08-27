# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class HelpdeskTicket(models.Model):
    _inherit = 'helpdesk.ticket'

    repair_order_ids = fields.One2many(
        'repair.order', 'helpdesk_ticket_id',
        string='Repair Orders'
    )
    repair_count = fields.Integer(
        string='Repair Count',
        compute='_compute_repair_count'
    )
    is_repair_needed = fields.Boolean(
        string='Repair Needed',
        help="Check this if the ticket requires a repair order"
    )
    repair_priority = fields.Selection([
        ('0', 'Low'),
        ('1', 'Normal'),
        ('2', 'High'),
        ('3', 'Very High')
    ], string='Repair Priority', default='1')

    @api.depends('repair_order_ids')
    def _compute_repair_count(self):
        for ticket in self:
            ticket.repair_count = len(ticket.repair_order_ids)

    def action_create_repair_order(self):
        """Create a new repair order from the helpdesk ticket"""
        self.ensure_one()
        repair_order = self.env['repair.order'].create({
            'helpdesk_ticket_id': self.id,
            'partner_id': self.partner_id.id,
            'product_id': False,  # Will be set by user
            'priority': self.repair_priority,
            'description': self.description,
        })
        return {
            'name': _('Repair Order'),
            'type': 'ir.actions.act_window',
            'res_model': 'repair.order',
            'res_id': repair_order.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_view_repair_orders(self):
        """View all repair orders related to this ticket"""
        self.ensure_one()
        action = self.env["ir.actions.actions"]._for_xml_id("repair.action_repair_order_tree")
        if len(self.repair_order_ids) > 1:
            action['domain'] = [('id', 'in', self.repair_order_ids.ids)]
        elif len(self.repair_order_ids) == 1:
            form_view = [(self.env.ref('repair.view_repair_order_form').id, 'form')]
            if 'views' in action:
                action['views'] = form_view + [(state, view) for state, view in action['views'] if view != 'form']
            else:
                action['views'] = form_view
            action['res_id'] = self.repair_order_ids.id
        else:
            action = {'type': 'ir.actions.act_window_close'}
        return action

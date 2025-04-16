from odoo import models, fields, api, _
from odoo.exceptions import UserError


class ComparativeStatement(models.Model):
    _name = 'comparative.statement'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'image.mixin']
    _description = 'Comparative Statement'

    name = fields.Char(string='Name', readonly=True, default='New', required=True, copy=False)
    date = fields.Date(string="Date", default=fields.Date.context_today, tracking=True)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    user_id = fields.Many2one('res.users', string='Requested By', default=lambda self: self.env.user)
    rfq_id = fields.Many2one('request.for.quotation', string="Request for Quotation", readonly=True)
    cs_line_ids = fields.One2many('comparative.statement.line', 'comparative_statement_id',
                                  string="Comparative Statement Lines")
    state = fields.Selection([('draft', 'Draft'), ('approval_pending', 'Approval Pending'), ('approved', 'Approved'),
                              ('cancel', 'Cancelled')], default='draft', string="Status", readonly=True)
    approval_stage_id = fields.Many2one(
        'approval.line', string="Approval Stage", domain="[('config_id.approval_type', '=', 'cs')]",
        readonly=True, help="Current approval stage.", default=lambda self: self.env["approval.line"].search(
            [('config_id.approval_type', '=', 'cs')], order="sequence asc", limit=1)
    )
    approval_history_line_ids = fields.One2many('cs.approval.history', 'cs_id', string="Approval History")
    quotation_chosen = fields.Boolean(string="Quotation Chosen", default=False)
    lowest_bidder_id = fields.Many2one('res.partner', string="Lowest Bidder", readonly=True,
                                       compute='_compute_lowest_bidder')
    lowest_bidding_price = fields.Float(string="Lowest Bidding Price", readonly=True,
                                        compute='_compute_lowest_bidding_price')
    selected_partner_id = fields.Many2one('res.partner', string="Selected Vendor")
    purchase_order_id = fields.Many2one('purchase.order', string="Purchase Order")

    def unlink(self):
        for rec in self:
            if rec.state not in ('draft', 'cancel'):
                raise UserError(_('CS can only be deleted in draft and cancel stage!'))

        return super().unlink()

    @api.depends('cs_line_ids')
    def _compute_lowest_bidding_price(self):
        for cs in self:
            total_prices = cs.cs_line_ids.mapped('total_price')
            if total_prices:
                cs.lowest_bidding_price = min(total_prices)
            else:
                cs.lowest_bidding_price = 0.0

    @api.depends('cs_line_ids')
    def _compute_lowest_bidder(self):
        for cs in self:
            total_prices = cs.cs_line_ids.mapped('total_price')
            if not total_prices:
                lowest_bidding_price_line = cs.cs_line_ids.filtered(lambda line: line.total_price == min(total_prices))
                cs.lowest_bidder_id = lowest_bidding_price_line.partner_id.id if lowest_bidding_price_line else False
            else:
                cs.lowest_bidder_id = False

    def _log_approval_history(self, from_stage, to_stage, notes=''):
        self.env['cs.approval.history'].sudo().create({
            'action_type': 'authorized',
            'cs_id': self.id,
            'date': fields.Datetime.now(),
            'stage_id': from_stage.id,
            'user_id': self.env.user.id,
        })

    def action_approve_stage(self):
        self.ensure_one()
        current_stage = self.approval_stage_id
        next_stage = self.env['approval.line'].sudo().search([
            ('config_id.approval_type', '=', 'cs'),
            ('sequence', '>', current_stage.sequence)
        ], order='sequence', limit=1)

        if next_stage and self.env.user in current_stage.user_ids:
            self._log_approval_history(current_stage, next_stage)
            self.approval_stage_id = next_stage.id
            self.state = 'approval_pending'
        elif next_stage and not self.env.user in current_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        elif not next_stage and not self.env.user in current_stage.user_ids:
            raise UserError("You are not allowed to approve this stage.")
        else:
            self.sudo().write({
                'state': 'approved'
            })
            self._apply_selected_vendor()

    def _apply_selected_vendor(self):
        selected_line = self.cs_line_ids.filtered(lambda l: l.status == 'chosen')
        if len(selected_line) > 1:
            raise UserError(_("Please select only one vendor for approval!"))
        elif len(selected_line) == 0:
            raise UserError(_("Please select a vendor for approval!"))
        else:
            self.selected_partner_id = selected_line.partner_id.id

    def action_sent_back(self, notes=''):
        self.ensure_one()
        current_stage = self.approval_stage_id

        # Find the previous stage
        previous_stage = self.env['approval.line'].sudo().search([
            ('config_id.approval_type', '=', 'cs'),
            ('sequence', '<', current_stage.sequence)
        ], order='sequence DESC', limit=1)

        if not previous_stage:
            raise UserError(_("This is the first stage, you cannot send it back further."))

        # Check if the user is allowed to send back to the previous stage
        if previous_stage and self.env.user in current_stage.user_ids:
            # self._log_approval_history(current_stage, previous_stage, notes=notes)
            self.approval_stage_id = previous_stage.id
            self.state = 'approval_pending'
        else:
            raise UserError(_("You are not allowed to send this record back to the previous stage."))

    def button_sent_back(self):
        return {
            'name': "Approval Send Back",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'sent.back.wizard.cs',
            'view_id': self.env.ref('misl_rfq.cs_send_back_note_form').id,
            'target': 'new',
        }

    def button_cancel(self):
        for rec in self:
            rec.state = 'cancel'

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _("New")) == _("New"):
                vals['name'] = self.env['ir.sequence'].next_by_code('comparative.statement') or _("New")
        return super(ComparativeStatement, self).create(vals_list)

    def action_compare_quotation_lines(self):
        quotation_orders = self.mapped('cs_line_ids.quotation_order_id')
        if not quotation_orders:
            raise UserError(_("No quotation orders are linked to this Comparative Statement."))

        ctx = dict(
            self.env.context,
            search_default_groupby_product=True,
            comparative_statement_id=self.id,
        )

        view_id = self.env.ref('misl_rfq.view_quotation_order_line_list').id

        return {
            'name': _('Compare Quotation Lines'),
            'type': 'ir.actions.act_window',
            'view_mode': 'list',
            'res_model': 'quotation.order.line',
            'views': [(view_id, 'list')],
            'domain': [('quotation_id', 'in', quotation_orders.ids)],
            'context': ctx
        }

    def button_create_purchase_order(self):
        self.ensure_one()
        if self.purchase_order_id and self.purchase_order_id.state != 'cancel':
            raise UserError(_("Purchase order already created!"))

        selected_line = self.cs_line_ids.filtered(lambda l: l.status == 'chosen')
        for record in selected_line:
            if not record.quotation_order_id or not record.partner_id:
                raise UserError(_("Please select a vendor for approval!"))

            purchase_order = self.env['purchase.order'].sudo().create({
                'partner_id': record.partner_id.id,
                'date_order': fields.Date.context_today(self),
                'origin': record.quotation_order_id.name,
                'qo_id': record.quotation_order_id.id,
                # 'payment_method': record.quotation_order_id.payment_method,
                'vat_and_tax':record.quotation_order_id.vat_and_tax,
                # 'delivery_lead_time':record.quotation_order_id.delivery_lead_time,
                # 'loading':record.quotation_order_id.loading,
                # 'unloading':record.quotation_order_id.unloading,
                # 'transportation':record.quotation_order_id.transportation,
                # 'shipment_location':record.quotation_order_id.shipment_location,
                # 'warranty':record.quotation_order_id.warranty,
                'payment_terms':record.quotation_order_id.payment_terms,
                'custom_requisition_id': record.rfq_id.requisition_master_id.id,
                # 'requisition_master_ids': [(6, 0, record.rfq_id.requisition_master_ids.ids)],
                'comparative_statement_id': self.id,
                'company_id': self.company_id.id,
                'order_line': [(0, 0, {
                    'product_id': line.product_id.id,
                    'product_uom': line.uom_id.id,
                    'product_qty': line.quantity,
                    'price_unit': line.unit_price,
                    'price_subtotal': line.price_subtotal
                }) for line in record.quotation_order_id.quotation_line_ids]})

            purchase_order.sudo().message_post(
                body=_('This purchase order has been created from the Comparative Statement: %(link)s',
                       link=self._get_html_link()))

            record.quotation_order_id.purchase_order_id = purchase_order.id
            self.quotation_chosen = True
            self.purchase_order_id = purchase_order.id

            return {
                'type': 'ir.actions.act_window',
                'name': _('Purchase Order'),
                'view_mode': 'form',
                'res_model': 'purchase.order',
                'res_id': purchase_order.id,
                'target': 'current',
            }

    def button_view_purchase_order(self):
        self.ensure_one()
        return {
            'name': _('Purchase Order'),
            'type': 'ir.actions.act_window',
            'res_model': 'purchase.order',
            'view_mode': 'form',
            'res_id': self.purchase_order_id.id,
            'target': 'current',
        }

    # def action_prepare_comparative_report_data(self):
    #     self.ensure_one()
    #
    #     report_data = []
    #
    #     for cs_line in self.cs_line_ids:
    #         quotation_order = cs_line.quotation_order_id
    #
    #         for line in quotation_order.quotation_line_ids:
    #             report_data.append({
    #                 'product': line.product_id.name,
    #                 'details': {
    #                     'vendor': quotation_order.partner_id.name,
    #                     'quantity': line.quantity,
    #                     'unit_price': line.unit_price,
    #                     'price_subtotal': line.price_subtotal,
    #                 }
    #             })
    #
    #     return {'report_data': report_data}

    def action_prepare_comparative_report_data(self):
        self.ensure_one()

        product_wise_data = {}
        vendor_totals = {}
        vendor_terms = {}
        vendor_history = {}

        for cs_line in self.cs_line_ids:
            quotation_order = cs_line.quotation_order_id

            for line in quotation_order.quotation_line_ids:
                product_name = line.product_id.name

                if product_name not in product_wise_data:
                    product_wise_data[product_name] = {
                        'product': product_name,
                        'vendors': []
                    }

                product_wise_data[product_name]['vendors'].append({
                    'vendor': quotation_order.partner_id.name,
                    'quantity': line.quantity,
                    'unit_price': line.unit_price,
                    'price_subtotal': line.price_subtotal,
                })

                vendor_name = quotation_order.partner_id.name
                if vendor_name not in vendor_totals:
                    vendor_totals[vendor_name] = 0
                vendor_totals[vendor_name] += line.price_subtotal

                if vendor_name not in vendor_terms:
                    vendor_terms[vendor_name] = {
                        'payment_method': quotation_order.payment_method,
                        'vat_and_tax': quotation_order.vat_and_tax,
                        'delivery_lead_time': quotation_order.delivery_lead_time,
                        'warranty': quotation_order.warranty,
                        'loading': quotation_order.loading,
                        'unloading': quotation_order.unloading,
                        'transportation': quotation_order.transportation,
                        'shipment_location': quotation_order.shipment_location,
                        'payment_terms': quotation_order.payment_terms,
                    }

                purchase_line = self.env['purchase.order.line'].search([
                    ('product_id', '=', line.product_id.id),
                    ('order_id.partner_id', '=', quotation_order.partner_id.id)
                ], order='date_order desc', limit=1)

                if purchase_line:
                    vendor_history[vendor_name] = {
                        'last_purchase_date': purchase_line.order_id.date_order,
                        'purchased_quantity': purchase_line.product_qty,
                        'purchase_price': purchase_line.price_unit,
                    }

        report_data = list(product_wise_data.values())

        return {
            'report_data': report_data,
            'vendor_totals': vendor_totals,
            'vendor_terms': vendor_terms,
            'vendor_history': vendor_history,
        }

    def action_generate_report(self):
        self.ensure_one()

        report_data = self.action_prepare_comparative_report_data()

        return self.env.ref('misl_rfq.action_report_cs').report_action(self)


class ComparativeStatementLine(models.Model):
    _name = 'comparative.statement.line'
    _description = 'Comparative Statement Line'

    rfq_id = fields.Many2one('request.for.quotation', string="RFQ")
    quotation_order_id = fields.Many2one('quotation.order', string="Quotation Order")
    partner_id = fields.Many2one('res.partner', string="Vendor")
    total_price = fields.Float(string="Total Price")
    comparative_statement_id = fields.Many2one('comparative.statement', string="Comparative Statement")
    status = fields.Selection([('chosen', 'Chosen'), ('not_chosen', 'Not Chosen')], default='not_chosen',
                              string="Status")

    # def button_choose(self):
    #     """
    #     Create a purchase order (RFQ) from the selected quotation order and link it to the RFQ.
    #     """
    #     self.ensure_one()
    #
    #     if not self.rfq_id or not self.partner_id:
    #         raise UserError(_("RFQ or Vendor information is missing!"))
    #
    #     if self.comparative_statement_id.state != 'approved':
    #         raise UserError(_("This Comparative Statement is not approved!"))
    #
    #     purchase_order = self.env['purchase.order'].sudo().create({
    #         'partner_id': self.partner_id.id,
    #         'date_order': fields.Date.context_today(self),
    #         'origin': self.quotation_order_id.name,
    #         'qo_id': self.quotation_order_id.id,
    #         'purchase_requisition_ids': [(6, 0, self.rfq_id.purchase_requisition_ids.ids)],
    #         'company_id': self.comparative_statement_id.company_id.id,
    #         'order_line': [(0, 0, {
    #             'product_id': line.product_id.id,
    #             'product_uom': line.uom_id.id,
    #             'product_qty': line.quantity,
    #             'price_unit': line.unit_price,
    #             'price_subtotal': line.price_subtotal
    #         }) for line in self.quotation_order_id.quotation_line_ids]})
    #
    #     purchase_order.sudo().message_post(
    #         body=_('This purchase order has been created from the Comparative Statement: %(link)s',
    #                link=self.comparative_statement_id._get_html_link()))
    #
    #     self.quotation_order_id.purchase_order_id = purchase_order.id
    #     self.comparative_statement_id.quotation_chosen = True
    #     self.status = 'chosen'
    #
    #     return {
    #         'type': 'ir.actions.act_window',
    #         'name': _('Purchase Order'),
    #         'view_mode': 'form',
    #         'res_model': 'purchase.order',
    #         'res_id': purchase_order.id,
    #         'target': 'current',
    #     }

    def button_choose(self):
        for line in self:
            line.status = 'chosen'

    def button_unselect(self):
        for line in self:
            line.status = 'not_chosen'

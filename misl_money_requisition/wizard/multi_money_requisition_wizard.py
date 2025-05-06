from odoo import models, fields, api, _
from odoo.exceptions import UserError


class RequisitionWizard(models.TransientModel):
    _name = 'multi.money.requisition.wizard'
    _description = 'Multi Money Requisition'

    products_service_line_ids = fields.One2many(
        "money.req.wizard.line", "requisition_id", copy=True
    )

    warehouse_id = fields.Many2one('stock.warehouse', 'Source-Location',
                                   default=lambda self: self.env.context.get('default_warehouse_id', False))

    requesting_warehouse = fields.Many2one(
        "stock.warehouse",
        string="Destination Warehouse",
        default=lambda self: self.env.context.get('default_requesting_warehouse', False)
    )
    initiator_id = fields.Many2one(
        "res.users", string="Creator", default=lambda self: self.env.user, readonly=True)

    master_requisition_ids = fields.Many2many(
        'requisition.master',
        string="Selected Requisitions",
        domain=[('state', '=', 'approved')],
        default=lambda self: self.env.context.get('default_requisition_ids', [])
    )
    purchase_requisition_type = fields.Selection(
        [
            ('cash_purchase', 'Cash Purchase'),
            ('credit_purchase', 'Credit Purchase')
        ], string="Purchase Type",
        default=lambda self: self.env.context.get('default_purchase_requisition_type', ''),
        tracking=True
    )

    # master requisition fields:
    item_type = fields.Selection(
        [
            ("consu", "Product/Goods"),
            ("service", "Service"),
            ("money", "Money"),
        ],
        default="consu",
        string="Item Type",
        required=True
    )

    requisition_type = fields.Selection(
        [
            ('budget', "Budget"),
            ("use", "Master"),
            ("inventory", "Inventory"),
            ("purchase", "Purchase"),
            ("money", "Money"),
        ],
        default="money",
        string="Requisition Type",
        required=True
    )

    # prod lines get and added as loaded from mr:

    @api.onchange("master_requisition_ids")
    def onchange_master_requisition_ids(self):
        for rec in self:
            if rec.requisition_type != "purchase" and rec.item_type in ("consu", "service"):
                req_type = rec.requisition_type
                if rec.master_requisition_ids:
                    # Prepare line values for all selected requisitions
                    line_dict_list = []
                    for requisition in rec.master_requisition_ids:
                        line_dict_list.extend(self._prepare_requisition_line_vals(requisition))

                    # Clear previous lines and add new ones
                    rec.products_service_line_ids = [(6, 0, [])]
                    rec.products_service_line_ids = [(0, 0, line) for line in line_dict_list]

                else:
                    rec.products_service_line_ids = [(6, 0, [])]
                    rec.master_requisition_ids = False
                    rec.requisition_type = req_type

    def _prepare_requisition_line_vals(self, requisition):
        """Prepares line values for the wizard based on selected requisitions."""
        line_dict_list = []
        # for line in requisition.product_service_req_id:
        for line in requisition.product_service_money_req_ids:
            actual_remaining = line.product_qty - sum(line.money_money_requisition_line_ids.filtered(
                # actual_remaining = line.product_qty - sum(line.product_service_money_req_ids.filtered(
                lambda l: l.requisition_id.state != 'cancel' and l.money_requisition_id.iou_requisition_type in (
                    'money',)).mapped('product_qty'))

            if actual_remaining == 0:
                pass
            if actual_remaining > 0:  # Ensure only non-zero remaining quantities are added
                line_dict_list.append({
                    "product_id": line.product_id.id,
                    "product_uom_id": line.product_uom_id.id,
                    "product_qty": actual_remaining,
                    "requisition_id": requisition.id,  # Linking line to the correct requisition
                    "money_amount": line.money_amount,
                    "reason": line.reason,
                    "money_requisition_lines_id": line._origin.id,
                    # "periodic_budget_qty": line.periodic_budget_qty,
                })
        return line_dict_list

    def _get_default_warehouse(self):
        for record in self:
            employee = self.env["hr.employee"].search([("user_id", "=", record.create_uid.id)], limit=1)
            if employee:
                warehouse = self.env["stock.warehouse"].search(
                    [], limit=1
                )
                record.requesting_warehouse = warehouse.id if warehouse else False

            else:
                record.requesting_warehouse = False

    # money requisition creation passed from purchase requisitions:
    def action_create_money_requisition(self):
        """Create a single/Multi Money Requisition using only remaining quantities from Purchase Requisition."""
        if not self.master_requisition_ids:
            raise UserError(_("No requisitions selected!"))

        money_requisition_model = self.env['money.requisition']

        # Dictionary to track remaining quantities per Purchase Master requisition line
        remaining_qty_map = {}
        for req in self.master_requisition_ids:
            for line in req.product_service_req_id:
                # for line in req.product_service_money_req_ids:
                total_requested_qty = sum(
                    line.money_money_requisition_line_ids.filtered(
                        lambda
                            l: l.requisition_id.state != 'cancel' and l.money_requisition_id.iou_requisition_type in (
                            'money')
                    ).mapped('product_qty')
                )
                remaining_qty = line.product_qty - total_requested_qty
                remaining_qty_map[line.id] = remaining_qty

        all_lines = []
        for line in self.products_service_line_ids:
            if remaining_qty > 0:
                all_lines.append({
                    'product_id': line.product_id.id,
                    'product_qty': line.product_qty,
                    'product_uom_id': line.product_uom_id.id,
                    'reason': line.reason,
                    "money_amount": line.money_amount,
                    'money_requisition_lines_id': line.money_requisition_lines_id.id
                })

        if not all_lines:
            raise UserError(_("No remaining quantity is available for the selected requisition lines."))

        # Create the merged money requisition
        money_requisition = money_requisition_model.create({
            'name': 'Merged Money Requisition',
            'state': 'draft',
            'employee_id': self.env.user.id,
            'company_id': self.master_requisition_ids[0].company_id.id,
            "iou_requisition_type": self.requisition_type,
            # 'master_requisition_linked_ids': self.master_requisition_ids,
            'purchase_requisition_reference_ids': self.master_requisition_ids,
            # 'product_service_req_id': [(0, 0, line) for line in all_lines],
            'product_service_money_req_ids': [(0, 0, line) for line in all_lines],
        })

        return {
            'type': 'ir.actions.act_window',
            'name': 'Money Requisition',
            'res_model': 'money.requisition',
            'view_mode': 'form',
            'res_id': money_requisition.id,
            'view_id': self.env.ref('misl_money_requisition.money_requisition_master_form').id,
            # 'domain': [('id', '=', money_requisition.id), ('requisition_type', '=', 'money')],
            'domain': [('id', '=', money_requisition.id), ('iou_requisition_type', '=', 'money')],
            'target': 'main',
            'tag': 'reload'
        }


class ProdServWizardLine(models.TransientModel):
    _name = 'money.req.wizard.line'
    _description = 'Multi Money Requisition'

    requisition_id = fields.Many2one('multi.money.requisition.wizard', ondelete='cascade')
    product_id = fields.Many2one('product.product', 'Item', required=True)
    default_code = fields.Char(related='product_id.default_code', string="Internal Reference")
    money_requisition_lines_id = fields.Many2one('requisition.product.service', 'Master Requisition Line')
    product_qty = fields.Float('Requesting Quantity', digits='Product Unit of Measure', default=1, required=True)
    product_uom_id = fields.Many2one('uom.uom', string='UoM', required=True)
    reason = fields.Char(string="Reason")
    company_id = fields.Many2one(
        "res.company",
        "Company",
        default=lambda self: self.env.company,
        index=True,
        readonly=True,
        required=True,
    )
    company_currency = fields.Many2one("res.currency", string='Currency', compute="_compute_company_currency",
                                       compute_sudo=True)
    money_amount = fields.Monetary('Requested Amount(Taka)', currency_field='company_currency',
                                   default=0.0, required=True)

    @api.depends('company_id')
    def _compute_company_currency(self):
        for lead_money in self:
            if not lead_money.company_id:
                lead_money.company_currency = self.env.company.currency_id
            else:
                lead_money.company_currency = lead_money.company_id.currency_id

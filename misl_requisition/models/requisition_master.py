from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

RECEIVING_STATUS = [
    ('full_pending', 'Fully Pending'),
    ('partial', 'Partially Received'),
    ('full', 'Fully Received')
]


class RequisitionMain(models.Model):
    """This model is responsible for all requisition related data and workflows."""
    _name = "requisition.master"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "id desc"
    _description = "Requisition"

    warehouse_id = fields.Many2one('stock.warehouse', 'Source-Warehouse', store=True,
                                   ondelete='cascade',
                                   help='Default Warehouse ID',
                                   efault=lambda self: self.env.company.id and self.env['stock.warehouse'].search(
                                       [('company_id', '=', self.env.company.id)], limit=1),
                                   domain=lambda self: [('company_id', '=', self.env.company.id)],readonly=True)
    source_location_id = fields.Many2one(
        "stock.location",
        string="Source Location",
        domain="[('id', 'in', allowed_source_location_ids)]",
    )
    allowed_source_location_ids = fields.Many2many(
        "stock.location",
        compute="_compute_allowed_source_location_ids",
        store=False,
    )

    name = fields.Char(string="Requisition ID", copy=False, default=False)
    master_requisition = fields.Many2one(
        "requisition.master",
        string="Store Requisition",
        tracking=True, index=True, ondelete='restrict'
    )

    master_requisition_linked_ids = fields.Many2many(
        'requisition.master',
        'requisition_master_rel',
        'source_id',
        'dest_id',
        string='Store Requisitions'
    )

    master_requisition_linked_domain_ids = fields.Many2many(
        'requisition.master',
        compute='_compute_master_requisition_domain_linked_ids',
        store=False
    )
    purchase_requisition_type = fields.Selection(
        [
            ('cash_purchase', 'Cash Purchase'),
            ('credit_purchase', 'Credit Purchase')
        ], string="Purchase Type",
        default="cash_purchase", required=True, tracking=True
    )
    def _default_employee(self):
        return self.env["hr.employee"].search(
            [("user_id", "=", self.env.user.id)], limit=1
        )

    # def _get_default_warehouse(self):
    #     for record in self:
    #         employee = self.env["hr.employee"].search([("user_id", "=", record.create_uid.id)], limit=1)

            # if employee:
            #     warehouse = self.env["stock.warehouse"].search(
            #         [], limit=1
            #     )
            #     record.requesting_warehouse = warehouse.id if warehouse else False
            #
            # else:
            #     record.requesting_warehouse = False

    def _get_default_department(self):
        emp = self.env["hr.employee"].search(
            [("user_id", "=", self.env.user.id)], limit=1
        )
        return emp.department_id if emp.department_id else False

    @api.depends('requisition_type', 'master_requisition_linked_ids')
    def _compute_master_requisition_domain_linked_ids(self):
        for rec in self:
            if rec.requisition_type == 'purchase' or rec.requisition_type == 'inventory':
                all_ids = self.env['requisition.master'].search([
                    ("requisition_type", "=", "use"),
                    ("state", "=", "approved"),
                    ("item_type", "in", ("consu", "service")),
                ])
                selected_ids = rec.master_requisition_linked_ids.ids
                filtered = all_ids.filtered(lambda r: r.id not in selected_ids)
                rec.master_requisition_linked_domain_ids = filtered
            else:
                rec.master_requisition_linked_domain_ids = False

    def action_create_internal_transfer(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Internal Transfer',
            'res_model': 'stock.picking',
            'view_mode': 'form,list',
            'target': 'current',
            'context': {
                'default_custom_requisition_id': self.id,
                'default_user_id': self.env.uid,
                'default_is_internal': True,
                'default_location_id': self.source_location_id.id if self.source_location_id else False,
                'default_location_dest_id': self.location_id.id if self.location_id else False,
            },
            'domain': [('custom_requisition_id', '=', self.id)],
        }

    requisition_master_rel = fields.Many2one('requisition.master', string='Money-Requisition.',
                                             domain=[('requisition_type', 'in', ('purchase', 'inventory'))],
                                             ondelete='restrict')

    requisition_line_ids = fields.One2many(
        "requisition.line", "requisition_id", string="Requisition Line"
    )
    manpower_requisition_id = fields.One2many("requisition.manpower", "requisition_id")
    money_requisition_id = fields.One2many("requisition.money", "requisition_id",
                                           string="Money-Requisition")
    product_service_req_id = fields.One2many(
        "requisition.product.service", "requisition_id", copy=True
    )
    product_service_money_req_ids = fields.One2many(
        "requisition.product.service", "requisition_id", copy=True
    )
    initiator_id = fields.Many2one(
        "res.users", string="Creator", default=lambda self: self.env.user, tracking=True
    )

    employee_id = fields.Many2one(
        "hr.employee",
        "Requisitioner",
        default=lambda self: self._default_employee(),
        required=True, tracking=True
    )
    company_id = fields.Many2one(
        "res.company",
        "Company",
        default=lambda self: self.env.company,
        index=True,
        readonly=True,
        required=True, tracking=True
    )
    department_id = fields.Many2one(
        "hr.department", string="Department", related="employee_id.department_id"
    )
    job_title = fields.Char(
        related="employee_id.job_title", string="Designation", index=True, readonly=True
    )

    item_type = fields.Selection(
        [
            ("consu", "Product/Goods"),
            ("service", "Service"),
            ("manpower", "Manpower"),
            ("money", "Money"),
        ],
        default="consu",
        string="Item Type",
        required=True, tracking=True
    )
    requisition_date = fields.Datetime(
        "Requisition Date", copy=False, default=fields.Datetime.now, index=True, tracking=True
    )
    date_required = fields.Datetime(
        "Date Required", copy=False, index=True, default=fields.Datetime.now, tracking=True
    )
    description = fields.Text(string="Reason", tracking=True)
    requesting_warehouse = fields.Many2one(
        "stock.warehouse",
        string="Destination Warehouse",
        required=True,
        default=lambda self: self.env.company.id and self.env['stock.warehouse'].search(
            [('company_id', '=', self.env.company.id)], limit=1),
        domain=lambda self: [('company_id', '=', self.env.company.id)],
        tracking=True
    )

    location_id = fields.Many2one("stock.location", string="Destination Location",
        domain="[('id', 'in', allowed_location_ids), '|', ('company_id', '=', False), ('company_id', '=', company_id)]"
    )

    allowed_location_ids = fields.Many2many(
        "stock.location",
        compute="_compute_allowed_locations",
        store=False,
    )

    @api.depends('warehouse_id')
    def _compute_allowed_source_location_ids(self):
        for rec in self:
            if rec.warehouse_id:
                rec.allowed_source_location_ids = self.env['stock.location'].search([
                    ('id', 'child_of', rec.warehouse_id.view_location_id.id),
                    ('usage', '=', 'internal')
                ])
            else:
                rec.allowed_source_location_ids = self.env['stock.location'].browse([])

    @api.depends('requesting_warehouse')
    def _compute_allowed_locations(self):
        for rec in self:
            if rec.requesting_warehouse:
                rec.allowed_location_ids = self.env['stock.location'].search([
                    ('id', 'child_of', rec.requesting_warehouse.view_location_id.id),
                    ('usage', '=', 'internal')
                ])
            else:
                rec.allowed_location_ids = self.env['stock.location'].browse([])

    # @api.onchange('requesting_warehouse')
    # def _onchange_requesting_warehouse(self):
    #     for rec in self:
    #         if rec.requesting_warehouse:
    #             rec.location_id = rec.requesting_warehouse.lot_stock_id  # default stock location

    requester_department_id = fields.Many2one('hr.department', string='Requesting Department',
                                              default=_get_default_department, tracking=True)
    requested_amount = fields.Float(
        "Requested Amount", compute="_compute_total_amount", store=True
    )
    total_amount = fields.Float(
        "Approved Amount", compute="_compute_total_amount", store=True
    )
    # comment-for-upgrade
    requisition_type = fields.Selection(
        [
            ("use", "Store"),
            ("inventory", "Inventory"),
            ("purchase", "Purchase"),
            ('budget', "Budget")
        ],
        default="use",
        string="Requisition Type",
        required=True, tracking=True
    )

    ################### APPROVAL PROCESS CODE START ######################

    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("confirmed", "Approval Pending"),
            ("approved", "Approved"),
            ('closed', "Closed"),
            ("cancel", "Cancelled"),
        ],
        string="Status",
        copy=False,
        default="draft",
        readonly=True,
        required=True,
        tracking=True,
    )

    # creating PR from SR-form view Button:
    def create_purchase_requisition(self):
        purchase_requisition_model = self.env['requisition.master']

        # Dictionary to track remaining quantities per Store Requisition line
        remaining_qty_map = {}
        for line in self.product_service_req_id:
            total_requested_qty = sum(
                line.requisition_line_ids.filtered(
                    lambda l: l.requisition_id.state != 'cancel' and l.requisition_type in ('purchase', 'inventory')
                ).mapped('product_qty')
            )
            remaining_qty = line.product_qty - total_requested_qty
            remaining_qty_map[line.id] = remaining_qty

        all_lines = []

        for line in self.product_service_req_id:
            remaining_qty = remaining_qty_map.get(line.id, 0)
            if remaining_qty > 0:
                all_lines.append({
                    'product_id': line.product_id.id,
                    'master_requisition_id': line.id,
                    # "requisition_id": self.id,
                    "master_requisition_line_id": line.id,
                    'product_qty': line.product_qty,
                    'product_uom_id': line.product_uom_id.id,
                    'reason': line.reason,
                })

        if not all_lines:
            raise UserError(_("No remaining quantity is available for the selected requisition lines. "
                              "\nSince, already purchase requisition is created for this store requisition"))

        # Auto-derive PRs based on product lines or warehouse
        linked_store_req_prs = self.env['requisition.master'].search([
            ('warehouse_id', '=', self.warehouse_id.id),
            ('state', '=', 'approved'),
            ('requisition_type', '=', 'use'),
            ('id', '=', self.id)
        ])

        if not linked_store_req_prs:
            raise UserError(_("No approved Store Requisitions found for this warehouse."))

        # Create the merged purchase requisition
        purchase_requisition = purchase_requisition_model.create({
            'state': 'draft',
            'initiator_id': self.env.user.id,
            'employee_id': self.env["hr.employee"].search([("user_id", "=", self.env.user.id)], limit=1).id,
            'company_id': linked_store_req_prs[0].company_id.id,
            "requisition_type": 'purchase',

            'description': self.description,
            'requesting_warehouse': self.requesting_warehouse.id,
            'location_id': self.location_id.id,
            'master_requisition_linked_ids': [(6, 0, linked_store_req_prs.ids)],
            'product_service_req_id': [(0, 0, line) for line in all_lines],
        })

        # Checking each parent store requisition if all lines are consumed

        no_remaining_qty = True
        for line in self.product_service_req_id:
            total_used = sum(
                line.requisition_line_ids.filtered(
                    lambda l: l.requisition_id.state != 'cancel' and
                              l.requisition_type in ('purchase', 'inventory')
                ).mapped('product_qty')
            )
            if line.product_qty - total_used > 0:
                no_remaining_qty = False
                break

        if no_remaining_qty:
            self.write({'state': 'closed'})

        return {
            'type': 'ir.actions.act_window',
            'name': 'Purchase Requisition',
            'res_model': 'requisition.master',
            'view_mode': 'form',
            'res_id': purchase_requisition.id,
            'view_id': self.env.ref('misl_requisition.requisition_master_form').id,
            'domain': [('id', '=', purchase_requisition.id), ('requisition_type', '=', 'purchase')],
            'context': {
                'default_requisition_type': 'purchase'
            },
            'target': 'main',
            'tag': 'reload'
        }

    def action_open_requisition_wizard(self):
        if any(requisition_type == 'purchase' for requisition_type in self.mapped('requisition_type')):
            raise ValidationError(
                "You can't Generate the Purchase Requisition, If selected items Requisition type are Purchase.")

        if not all(state == 'approved' for state in self.mapped('state')):
            raise UserError(_("You can create purchase requisitions only for Approved Requisitions!"))
        else:
            """Opens the wizard to select approved requisitions"""
            context = {}
            if len(self.ids) == 1:
                context = {
                    'default_initiator_id': self.initiator_id,
                    'default_requisition_ids': self.ids,
                    'default_warehouse_id': self.warehouse_id,
                    'default_requesting_warehouse': self.requesting_warehouse.id,
                    'default_location_id': self.location_id.id,
                }
            else:
                context = {
                    'default_requisition_ids': self.ids,
                }

            return {
                'type': 'ir.actions.act_window',
                'name': 'Create Purchase Requisition',
                'res_model': 'multi.purchase.requisition.wizard',
                'view_mode': 'form',
                'target': 'new',
                'context': context,
            }

    # multi Master req to Inv req:
    def action_open_requisition_inventory_wizard(self):
        if not all(state == 'approved' for state in self.mapped('state')):
            raise UserError(_("You can create Inventory requisitions only for Approved Requisitions!"))
        else:
            """Opens the wizard to select approved requisitions"""
            return {
                'type': 'ir.actions.act_window',
                'name': 'Create Inventory Requisition',
                'res_model': 'multi.purchase.requisition.wizard',
                'view_mode': 'form',
                'target': 'new',
                'context': {
                    'default_initiator_id': self.initiator_id,
                    'default_requisition_ids': self.ids,
                    'default_warehouse_id': self.warehouse_id,
                    'default_requesting_warehouse': self.requesting_warehouse,
                    'default_requisition_type': "inventory",
                }
            }

    is_approved = fields.Boolean(
        string="Is Approved",
        default=False
    )
    source_type = fields.Selection(
        [("none", "None"),
         ('budget', "Budget")], string="Source Type", default="none", tracking=True
    )

    agreement_ids = fields.One2many(
        "purchase.requisition",
        "custom_requisition_id",
        string="Purchase Agreements",
        copy=False,
        readonly=False,
    )
    purchase_ids = fields.One2many(
        "purchase.order",
        "custom_requisition_id",
        string="RFQs/Orders",
        copy=False,
        readonly=False,
    )

    master_purchase_ids = fields.One2many(
        "purchase.order",
        "master_requisition_id",
        string="Master RFQs/Orders",
        copy=False,
        readonly=False,
    )
    po_count = fields.Integer(compute="_compute_po_number", string="Number of Orders")

    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage", compute="trigger_requisition_type",
                                        store=True, readonly=True, help="Current approval stage.")

    @api.depends('requisition_type')
    def trigger_requisition_type(self):
        if self.requisition_type:
            approval = self.env['approval.line'].search(
                [('config_id.approval_type', '=', self.requisition_type), ('company_id', '=', self.env.company.id)],
                order="sequence asc", limit=1,
            )
            self.approval_stage_id = approval

    # @api.depends('requisition_type')
    # def trigger_requisition_type(self):
    #     if self.requisition_type:
    #         approval = self.env['approval.line'].search(
    #             [('config_id.approval_type', '=', self.requisition_type), ('company_id', '=', self.env.company.id)],
    #             order="sequence asc", limit=1
    #         )
    #         self.approval_stage_id = approval

    transfer_ids = fields.One2many(
        "stock.picking", "custom_requisition_id", string="Transfer Ids"
    )
    transfer_count = fields.Integer(
        compute="_compute_transfer_number", string="Number Of Transfers"
    )
    purchase_requisition_ids = fields.One2many(
        "requisition.master",
        "master_requisition",
        string="Purchase Requisitions",
        domain=[("requisition_type", "=", "purchase")],
    )
    purchase_requisition_count = fields.Integer(
        compute="_compute_purchase_requisition", string="No of Purchase Requisition"
    )
    sr_stock_transfer_count = fields.Integer(
        compute="_compute_transfer_count", string="No of SR Transfer"
    )
    inventory_requisition_ids = fields.One2many(
        "requisition.master",
        "master_requisition",
        string="Inventory Requisitions",
        domain=[("requisition_type", "=", "inventory")],
    )
    inventory_requisition_count = fields.Integer(
        compute="_compute_inventory_requisition", string="No of Inventory Requisition"
    )

    money_requisition_ids = fields.One2many(
        "requisition.master",
        "master_requisition",
        string="Money Requisitions",
    )
    money_requisition_count = fields.Integer(
        compute="_compute_money_requisition", string="No of Money Requisition"
    )

    agreement_count = fields.Integer(
        compute="_compute_agreement_number", string="Number of orders"
    )
    recruitment_status = fields.Boolean(default=False)

    manpower_requisition_ids = fields.One2many(
        "requisition.master",
        "master_requisition",
        string="Manpower Requisitions",
    )
    manpower_requisition_count = fields.Integer(
        compute="_compute_manpower_requisition", string="No of Purchase Requisitions"
    )
    budget_requisition_id = fields.Many2one('requisition.master', string='Budget', ondelete='restrict',
                                            domain=[('requisition_type', '=', 'budget')])
    master_requisition_ids = fields.One2many('requisition.master', 'budget_requisition_id',
                                             string='Store Requisitions List',
                                             domain=[('requisition_type', '=', 'use')])

    master_requisition_count = fields.Integer(compute='compute_master_requisition_count',
                                              string='No. of Store Requisitions')
    color = fields.Integer(string="Color Index", help="Color")
    is_fully_received = fields.Boolean(string='Is Fully Received', compute='compute_is_fully_received')
    approval_history_ids = fields.One2many('approval.history', 'requisition_id', string='Approval History',
                                           readonly=True)
    method = fields.Selection(
        [
            ('internal', 'Internal'),
            ('external', 'External')
        ], string='Requisition Method', default='internal', tracking=True
    )
    master_requisition_domain_ids = fields.Binary(compute='_compute_master_requisition_domain_ids')
    total_received_money = fields.Float(string='Total Received Money', compute='_compute_total_received_money',
                                        store=True)
    remaining_amount = fields.Float(string='Total Remaining Amount', compute='_compute_remaining_amount', store=True)
    receiving_status = fields.Selection(selection=RECEIVING_STATUS, string='Receiving Status',
                                        compute='_compute_receiving_status', store=True)
    money_purchase_id = fields.Many2one("purchase.order", copy=False, string='Purchase Order')
    money_purchase_domain_ids = fields.Binary(compute='_compute_money_purchase_domain_ids')

    # _sql_constraints = [('name_uniq', 'unique (name)', "Requisition name already exists !")]

    @api.depends('product_service_req_id.product_qty', 'product_service_req_id.received_qty')
    def _compute_receiving_status(self):
        for rec in self:
            total_received_qty = sum(line.received_qty for line in rec.product_service_req_id)
            total_requested_qty = sum(line.product_qty for line in rec.product_service_req_id)
            if total_received_qty == 0:
                rec.receiving_status = 'full_pending'
            elif total_received_qty < total_requested_qty:
                rec.receiving_status = 'partial'
            elif total_received_qty >= total_requested_qty:
                rec.receiving_status = 'full'
                rec.action_close()

    @api.depends('item_type', 'requisition_type', 'total_amount', 'total_received_money')
    def _compute_remaining_amount(self):
        for rec in self:
            if rec.item_type == 'money' and rec.requisition_type == 'use':
                rec.remaining_amount = rec.total_amount - rec.total_received_money
            else:
                rec.remaining_amount = 0

    @api.depends('money_requisition_id.received_money', 'item_type', 'requisition_type')
    def _compute_total_received_money(self):
        for rec in self:
            if rec.item_type == 'money' and rec.requisition_type == 'use':
                rec.total_received_money = sum(line.received_money for line in rec.money_requisition_id)

            else:
                rec.total_received_money = 0

    @api.depends('requisition_type')
    def _compute_master_requisition_domain_ids(self):
        for rec in self:
            if rec.requisition_type == 'purchase':
                domain = [("requisition_type", "=", "use"),
                          ("state", "=", "approved"),
                          ("item_type", "in", ("consu", "service"))]

            else:
                domain = [("requisition_type", "=", "use"),
                          ("state", "=", "approved"),
                          ("item_type", "=", "consu")]

            master_requisition_linked_ids = self.env['requisition.master'].search(domain).ids
            rec.master_requisition_domain_ids = master_requisition_linked_ids

    @api.depends('master_requisition')
    def _compute_money_purchase_domain_ids(self):
        for rec in self:
            if rec.master_requisition:
                domain = [('master_requisition_id', '=', rec.master_requisition.id)]

            else:
                domain = [("master_requisition_id", "=", False)]

            rec.money_purchase_domain_ids = self.env['purchase.order'].search(domain).ids

    @api.depends('product_service_req_id.remaining_qty')
    def compute_is_fully_received(self):
        for rec in self:
            if rec.item_type in ('consu', 'service'):
                if any(rec.product_service_req_id.mapped('remaining_qty')):
                    rec.is_fully_received = False
                else:
                    rec.is_fully_received = True

            else:
                rec.is_fully_received = False

    @api.depends("money_requisition_id.amount", "money_requisition_id.line_state")
    def _compute_total_amount(self):
        for total in self:
            total.total_amount = sum(
                line.amount
                for line in total.money_requisition_id
                if line.line_state == "approved"
            )
            total.requested_amount = sum(
                line.amount for line in total.money_requisition_id
            )
            print(total.total_amount, total.requested_amount)

    def _compute_po_number(self):
        for requisition in self:
            requisition.po_count = len(requisition.purchase_ids)

    def _compute_purchase_requisition(self):
        for requisition in self:
            # requisition.purchase_requisition_count = len(  requisition.purchase_requisition_ids
            requisition.purchase_requisition_count = len(
                self.env['requisition.master'].sudo().search([('requisition_type', '=', 'purchase'), '|',
                                                              ('master_requisition', '=', requisition.id),
                                                              ('master_requisition_linked_ids', 'in', requisition.id),
                                                              ])
            )

    def _compute_transfer_count(self):
        for srt in self:
            srt.sr_stock_transfer_count = self.env['stock.picking'].sudo().search_count([
                ('custom_requisition_id.master_requisition_linked_ids', 'in', srt.id)
            ])

    def action_store_requisition_transfer_list_counter(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Stock Transfer'),
            'res_model': 'stock.picking',
            'target': 'current',
            'view_mode': 'list,form',
            'domain': [('custom_requisition_id.master_requisition_linked_ids', 'in', self.id)],
            'context': {'create': False, 'edit': False, 'delete': False}
        }



    def _compute_inventory_requisition(self):
        for requisition in self:
            requisition.inventory_requisition_count = len(
                requisition.inventory_requisition_ids
            )

    def _compute_money_requisition(self):
        for requisition in self:
            requisition.money_requisition_count = len(
                requisition.money_requisition_ids
            )

    def _compute_transfer_number(self):
        for requisition in self:
            requisition.transfer_count = len(requisition.transfer_ids)

    def _compute_manpower_requisition(self):
        for requisition in self:
            requisition.manpower_requisition_count = len(requisition.manpower_requisition_ids)

    def compute_master_requisition_count(self):
        for requisition in self:
            requisition.master_requisition_count = len(
                requisition.master_requisition or requisition.master_requisition_linked_ids)
            # requisition.master_requisition_ids or requisition.master_requisition_linked_ids)
            # requisition.master_requisition_count = len(
            #     self.env['requisition.master'].sudo().search([('requisition_type', '=', 'use'), '|',
            #                                                   ('master_requisition', '=', requisition.id),
            #                                                   ('master_requisition_linked_ids', 'in', requisition.id),
            #                                                   ])
            # )
            # print(".................",requisition.master_requisition_count)

    def action_requisition_master_list_counted(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Store Requisition'),
            'res_model': 'requisition.master',
            'target': 'current',
            'view_mode': 'list,form',
            'domain': [('requisition_type', '=', 'use'), '|', ('id', '=', self.master_requisition.id),
                       ('id', 'in', [mid.id for mid in self.master_requisition_linked_ids])],
            'context': {'create': False, 'edit': False, 'delete': False}
        }

    @api.model
    def _read_group_stage_ids(self, stages, domain, order):
        return self.env["approval.config"].search([], order=order)
        # search_domain = []
        # stage_ids = stages._search(
        #     search_domain, order=order, access_rights_uid=SUPERUSER_ID
        # )
        # return stages.browse(stage_ids)

    @api.onchange("requisition_type", "item_type")
    def onchange_type_id(self):
        for rec in self:
            # domain_approval_conf = [("approval_type", "=", rec.requisition_type),
            #                         ('approval_module', '=', 'misl_requisition')]
            # rec.stage_id = (
            #     self.env["approval.config"].search(domain_approval_conf, limit=1).id
            # )
            if rec.requisition_type in ("inventory", "purchase"):
                rec.item_type = "consu"

    def _compute_agreement_number(self):
        for requisition in self:
            requisition.agreement_count = len(requisition.agreement_ids)

    @api.onchange("master_requisition")
    def onchange_master_requisition(self):
        for rec in self:
            if rec.requisition_type != "use" and rec.item_type in (
                    "consu",
                    "service",
            ):
                req_type = rec.requisition_type
                if rec.master_requisition:
                    rec.method = rec.master_requisition.method
                    rec.description = rec.master_requisition.description
                    line_dict_list = self._prepare_requisition_line_vals(rec)
                    rec.product_service_req_id = [(6, 0, [])]
                    rec.product_service_req_id = [
                        (0, 0, dict_item) for dict_item in line_dict_list
                    ]
                    #
                    # rec.requester_operating_unit = rec.master_requisition.requester_operating_unit.id

                    rec.requester_department_id = rec.master_requisition.requester_department_id.id
                    rec.date_required = rec.master_requisition.date_required
                else:
                    rec.product_service_req_id = [(6, 0, [])]
                    rec.master_requisition = False
                    rec.requisition_type = req_type
            elif rec.requisition_type == "recruit" and rec.item_type == "manpower":
                req_type = rec.requisition_type
                if rec.master_requisition:
                    rec.method = rec.master_requisition.method
                    lines = [
                        {
                            "job_id": line.job_id,
                            "no_of_employees": line.no_of_employees,
                            "deadline": line.deadline,
                            "reason": line.reason,
                        }
                        for line in rec.master_requisition.manpower_requisition_id
                    ]

                    rec.manpower_requisition_id = [(6, 0, [])]
                    rec.manpower_requisition_id = [(0, 0, item) for item in lines]
                    #
                    # rec.requester_operating_unit = rec.master_requisition.requester_operating_unit.id

                    rec.requester_department_id = rec.master_requisition.requester_department_id.id
                else:
                    rec.manpower_requisition_id = [(6, 0, [])]
                    rec.master_requisition = False
                    rec.requisition_type = req_type

            elif rec.requisition_type == "money" and rec.item_type == "money":
                req_type = rec.requisition_type
                if rec.master_requisition and rec.master_requisition.item_type == 'money':
                    rec.method = rec.master_requisition.method
                    lines = [
                        {
                            "expense_config_id": line.expense_config_id,
                            "product_id": line.product_id.id,
                            "product_qty": line.product_qty,
                            "amount": line.amount,
                            "reason": line.reason,
                            "master_requisition_line_id": line.id
                        }
                        for line in rec.master_requisition.money_requisition_id if line.line_state == 'approved'
                    ]

                    rec.money_requisition_id = [(6, 0, [])]
                    rec.money_requisition_id = [(0, 0, item) for item in lines]
                    #
                    # rec.requester_operating_unit = rec.master_requisition.requester_operating_unit.id

                    rec.requester_department_id = rec.master_requisition.requester_department_id.id
                elif rec.master_requisition and rec.master_requisition.item_type in ('consu', 'service'):
                    rec.method = rec.master_requisition.method
                    expense = self.env.ref('misl_requisition.purchase_expense')
                    lines = [
                        {
                            "expense_config_id": expense.id,
                            "product_id": line.product_id.id,
                            "product_qty": line.product_qty,
                            "product_uom": line.product_uom_id.id,
                            "reason": line.reason,
                            "master_requisition_product_line_id": line.id
                        }
                        for line in rec.master_requisition.product_service_req_id
                    ]
                    rec.money_requisition_id = [(6, 0, [])]
                    rec.money_requisition_id = [(0, 0, item) for item in lines]
                    #
                    # rec.requester_operating_unit = rec.master_requisition.requester_operating_unit.id

                    rec.requester_department_id = rec.master_requisition.requester_department_id.id
                else:
                    rec.money_requisition_id = [(6, 0, [])]
                    rec.master_requisition = False
                    rec.requisition_type = req_type

    # onchange Store Requisitions lined ids for many selection
    def _prepare_linked_requisition_line_vals(self, rec):
        line_dict_list = []
        for requisition in rec.master_requisition_linked_ids:
            for line in requisition.product_service_req_id:
                actual_remaining = line.product_qty - sum(
                    line.requisition_line_ids.filtered(
                        lambda l: l.requisition_id.state != 'cancel' and l.requisition_type in ('purchase', 'inventory')
                    ).mapped('product_qty')
                )

                if actual_remaining > 0:
                    line_dict_list.append({
                        "product_id": line.product_id.id,
                        "product_uom_id": line.product_uom_id.id,
                        "product_qty": actual_remaining,
                        "requisition_id": rec.id,
                        "budget_qty": line.budget_qty,
                        "received_qty": 0,
                        "reason": line.reason,
                        "purpose": line.purpose,
                        "master_requisition_line_id": line.id,
                        "periodic_budget_qty": line.periodic_budget_qty,
                    })

        return line_dict_list

    @api.onchange("master_requisition_linked_ids")
    def onchange_master_requisition_linked_ids(self):
        for rec in self:
            if rec.master_requisition_linked_ids:
                if len(rec.master_requisition_linked_ids) == 1:
                    rec.requesting_warehouse = rec.master_requisition_linked_ids.requesting_warehouse.id
                    rec.location_id = rec.master_requisition_linked_ids.location_id.id
                    rec.description = rec.master_requisition_linked_ids.description
                else:
                    rec.requesting_warehouse = False
                    rec.location_id = False
                    rec.description = False

                line_dict_list = self._prepare_linked_requisition_line_vals(rec)
                rec.product_service_req_id = [(5, 0, [])]
                rec.product_service_req_id = [(0, 0, item) for item in line_dict_list]
            else:
                rec.product_service_req_id = [(5, 0, 0)]
                rec.requesting_warehouse = False
                rec.location_id = False
                rec.description = False

    # onchange Store Requisitions lined ids for many selection(ends)

    @api.onchange('budget_requisition_id')
    def onchange_budget_requisition_id(self):
        for rec in self:
            if rec.requisition_type == 'use' and rec.item_type in (
                    "consu",
                    "service",
            ):
                if rec.budget_requisition_id:
                    line_dict_list = self._prepare_master_requisition_line_vals(rec)
                    rec.product_service_req_id = [(6, 0, [])]
                    rec.product_service_req_id = [
                        (0, 0, dict_item) for dict_item in line_dict_list
                    ]
                    #
                    # rec.requester_operating_unit = rec.budget_requisition_id.requester_operating_unit.id

                    rec.requester_department_id = rec.budget_requisition_id.requester_department_id.id
                else:
                    rec.product_service_req_id = [(6, 0, [])]
                    rec.budget_requisition_id = False

    def _prepare_master_requisition_line_vals(self, rec):
        line_dict_list = []
        for line in rec.budget_requisition_id.product_service_req_id:
            line_dict_list.append(
                {
                    "product_id": line.product_id,
                    "product_uom_id": line.product_uom_id,
                    "product_qty": line.rem_budget_qty,
                    "requisition_id": rec.id,
                    "budget_qty": line.budget_qty,
                    "received_qty": 0,
                    "reason": line.reason,
                    "budget_requisition_line_id": line.id,
                    'periodic_budget_qty': line.periodic_budget_qty
                }
            )
        return line_dict_list

    @api.onchange("employee_id")
    def onchange_employee_id(self):
        if not self.employee_id:
            #
            # self.requester_operating_unit = False

            self.requester_department_id = False
        #
        # self.requester_operating_unit = self.employee_id.operating_unit_id.id
        self.requester_department_id = self.employee_id.department_id

    def _prepare_requisition_line_vals(self, rec):
        line_dict_list = []
        for line in rec.master_requisition.product_service_req_id:
            actual_remaining = line.product_qty - sum(line.requisition_line_ids.filtered(
                lambda l: l.requisition_id.state != 'cancel' and l.requisition_type in (
                    'purchase', 'inventory')).mapped('product_qty'))
            if actual_remaining == 0:
                pass
            else:
                line_dict_list.append(
                    {
                        "product_id": line.product_id.id,
                        "product_uom_id": line.product_uom_id.id,
                        "product_qty": actual_remaining,
                        "requisition_id": rec.id,
                        "budget_qty": line.budget_qty,
                        "received_qty": 0,
                        "reason": line.reason,
                        "purpose": line.purpose,
                        "master_requisition_line_id": line.id,
                        'periodic_budget_qty': line.periodic_budget_qty
                    }
                )
        return line_dict_list

    @api.constrains("product_service_req_id")
    def check_quantity(self):
        for rec in self:
            if rec.requisition_type != 'budget':
                for line in rec.product_service_req_id:
                    if line.product_qty <= 0:
                        raise ValidationError("Requesting Quantity can not be Zero or negative")

    def confirm(self):
        for records in self:
            records.sudo().write({"state": "confirmed"})
            # if records.stage_id.self_approval:
            #     records.approve()

    def _create_history_data(self, action_type, from_stage, to_stage, notes='', is_send_back=False):
        self.env['approval.history'].create({
            'action_type': action_type,
            'from_stage': from_stage.id if from_stage else False,
            'to_stage': to_stage.id if to_stage else False,
            'requisition_id': self.id,
            'user_id': self.env.user.id,
            'date': fields.Datetime.now(),
            'send_back_note': notes,
            'is_send_back': is_send_back
        })

    def approve(self):
        for rec in self:
            # if records.item_type == 'money':
            #     if any(state not in ('approved', 'refused') for state in
            #            records.money_requisition_id.mapped('line_state')) and records.approve_money:
            #         raise ValidationError(_('Before Approving the Requisition, You must approve/refuse every'
            #                                 ' expense line'))

            rec.ensure_one()
            current_stage = rec.approval_stage_id
            next_stage = rec.env['approval.line'].search([
                ('config_id.approval_type', '=', rec.requisition_type), ('company_id', '=', rec.env.company.id),
                # ('config_id.approval_subtype', '=', self.purchase_requisition_type),
                ('sequence', '>', current_stage.sequence)
            ], order='sequence', limit=1)
            if next_stage and rec.env.user in current_stage.user_ids:
                rec._create_history_data('approval', current_stage, next_stage)
                rec.approval_stage_id = next_stage.id
                rec.state = 'confirmed'
            elif next_stage and not rec.env.user in current_stage.user_ids:
                raise UserError("You are not allowed to approve this stage.")
            elif not next_stage and not rec.env.user in current_stage.user_ids:
                raise UserError("You are not allowed to approve this stage.")
            else:
                rec._create_history_data('approval', current_stage, next_stage)
                rec.write({
                    'is_approved': True,
                    'state': 'approved'
                })

    def action_close(self):
        self.ensure_one()
        if self.state == 'approved':
            self.state = 'closed'

    def action_cancel(self):
        for record in self:
            if not record.state == "cancel":
                record.state = "cancel"
                record.is_approved = False
                history_data = {
                    'action_type': 'cancel',
                    'from_stage': record.approval_stage_id.id,
                    'to_stage': False,
                    'requisition_id': record.id,
                    'user_id': record.env.user.id,
                    'date': fields.Datetime.now()
                }
                record.env['approval.history'].create(history_data)
            else:
                raise ValidationError(_("This Requisition is already in Cancel Stage"))

    def action_draft(self):
        for record in self:
            if record.state == "cancel":
                record.state = "draft"
                history_data = {
                    'action_type': 'reset',
                    'from_stage': record.approval_stage_id.id,
                    'to_stage': False,
                    'requisition_id': record.id,
                    'user_id': self.env.user.id,
                    'date': fields.Datetime.now()
                }
                # new_stage_id = self.env["approval.config"].search(
                new_stage_id = self.env["approval.line"].search(
                    [("approval_type", "=", self.requisition_type)],
                    order="sequence asc",
                    limit=1,
                )
                # record.stage_id = new_stage_id.id
                record.approval_stage_id = new_stage_id.id
                history_data['to_stage'] = new_stage_id.id
                self.env['approval.history'].create(history_data)

            else:
                raise ValidationError(
                    _("Requisition can only be set to draft from cancel stage")
                )

    def set_recruit(self):
        for job_line in self.manpower_requisition_id:
            job_line.job_id.write({"no_of_recruitment": job_line.no_of_employees})
            job_line.job_id.set_recruit()
            job_line.job_id.write({"website_published": True})
        self.recruitment_status = True

    def stop_recruit(self):
        for job_line in self.manpower_requisition_id:
            job_line.job_id.set_open()
        self.recruitment_status = False

    ###################### APPROVAL PROCESS CODE END ##################### noqa

    @api.model_create_multi
    def create(self, vals_list):
        # We generate a standard reference
        for record in vals_list:
            sequence = '/'
            if record.get('requisition_type') == 'use':
                sequence = self.env["ir.sequence"].next_by_code("requisition.master") or "/"
            elif record.get('requisition_type') == 'purchase':
                sequence = self.env["ir.sequence"].next_by_code("requisition.master.purchase") or "/"
            elif record.get('requisition_type') == 'inventory':
                sequence = self.env["ir.sequence"].next_by_code("requisition.master.inventory") or "/"

            # if vals_list.get("employee_id"):
            #     if vals.get('requester_department_id'):
            #         dept_name = self.env["hr.department"].browse(vals.get('requester_department_id')).name[:3].upper()
            #         code += dept_name + "-"
            #
            # code += sequence
            record["name"] = sequence

            if record.get('requisition_type'):
                approval = self.env['approval.line'].search(
                    [('config_id.approval_type', '=', record.get('requisition_type')),
                     ('company_id', '=', self.env.company.id)],
                    order="sequence asc", limit=1,
                )
                if not approval:
                    raise UserError(
                        _("You cannot create This Requisition without Approval Stages of the Active company!"))
                # record['approval_stage_id'] = approval.id  # Set manually since compute hasn't run yet

            if not record.get("product_service_req_id"):
                raise UserError(_("You cannot create an empty requisition!"))
            if record.get("requisition_type") == "purchase" and not self.env.user.has_group(
                    "misl_requisition.misl_requisition_purchase"
            ):
                raise UserError(_("You dont have access to create Purchase Requisition"))
            if record.get("requisition_type") == "use" and not self.env.user.has_group(
                    "misl_requisition.misl_requisition_master"
            ):
                raise UserError(_("You dont have access to create Store Requisition"))
            if record.get("requisition_type") == "inventory" and not self.env.user.has_group(
                    "misl_requisition.misl_requisition_inventory"
            ):
                raise UserError(_("You dont have access to create Inventory Requisition"))
            if record.get("item_type") == "money" and not self.env.user.has_group(
                    "misl_requisition.misl_requisition_money"
            ):
                raise UserError(_("You dont have access to create Money Requisition"))
            if record.get("requisition_type") == "manpower" and not self.env.user.has_group(
                    "misl_requisition.misl_requisition_manpower"
            ):
                raise UserError(_("You dont have access to create Manpower Requisition"))

            # restrict aad a line feature when already sr tagged to create Pr (during - create):
            linked_ids = record.get('master_requisition_linked_ids', [(6, 0, [])])
            product_lines = record.get('product_service_req_id', [])
            linked_ids = linked_ids[0][2] if linked_ids and linked_ids[0][0] == 6 else []

            if linked_ids and product_lines:
                # Get valid product_ids from linked master requisitions
                linked_requisitions = self.env['requisition.master'].browse(linked_ids)
                allowed_product_ids = linked_requisitions.mapped('product_service_req_id.master_requisition_id.id')

                for cmd in product_lines:
                    if cmd[0] == 0:  # Manual new line
                        line_vals = cmd[2]
                        master_requisition_id = line_vals.get('master_requisition_id')
                        if master_requisition_id not in allowed_product_ids and self.requisition_type == 'purchase':
                            raise UserError(
                                _("You cannot add new lines manually when Store Requisition(s) are linked."))

        # restrict aad a line feature when already sr tagged to create Pr(during - create) ends:

        requisition = super(RequisitionMain, self).create(vals_list)

        self._create_history_data('create', False, requisition.approval_stage_id)

        return requisition

    ##################################### Requisition Report #########################################

    @api.model
    def fields_view_get(self, view_id=None, view_type='form', toolbar=False, submenu=False):
        res = super(RequisitionMain, self).fields_view_get(
            view_id=view_id,
            view_type=view_type,
            toolbar=toolbar,
            submenu=submenu)

        if view_type == 'form' and self.env.context.get('params'):
            req = self.env['requisition.master'].search([('id', '=', self.env.context.get('params').get('id'))])
            if req:
                state = req.state
                if state != 'approved' and res.get('toolbar', False) and res.get('toolbar').get('print', False):
                    reports = res.get('toolbar').get('print')
                    for report in reports:
                        if report.get('name') == 'Requisition':
                            res['toolbar']['print'].remove(report)

        return res

    def get_approval_history(self):
        for rec in self:
            approval_history_dict_list = []
            if rec.approval_history_ids:
                for approval in reversed(rec.approval_history_ids):
                    if approval.action_type == 'approval' and approval.to_stage:
                        action = 'final_approval'
                    elif approval.action_type == 'approval' and not approval.to_stage:
                        action = 'approval'
                    elif approval.action_type == 'sent_back' and not approval.to_stage:
                        action = 'sent_back'
                    elif approval.action_type == 'reset':
                        action = 'reset'
                    elif approval.action_type == 'cancel' or approval.action_type == 'create':
                        break

                    approver_employee_id = self.env['hr.employee'].sudo().search(
                        [('user_id', '=', approval.user_id.id)],  limit=1)
                    approval_history_dict = {
                        'employee': approver_employee_id,
                        'user': approval.user_id,
                        'action': action,
                        # 'signature': approver_employee_id.sudo().signature if approver_employee_id else False,
                        'job': approver_employee_id.sudo().job_title if approver_employee_id else False,
                        'department': approver_employee_id.sudo().department_id.name if approver_employee_id else False,
                    }
                    approval_history_dict_list.append(approval_history_dict)
            return approval_history_dict_list

    def download_requisition(self):
        return self.env.ref('misl_requisition.report_requisition').report_action(self)

    def action_send_back(self):
        return {
            'name': "Approval Send Back",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'approval.sent.back.wizard',
            'view_id': self.env.ref('misl_requisition.sent_back_wizard_form').id,
            'target': 'new',
        }

    def sent_back(self, notes='', is_send_back=False):
        self.ensure_one()
        current_stage = self.approval_stage_id
        previous_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', self.requisition_type),
            ('sequence', '<', current_stage.sequence)
        ], order='sequence DESC', limit=1)
        if not previous_stage:
            raise UserError(_("This is the first stage, you cannot send it back further."))
        if previous_stage and self.env.user in current_stage.user_ids:
            self._create_history_data('sent_back', current_stage, previous_stage, notes=notes,
                                      is_send_back=is_send_back)
            self.approval_stage_id = previous_stage.id
            self.is_approved = False
            self.state = 'confirmed'
        else:
            raise UserError(_("You are not allowed to send this record back to the previous stage."))

    # restrict aad a line feature when already sr tagged to create Pr(during edit):
    def write(self, vals):
        for rec in self:
            if rec.master_requisition_linked_ids and 'product_service_req_id' in vals:
                for command in vals['product_service_req_id']:
                    if isinstance(command, (list, tuple)) and command[0] == 0:
                        raise UserError(
                            _("You cannot add new requisition lines when Store Requisition(s) are already linked."))
        return super(RequisitionMain, self).write(vals)

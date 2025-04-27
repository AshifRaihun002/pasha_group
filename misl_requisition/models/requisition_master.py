from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.exceptions import UserError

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

    # warehouse_id = fields.Many2one('stock.warehouse', string="Warehouse")
    warehouse_id = fields.Many2one('stock.warehouse', 'Source-Location', store=True, ondelete='cascade',
                                   help='Default Warehouse ID', readonly=True)

    # can_create_purchase_requisition = fields.Boolean(
    #     compute="_compute_can_create_purchase_requisition",
    #     store=False
    # )
    #
    # @api.depends("state")
    # def _compute_can_create_purchase_requisition(self):
    #     for rec in self:
    #         rec.can_create_purchase_requisition = rec.state == "approved"

    # def action_create_purchase_requisition(self):
    #     """Create Purchase Requisition from selected Requisitions"""
    #     if all(state == 'approved' for state in self.mapped('state')):
    #         purchase_requisition_model = self.env['requisition.master']
    #         created_requisitions = []
    #
    #         for requisition in self:
    #             if requisition.state == 'draft':
    #                 continue  # Skip if not in draft state
    #
    #             purchase_requisition = purchase_requisition_model.create({
    #                 'name': requisition.name,
    #                 'state': 'draft',
    #                 'employee_id': self.env.user.id,
    #                 'company_id': requisition.company_id.id,
    #                 'product_service_req_id': [(0, 0, {
    #                     'product_id': line.product_id.id,
    #                     'product_qty': line.product_qty,
    #                     'product_uom_id': line.product_uom_id.id
    #                 }) for line in requisition.product_service_req_id],
    #             })
    #             created_requisitions.append(purchase_requisition.id)
    #
    #         if created_requisitions:
    #             return {
    #                 'type': 'ir.actions.act_window',
    #                 'name': 'Purchase Requisition',
    #                 'res_model': 'requisition.master',
    #                 'view_mode': 'form',
    #                 'view_id': self.env.ref('misl_requisition.requisition_master_form').id,
    #                 # 'res_id': created_requisitions[0] if len(created_requisitions) == 1 else False,
    #                 'res_id': created_requisitions[0] if len(created_requisitions) >= 1 else False,
    #                 'domain': [('id', 'in', created_requisitions)],
    #                 'target': 'new',
    #             }
    #         else:
    #             return {'type': 'ir.actions.client', 'tag': 'reload'}
    #     else:
    #         raise UserError(_("You can create purchase requisition only for Approved Requisitions only!"))

    def _default_employee(self):
        return self.env["hr.employee"].search(
            [("user_id", "=", self.env.user.id)], limit=1
        )

    #
    # def _get_default_operating_unit(self):
    # user = self.env["res.users"].search([('user_id', '=', self.env.user.id)])

    #     emp = self.env["hr.employee"].search(
    #         [("user_id", "=", self.env.user.id)], limit=1
    #     )
    #     return emp.operating_unit_id if emp.operating_unit_id else False

    def _get_default_warehouse(self):
        for record in self:
            employee = self.env["hr.employee"].search([("user_id", "=", record.create_uid.id)], limit=1)
            # if employee and employee.operating_unit_id:
            #     # Find the warehouse linked to the employee's operating unit
            #     warehouse = self.env["stock.warehouse"].search(
            #         [("operating_unit_id", "=", employee.operating_unit_id.id)], limit=1
            #     )
            #     record.requesting_warehouse = warehouse.id if warehouse else False
            #

            if employee:
                warehouse = self.env["stock.warehouse"].search(
                    [], limit=1
                )
                record.requesting_warehouse = warehouse.id if warehouse else False

            else:
                record.requesting_warehouse = False

    def _get_default_department(self):
        emp = self.env["hr.employee"].search(
            [("user_id", "=", self.env.user.id)], limit=1
        )
        return emp.department_id if emp.department_id else False

    name = fields.Char(string="Requisition ID", copy=False, default=False)
    master_requisition = fields.Many2one(
        "requisition.master",
        string="Master Requisition",
        tracking=True, index=True, ondelete='restrict'
    )

    master_requisition_linked_ids = fields.Many2many(
        'requisition.master',
        'requisition_master_rel',
        'source_id',
        'dest_id',
        string='Master Requisitions'
    )
    master_requisition_linked_domain_ids = fields.Binary(compute='_compute_master_requisition_domain_linked_ids')

    @api.depends('requisition_type')
    def _compute_master_requisition_domain_linked_ids(self):
        for rec in self:
            if rec.requisition_type == 'purchase':
                domain = [("requisition_type", "=", "use"),
                          ("state", "=", "approved"),
                          ("item_type", "in", ("consu", "service"))]

            elif rec.requisition_type == 'inventory':
                domain = [("requisition_type", "=", "use"),
                          ("state", "=", "approved"),
                          ("item_type", "in", ("consu", "service"))]

            else:
                domain = [("requisition_type", "=", "use"),
                          ("state", "=", "approved"),
                          ("item_type", "=", "consu")]

            master_req_linked_ids = self.env['requisition.master'].search(domain).ids
            rec.master_requisition_linked_domain_ids = master_req_linked_ids

    requisition_master_rel = fields.Many2one('requisition.master', string='Money Requisition',
                                             domain=[('requisition_type', 'in', ('purchase', 'inventory', 'money'))],
                                             ondelete='restrict')

    requisition_line_ids = fields.One2many(
        "requisition.line", "requisition_id", string="Requisition Line"
    )
    manpower_requisition_id = fields.One2many("requisition.manpower", "requisition_id")
    money_requisition_id = fields.One2many("requisition.money", "requisition_id")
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
    # emp_id = fields.Char(string='Employee ID', related='employee_id.emp_id', store=True)
    # company_id = fields.Many2one(
    #     "res.company",
    #     "Company",
    #     default=lambda self: self.env.company,
    #     index=True,
    #     readonly=True,
    #     states={"draft": [("readonly", False)]},
    #     required=True, tracking=True
    # )
    company_id = fields.Many2one(
        "res.company",
        "Company",
        default=lambda self: self.env.company,
        index=True,
        readonly=True,
        required=True, tracking=True
    )
    # operating_unit_id = fields.Many2one(
    #     related="employee_id.operating_unit_id", string="Employee Operating Unit"
    # )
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

    # requester_operating_unit = fields.Many2one(
    #     "operating.unit",
    #     string="Requesting Operating Unit",
    #     required=True,
    #     default=_get_default_operating_unit, tracking=True
    # )
    requesting_warehouse = fields.Many2one(
        "stock.warehouse",
        string="Destination Warehouse",
        required=True,
        compute=lambda self: self._get_default_warehouse(), tracking=True
    )
    requester_department_id = fields.Many2one('hr.department', string='Requesting Department',
                                              default=_get_default_department, tracking=True)
    requested_amount = fields.Float(
        "Requested Amount", compute="_compute_total_amount", store=True
    )
    total_amount = fields.Float(
        "Approved Amount", compute="_compute_total_amount", store=True
    )

    # requisition_type = fields.Selection(
    #     [
    #         ('budget', "Budget"),
    #         ("use", "Master"),
    #         ("inventory", "Inventory"),
    #         ("purchase", "Purchase"),
    #         ("recruit", "Manpower"),
    #         ("money", "Money"),
    #     ],
    #     default="use",
    #     string="Requisition Type",
    #     required=True, tracking=True
    # )

    # comment-for-upgrade
    requisition_type = fields.Selection(
        [
            ("use", "Master"),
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

    def action_open_requisition_wizard(self):
        if not all(state == 'approved' for state in self.mapped('state')):
            raise UserError(_("You can create purchase requisitions only for Approved Requisitions!"))
        else:
            """Opens the wizard to select approved requisitions"""
            return {
                'type': 'ir.actions.act_window',
                'name': 'Create Purchase Requisition',
                'res_model': 'multi.purchase.requisition.wizard',
                'view_mode': 'form',
                'target': 'new',
                'context': {
                    'default_initiator_id': self.initiator_id,
                    'default_requisition_ids': self.ids,
                    'default_warehouse_id': self.warehouse_id,
                    'default_requesting_warehouse': self.requesting_warehouse,
                }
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

    @api.model
    def _get_view(self, view_id=None, view_type='list', **options):
        arch, view = super()._get_view(view_id, view_type, **options)
        if view_type == 'list':
            # Locate the server action using XPath
            if action_node := arch.xpath("""//action[@id="action_generate_purchase_order"]"""):
                # Dynamically set the 'invisible' attribute based on your condition
                action_node[0].set('invisible', '1')
        return arch, view

    is_approved = fields.Boolean(
        string="Is Approved",
        default=False
    )

    # stage_id = fields.Many2one(
    #     "approval.line",
    #     "Approval Stage",
    #     copy=False,
    #     tracking=True,
    #     default=lambda self: self.env["approval.line"].search(
    #         [("config_id.approval_type", "=", 'master_requisition'),
    #          ],
    #         order="sequence asc",
    #         limit=1,
    #     ),
    # )
    # ("approval_module", "=", 'misl_requisition')
    # is_final = fields.Boolean(related="stage_id.final_stage")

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
    # create_po = fields.Boolean(related="stage_id.create_po")
    # create_agreement = fields.Boolean(related="stage_id.create_agreement")
    # create_internal_transfer = fields.Boolean(
    #     related="stage_id.create_internal_transfer"
    # )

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

    # domain = lambda self: [('config_id.approval_type', '=', self.requisition_type)],
    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage", compute="trigger_requisition_type",
                                        store=True,
                                        readonly=True, help="Current approval stage.")

    @api.depends('requisition_type')
    def trigger_requisition_type(self):
        if self.requisition_type:
            approval = self.env['approval.line'].search(
                [('config_id.approval_type', '=', self.requisition_type)],
                order="sequence asc", limit=1
            )
            self.approval_stage_id = approval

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
        domain=[("requisition_type", "=", "money")],
    )
    money_requisition_count = fields.Integer(
        compute="_compute_money_requisition", string="No of Money Requisition"
    )
    # user_can_approve = fields.Boolean(
    #     "Can Approve",
    #     default="False",
    #     compute="_compute_user_can_approve",
    # )

    agreement_count = fields.Integer(
        compute="_compute_agreement_number", string="Number of orders"
    )
    # create_employee_transfer = fields.Boolean(
    #     related="stage_id.create_employee_transfer"
    # )
    # approve_money = fields.Boolean(
    #     related="next_stage_id.approve_money"
    # )
    # process_recruitment = fields.Boolean(related="stage_id.process_recruitment")
    recruitment_status = fields.Boolean(default=False)

    # employee_transfer_ids = fields.One2many('misl.hr.transfer', 'requisition_id', string='Employee Transfers')
    # employee_transfer_count = fields.Integer(
    #     compute="_compute_employee_transfer", string="No. of Employee Transfers"
    # )

    manpower_requisition_ids = fields.One2many(
        "requisition.master",
        "master_requisition",
        string="Manpower Requisitions",
        domain=[("requisition_type", "=", "recruit")],
    )
    manpower_requisition_count = fields.Integer(
        compute="_compute_manpower_requisition", string="No of Purchase Requisitions"
    )
    budget_requisition_id = fields.Many2one('requisition.master', string='Budget', ondelete='restrict',
                                            domain=[('requisition_type', '=', 'budget')])
    master_requisition_ids = fields.One2many('requisition.master', 'budget_requisition_id',
                                             string='Master Requisitions List',
                                             domain=[('requisition_type', '=', 'use')])

    master_requisition_count = fields.Integer(compute='compute_master_requisition_count',
                                              string='No. of Master Requisitions')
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
            if rec.requisition_type == 'recruit':
                domain = [("requisition_type", "=", "use"),
                          ("state", "=", "approved"),
                          ("item_type", "=", "manpower")]
            elif rec.requisition_type == 'purchase':
                domain = [("requisition_type", "=", "use"),
                          ("state", "=", "approved"),
                          ("item_type", "in", ("consu", "service"))]

            elif rec.requisition_type == 'money':
                domain = [("requisition_type", "=", "use"),
                          ("state", "=", "approved"),
                          ("item_type", "in", ("money", "consu", "service"))]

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

    # comment-for-upgrade
    # def _compute_employee_transfer(self):
    #     for requisition in self:
    #         requisition.employee_transfer_count = len(requisition.employee_transfer_ids)

    def _compute_purchase_requisition(self):
        for requisition in self:
            # requisition.purchase_requisition_count = len(  requisition.purchase_requisition_ids
            requisition.purchase_requisition_count = len(
                self.env['requisition.master'].sudo().search([('requisition_type', '=', 'purchase'), '|',
                                                              ('master_requisition', '=', requisition.id),
                                                              ('master_requisition_linked_ids', 'in', requisition.id),
                                                              ])
            )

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
            'name': _('Master Requisition'),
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
            if rec.requisition_type == "recruit":
                rec.item_type = "manpower"
            elif rec.requisition_type in ("inventory", "purchase"):
                rec.item_type = "consu"

            elif rec.requisition_type == 'money':
                rec.item_type = 'money'

    # this system of returning domain is depricated in version 16
    # @api.onchange('requisition_type')
    # def onchange_requisition_type(self):
    #     self.ensure_one()
    #     domain = []
    #     if self.requisition_type == 'recruit':
    #         domain = [("requisition_type", "=", "use"),
    #                   ("state", "=", "approved"),
    #                   ("item_type", "=", "manpower")]
    #     elif self.requisition_type == 'purchase':
    #         domain = [("requisition_type", "=", "use"),
    #                   ("state", "=", "approved"),
    #                   ("item_type", "in", ("consu", "service"))]
    #
    #     elif self.requisition_type == 'money':
    #         domain = [("requisition_type", "=", "use"),
    #                   ("state", "=", "approved"),
    #                   ("item_type", "=", "money")]
    #
    #     else:
    #         domain = [("requisition_type", "=", "use"),
    #                   ("state", "=", "approved"),
    #                   ("item_type", "=", "consu")]
    #     return {'domain': {'master_requisition': domain}}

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

    # onchange master requisitions lined ids for many selection
    def _prepare_linked_requisition_line_vals(self, rec):
        line_dict_list = []
        for requisition in rec.master_requisition_linked_ids:
            for line in requisition.product_service_req_id:
                print("...line............", line)
                print("...purchase_line............", line.requisition_line_ids.filtered(
                    lambda l: l.requisition_id.state != 'cancel' and l.requisition_type in ('purchase', 'inventory')))
                print("...mapped_............", line.requisition_line_ids.filtered(
                    lambda l: l.requisition_id.state != 'cancel' and l.requisition_type in ('purchase', 'inventory')
                ).mapped('product_qty'))

                actual_remaining = line.product_qty - sum(
                    line.requisition_line_ids.filtered(
                        lambda l: l.requisition_id.state != 'cancel' and l.requisition_type in ('purchase', 'inventory')
                    ).mapped('product_qty')
                )
                print('mapped_sum', sum(
                    line.requisition_line_ids.filtered(
                        lambda l: l.requisition_id.state != 'cancel' and l.requisition_type in ('purchase', 'inventory')
                    ).mapped('product_qty')
                ))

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
                line_dict_list = self._prepare_linked_requisition_line_vals(rec)
                rec.product_service_req_id = [(6, 0, [])]
                rec.product_service_req_id = [(0, 0, item) for item in line_dict_list]
            else:
                rec.product_service_req_id = [(6, 0, [])]

    # onchange master requisitions lined ids for many selection(ends)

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

    # @api.constrains("requester_operating_unit", "budget_requisition_id", "master_requisition")
    # def check_operating_unit(self):
    #     for rec in self:
    #         if rec.requisition_type == 'use' and rec.budget_requisition_id:
    #             if rec.requester_operating_unit.id != rec.budget_requisition_id.requester_operating_unit.id:
    #                 raise ValidationError(
    #                     _('Budget operating unit and master requisition operating unit must be same.'))
    #         if rec.requisition_type not in ('use', 'budget') and rec.master_requisition:
    #             if rec.requester_operating_unit.id != rec.master_requisition.requester_operating_unit.id:
    #                 raise ValidationError(
    #                     _('Requesting operating unit and master requisition operating unit must be same.'))

    # def _compute_user_can_approve(self):
    #     for records in self:
    #         if records.sudo().stage_id.self_approval:
    #             if self.env.user in records.initiator_id:
    #                 records.sudo().user_can_approve = True
    #                 return
    #         else:
    #             if records.sudo().next_stage_id.restrict_department_employee:
    #                 records.sudo().user_can_approve = records.sudo().stage_id.user_can_approve and self.env.user.employee_id.department_id == records.sudo().requester_department_id
    #             else:
    #                 records.sudo().user_can_approve = records.sudo().stage_id.user_can_approve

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
        for records in self:
            # if records.item_type == 'money':
            #     if any(state not in ('approved', 'refused') for state in
            #            records.money_requisition_id.mapped('line_state')) and records.approve_money:
            #         raise ValidationError(_('Before Approving the Requisition, You must approve/refuse every'
            #                                 ' expense line'))

            self.ensure_one()
            current_stage = self.approval_stage_id
            # print("....................current_stage", current_stage)
            next_stage = self.env['approval.line'].search([
                ('config_id.approval_type', '=', self.requisition_type),
                # ('config_id.approval_subtype', '=', self.purchase_requisition_type),
                ('sequence', '>', current_stage.sequence)
            ], order='sequence', limit=1)
            if next_stage and self.env.user in current_stage.user_ids:
                self._create_history_data('approval', current_stage, next_stage)
                self.approval_stage_id = next_stage.id
                self.state = 'confirmed'
            elif next_stage and not self.env.user in current_stage.user_ids:
                raise UserError("You are not allowed to approve this stage.")
            elif not next_stage and not self.env.user in current_stage.user_ids:
                raise UserError("You are not allowed to approve this stage.")
            else:
                self._create_history_data('approval', current_stage, next_stage)
                self.write({
                    'is_approved': True,
                    'state': 'approved'
                })

            # history_data = {
            #     'action_type': 'approval',
            #     'from_stage': records.stage_id.id,
            #     'to_stage': records.next_stage_id.id,
            #     'requisition_id': records.id,
            #     'user_id': self.env.user.id,
            #     'date': fields.Datetime.now()
            # }
            # if not records.next_stage_id.final_stage:
            #
            #     res = records.write(  # noqa
            #         {
            #             "state": "confirmed",
            #             "stage_id": records.next_stage_id,
            #         }
            #     )
            # elif records.next_stage_id.final_stage:
            #     vals = records.write(  # noqa
            #         {"state": "approved", "stage_id": records.next_stage_id}
            #     )
            #
            # self.env['approval.history'].create(history_data)

    def action_close(self):
        self.ensure_one()
        if self.state == 'approved':
            self.state = 'closed'

    def action_cancel(self):
        for record in self:
            if not record.state == "cancel":
                record.state = "cancel"
                history_data = {
                    'action_type': 'cancel',
                    'from_stage': record.approval_stage_id.id,
                    'to_stage': False,
                    'requisition_id': record.id,
                    'user_id': self.env.user.id,
                    'date': fields.Datetime.now()
                }
                self.env['approval.history'].create(history_data)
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

    # def unlink(self):
    #     for req in self:
    #         if req.state not in ('draft', 'cancel'):
    #             raise ValidationError(
    #                 _("Requisition can be deleted only in draft/cancel mode")
    #             )
    #     return super(RequisitionMain, self).unlink()

    # def create_transfer(self):
    #     pass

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
    def create(self, vals):
        # We generate a standard reference
        for record in vals:
            sequence = '/'
            if record.get('requisition_type') == 'use':
                sequence = self.env["ir.sequence"].next_by_code("requisition.master") or "/"
            elif record.get('requisition_type') == 'purchase':
                sequence = self.env["ir.sequence"].next_by_code("requisition.master.purchase") or "/"
            elif record.get('requisition_type') == 'inventory':
                sequence = self.env["ir.sequence"].next_by_code("requisition.master.inventory") or "/"

            # if vals.get("employee_id"):
            #     if vals.get('requester_department_id'):
            #         dept_name = self.env["hr.department"].browse(vals.get('requester_department_id')).name[:3].upper()
            #         code += dept_name + "-"
            #
            # code += sequence
            record["name"] = sequence

            if not record.get("product_service_req_id"):
                raise UserError(_("You cannot create an empty requisition!"))
            if record.get("requisition_type") == "purchase" and not self.env.user.has_group(
                    "misl_requisition.misl_requisition_purchase"
            ):
                raise UserError(_("You dont have access to create Purchase Requisition"))
            if record.get("requisition_type") == "use" and not self.env.user.has_group(
                    "misl_requisition.misl_requisition_master"
            ):
                raise UserError(_("You dont have access to create Master Requisition"))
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

        requisition = super(RequisitionMain, self).create(vals)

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
                    if approval.action_type == 'approval' and approval.to_stage.final_stage:
                        action = 'final_approval'
                    elif approval.action_type == 'approval' and not approval.to_stage.final_stage:
                        action = 'approval'
                    elif approval.action_type == 'sent_back' and not approval.to_stage.final_stage:
                        action = 'sent_back'
                    elif approval.action_type == 'reset':
                        action = 'reset'
                    elif approval.action_type == 'cancel' or approval.action_type == 'create':
                        break

                    approver_employee_id = self.env['hr.employee'].sudo().search(
                        [('user_id', '=', approval.user_id.id)])
                    approval_history_dict = {
                        'employee': approver_employee_id,
                        'user': approval.user_id,
                        'action': action,
                        'signature': approver_employee_id.sudo().signature if approver_employee_id else False,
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

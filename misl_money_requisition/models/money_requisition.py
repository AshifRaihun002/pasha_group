from datetime import datetime
from email.policy import default

from odoo import models, fields, api, _
from odoo.api import readonly
from odoo.exceptions import UserError, ValidationError


class MislMoneyRequisition(models.Model):
    _name = 'money.requisition'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Money Requisition'
    _order = 'id desc'
    _rec_name = "name"

    name = fields.Char(
        string='Money Requisition Reference', copy=False,
        default=lambda self: self.env['ir.sequence'].next_by_code('money.requisition'),
        readonly=True, store=True
    )
    AVAILABLE_PRIORITIES = [
        ('0', 'Low'),
        ('1', 'Normal'),
        ('2', 'Urgent'),
        ('3', 'Most Urgent'),
    ]
    priority = fields.Selection(
        AVAILABLE_PRIORITIES, string='Priority', index=True,
        default=AVAILABLE_PRIORITIES[0][0])

    indentor_name = fields.Many2one(
        "res.users", string="Name of Indentor", default=lambda self: self.env.user)
    employee_id = fields.Many2one(
        'hr.employee',
        "Employee",
        default=lambda self: self._default_employee(),
        required=True,
    )
    company_id = fields.Many2one(
        "res.company",
        "Company",
        default=lambda self: self.env.company,
        index=True,
        readonly=True,
        required=True,
    )


    iou_journal_id = fields.Many2one(related="employee_id.employee_iou_journal_id", string='IOU Journal',
                                     domain="[('type', 'in', ('general', 'purchase'))]", tracking=True, required=True)
    iou_account_id = fields.Many2one(related="employee_id.employee_iou_account_id",
                                     string="Iou Account", tracking=True, store=True)
    account_move_id = fields.Many2one('account.move', string='IOU Journal Entry', readonly=True)
    iou_total_money_amount = fields.Float(string='IOU Money Amount',
                                          compute="_compute_iou_total_amount", store=True, tracking=True)
    remaining_amount = fields.Float(compute='_compute_remaining_amount', store=True)
    total_expense = fields.Float(string='Total Expense', compute='_compute_total_expense', tracking=True)


    disbursed_date = fields.Date(string='Disbursed Date', readonly=False, tracking=True, default=fields.Date.today)

    adjustment_date = fields.Date(string='Adjustment Date', tracking=True)
    adjustment_move_id = fields.Many2one('account.move', string='Adjustment Journal Entry')
    reason_of_iou = fields.Text(string='Iou Reason',  tracking=True)

    #
    payment_journal_id = fields.Many2one('account.journal', string='Payment Journal',
                                         domain="[('type', 'in', ('bank', 'cash'))]")
    line_ids = fields.One2many(
        comodel_name='employee.iou.account.line', inverse_name='iou_id',
        string="IOU Line", copy=True, auto_join=True, tracking=True
    )

    approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
                                        domain="[('config_id.approval_type', '=', 'money'), ('company_id', '=', company_id)]",
                                        readonly=True, help="Current approval stage.",
                                        default=lambda self: self.env["approval.line"].search(
                                            [('config_id.approval_type', '=', 'money'),
                                             ('company_id', '=', self.env.company.id)],
                                            order="sequence asc", limit=1)
                                        )

    # approval_stage_id = fields.Many2one('approval.line', string="Approval Stage",
    #                                     compute="trigger_money_requisition_type", store=True, readonly=True,
    #                                     help="Current approval stage.")

    iou_requisition_type = fields.Selection(
        [
            ("money", "Money"),
        ],
        default="money",
        string="Requisition Type",
        required=True, readonly=True,
    )

    # total iou line money amount:
    @api.depends('product_service_money_req_ids.money_amount')
    def _compute_iou_total_amount(self):
        for rec in self:
            if rec.product_service_money_req_ids:
                rec.iou_total_money_amount = sum(rec.product_service_money_req_ids.mapped('money_amount'))
            else:
                rec.iou_total_money_amount = 0

    # expense calculation:
    @api.depends('line_ids', 'line_ids.account_id', 'line_ids.expense_amount')
    def _compute_total_expense(self):
        for record in self:
            record.total_expense = sum(record.line_ids.mapped('expense_amount'))

    # remaining money amount calculation for Pasha from expense
    @api.depends('iou_total_money_amount', 'total_expense', 'state')
    def _compute_remaining_amount(self):
        for record in self:
            if record.state == 'adjusted':
                record.remaining_amount = 0
            else:
                record.remaining_amount = record.iou_total_money_amount - record.total_expense

    # iou disburse functionality button for money requisition
    def action_create_journal_entry(self):
        for iou in self:
            # if not iou.iou_account_id or not iou.payment_journal_id or not iou.iou_journal_id:
            if not iou.payment_journal_id or not iou.iou_journal_id:
                # raise UserError(_('Please select both IOU Account and Payment Journal to create journal entries.'))
                raise UserError(_('Please select both IOU Journal and Payment Journal to create journal entries.'))

            # Prepare the journal entry values
            move_vals = {
                'ref': iou.name,
                'date': iou.disbursed_date,
                'journal_id': iou.iou_journal_id.id,

                'line_ids': [
                    # Debit entry for the Loan Account
                    (0, 0, {
                        # 'account_id': iou.iou_account_id.id,
                        'account_id': iou.iou_journal_id.id,
                        'name': "{}-{}-{}".format(iou.name, iou.employee_id.name, iou.reason_of_iou),
                        'debit': iou.iou_total_money_amount,
                        'credit': 0.0,
                    }),

                    # Credit entry for the Payment Journal
                    (0, 0, {
                        'account_id': iou.payment_journal_id.default_account_id.id,
                        'name': "{}-{}-{}".format(iou.name, iou.employee_id.name, iou.reason_of_iou, ''),
                        'credit': iou.iou_total_money_amount,  # Credit pay(bank/cash)
                        'debit': 0.0,
                    }
                     )
                ]

            }

            # # Create the account move (journal entry)
            move = self.env['account.move'].create(move_vals)
            move.action_post()

            # # Store the created journal entry in the loan record
            iou.account_move_id = move.id

            # # Optionally, update the loan state to reflect the creation of the journal entry
            iou.state = 'disbursed'
            iou.disbursed_date = datetime.today()

    # adjustment of money_amount from employee-linked account
    def action_adjust(self):
        if not self.adjustment_date:
            raise ValidationError(_("Please Input the Adjustment Date First"))



    def _default_employee(self):
        return self.env["hr.employee"].search(
            [("user_id", "=", self.env.user.id)], limit=1
        )

    department_id = fields.Many2one(
        "hr.department", string="Department", related="employee_id.department_id", tracking=True,
    )
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("confirmed", "Approval Pending"),
            ("approved", "Approved"),
            ('closed', "Closed"),
            ('disbursed', "Disbursed"),
            ('adjusted', 'Adjusted'),
            ("cancel", "Cancelled"),
        ],
        string="Status",
        copy=False,
        default="draft",
        readonly=True,
        required=True,

    )
    is_approved = fields.Boolean(
        string="Is Approved",
        default=False
    )
    money_requisition_approval_history_ids = fields.One2many('money.requisition.approval.history',
                                                             'money_requisition_id', string='Approval History',
                                                             readonly=True)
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

    purchase_requisition_reference_ids = fields.Many2many(
        'requisition.master',
        'money_requisition_id',
        'money_tab_id',
        'money_req_line_id',
        string='Purchase Requisitions'
    )
    money_requisition_domain_ids = fields.Binary(compute='_compute_money_requisition_domain_ids')

    designation = fields.Char(string='Designation', related="employee_id.job_title")
    submitted_user = fields.Many2one('res.users', default=lambda self: self.env.user)
    date = fields.Datetime(string='Date')
    product_service_money_req_ids = fields.One2many(
        "money.requisition.product.line", "money_requisition_id", copy=True
    )


    @api.depends('iou_requisition_type')
    def _compute_money_requisition_domain_ids(self):
        for rec in self:
            if rec.iou_requisition_type == 'money':
                domain = [("requisition_type", "=", "purchase"),
                          ("state", "=", "approved"),
                          ("item_type", "in", ("consu", "service"))]
            else:
                domain = [("requisition_type", "=", "purchase"),
                          ("state", "=", "approved"),
                          ("item_type", "=", "consu")]

            money_req_linked_ids = self.env['requisition.master'].search(domain).ids
            rec.money_requisition_domain_ids = money_req_linked_ids

    def confirm(self):
        for rec in self:
            rec.sudo().write({"state": "confirmed"})

    def approve(self):
        for rec in self:
            rec.ensure_one()
            current_stage = rec.approval_stage_id
            next_stage = rec.env['approval.line'].search([
                ('config_id.approval_type', '=', rec.iou_requisition_type),('company_id', '=', rec.company_id.id),
                ('sequence', '>', current_stage.sequence)
            ], order='sequence', limit=1)

            if next_stage and rec.env.user in current_stage.user_ids:
                rec._create_history_data('approval', current_stage, next_stage)
                rec.approval_stage_id = next_stage.id
                rec.state = 'confirmed'
            elif next_stage and not rec.env.user in current_stage.user_ids:
                raise UserError("You are not allowed to approve this stage!")
            elif not next_stage and not rec.env.user in current_stage.user_ids:
                raise UserError("You are not allowed to approve this stage.")
            else:
                rec._create_history_data('approval', current_stage, next_stage)
                rec.write({
                    'is_approved': True,
                    'state': 'approved'
                })

    # sent back and history data for money requisition:

    def _create_history_data(self, action_type, from_stage, to_stage, notes='', is_send_back=False):
        self.env['money.requisition.approval.history'].create({
            'action_type': action_type,
            'from_stage': from_stage.id if from_stage else False,
            'to_stage': to_stage.id if to_stage else False,
            'money_requisition_id': self.id,
            'user_id': self.env.user.id,
            'date': fields.Datetime.now(),
            'send_back_note': notes,
            'is_send_back': is_send_back
        })

    #
    def action_send_back(self):
        return {
            'name': "Money Approval Send Back",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'approval.money.sent.back.wizard',
            'view_id': self.env.ref('misl_money_requisition.sent_back_money_wizard_form').id,
            'target': 'new',
        }

    def sent_approval_back(self, notes='', is_send_back=False):
        self.ensure_one()
        current_stage = self.approval_stage_id
        previous_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', self.iou_requisition_type),
            ('sequence', '<', current_stage.sequence)
        ], order='sequence DESC', limit=1)
        if not previous_stage:
            raise UserError(_("This is the first stage, you cannot send it back further."))
        if previous_stage and self.env.user in current_stage.user_ids:
            self._create_history_data('sent_approval_back', current_stage, previous_stage, notes=notes,
                                      is_send_back=is_send_back)
            self.approval_stage_id = previous_stage.id
            self.is_approved = False
            self.state = 'confirmed'
        else:
            raise UserError(_("You are not allowed to send this record back to the previous stage."))

    def action_cancel(self):
        for record in self:
            if not record.state == "cancel":
                record.state = "cancel"
                history_data = {
                    'action_type': 'cancel',
                    'from_stage': record.approval_stage_id.id,
                    'to_stage': False,
                    'money_requisition_id': record.id,
                    'user_id': record.env.user.id,
                    'date': fields.Datetime.now()
                }
                record.env['money.requisition.approval.history'].create(history_data)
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
                    'user_id': record.env.user.id,
                    'date': fields.Datetime.now()
                }

                new_stage_id = record.env["approval.line"].search(
                    [("approval_type", "=", self.iou_requisition_type)],
                    order="sequence asc",
                    limit=1,
                )
                # record.stage_id = new_stage_id.id
                record.approval_stage_id = new_stage_id.id
                history_data['to_stage'] = new_stage_id.id
                record.env['money.requisition.approval.history'].create(history_data)

            else:
                raise ValidationError(
                    _("Requisition can only be set to draft from cancel stage")
                )

    @api.model_create_multi
    def create(self, vals_list):
        for rec in vals_list:
            sequence = '/'
            rec['name'] = self.env['ir.sequence'].next_by_code('money.requisition.sequence') or '/'
        return super(MislMoneyRequisition, self).create(vals_list)

    @api.onchange("purchase_requisition_reference_ids")
    def onchange_purchase_requisition_reference_ids(self):
        for rec in self:
            if rec.purchase_requisition_reference_ids:
                purchase_dict_list = self._prepare_purchase_requisition_line_vals(rec)
                rec.product_service_money_req_ids = [(6, 0, [])]
                rec.product_service_money_req_ids = [
                    (0, 0, purchase_dict_item) for purchase_dict_item in purchase_dict_list
                ]
            else:
                rec.product_service_money_req_ids = [(6, 0, [])]
                rec.purchase_requisition_reference_ids = False

    def _prepare_purchase_requisition_line_vals(self, rec):
        purchase_dict_list = []
        for line in rec.purchase_requisition_reference_ids.product_service_req_id:

            actual_remaining = line.product_qty - sum(line.money_money_requisition_line_ids.filtered(
                lambda l: l.requisition_id.state != 'cancel' and l.money_requisition_id.iou_requisition_type in (
                    'money')).mapped('product_qty'))
            if actual_remaining == 0:
                pass
            else:
                purchase_dict_list.append(
                    {
                        "product_id": line.product_id.id,
                        "product_uom_id": line.product_uom_id.id,
                        "product_qty": actual_remaining,
                        "requisition_id": rec.id,

                        "received_qty": 0,
                        # "money_amount": self.product_service_money_req_ids.money_amount,
                        "price_subtotal": line.price_subtotal,
                        "money_amount": line.money_amount,
                        "reason": line.reason,
                        "purpose": line.purpose,
                        "money_requisition_lines_id": line.id,
                        # 'periodic_budget_qty': line.periodic_budget_qty
                    }
                )
        return purchase_dict_list


class InheritedProductServiceLine(models.Model):
    _inherit = 'requisition.product.service'
    _description = 'Product Service Inherited Line'

    money_money_requisition_line_ids = fields.One2many('money.requisition.product.line', 'money_requisition_lines_id',
                                                       string='Requisition Lines',
                                                       help='Requisition Line Ids that belongs to a master requisition line')


class MoneyRequisitionProductLine(models.Model):
    _name = 'money.requisition.product.line'
    _description = 'Money Requisition Wizard Line'

    company_id = fields.Many2one(
        "res.company",
        "Company",
        default=lambda self: self.env.company,
        index=True,
        readonly=True,
        required=True,
    )

    money_requisition_id = fields.Many2one('money.requisition', string='Money Requisition', ondelete='cascade')

    requisition_id = fields.Many2one('requisition.master', ondelete='cascade')
    money_requisition_lines_id = fields.Many2one('requisition.product.service', string='Purchase Requisition Line Id',
                                                 domain="[('product_id', '=', product_id), ('requisition_type', '=', 'money'), ('requisition_id.state', 'in', ('approved', 'closed')), ('qty_in_hand', '>', 0)]")

    expense_configuration_id = fields.Many2one('expenses.config', string='Expense')
    product_id = fields.Many2one('product.product', 'Item',
                                 domain="['|', ('type', '=', 'consu'), ('type', '=', 'service')]", required=True)
    default_code = fields.Char(related='product_id.default_code', string="Internal Reference")
    product_qty = fields.Float('Requesting Quantity', digits='Product Unit of Measure', default=1, required=True)
    product_uom_id = fields.Many2one('uom.uom', string='UoM', required=True)

    received_qty = fields.Float('Receive Qty', digits='Product Unit of Measure', default=0.0)
    remaining_qty = fields.Float('Remaining Quantity', digits='Product Unit of Measure',
                                 compute='_compute_remaining_qty', store=True)

    reason = fields.Char(string="Reason")
    purpose = fields.Char('Purpose')

    master_requisition_line_remaining_qty = fields.Float(string='Available Quantity',
                                                         compute='_compute_master_requisition_remaining_qty')
    company_currency = fields.Many2one("res.currency", string='Currency', compute="_compute_company_currency",
                                       compute_sudo=True)
    money_amount = fields.Monetary('Requested Amount(Taka)', currency_field='company_currency',
                                   default=0.0)
    price_subtotal = fields.Float(string="Subtotal")

    @api.depends('money_requisition_lines_id')
    def _compute_master_requisition_remaining_qty(self):
        for line in self:
            if line.money_requisition_lines_id:
                already_requisitioned_qty = sum(
                    line.money_requisition_lines_id.money_money_requisition_line_ids.filtered(
                        lambda l: l.requisition_id.state not in ['cancel']
                    ).mapped('product_qty'))

                line.master_requisition_line_remaining_qty = line.money_requisition_lines_id.product_qty - already_requisitioned_qty
            else:
                line.master_requisition_line_remaining_qty = 0.0

    @api.onchange('money_requisition_lines_id')
    def _onchange_money_requisition_lines_id(self):
        for line in self:
            if line.money_requisition_lines_id:
                # Auto-fetch the actual remaining qty
                line.product_id = line.money_requisition_lines_id.product_id
                line.product_uom_id = line.money_requisition_lines_id.product_uom_id
                line.money_amount = line.money_requisition_lines_id.money_amount
                line.reason = line.money_requisition_lines_id.reason
                line.purpose = line.money_requisition_lines_id.purpose

                already_requisitioned_qty = sum(
                    line.money_requisition_lines_id.money_money_requisition_line_ids.filtered(
                        lambda l: l.requisition_id.state not in [
                            'cancel'] and l.money_requisition_id.iou_requisition_type == 'money'
                    ).mapped('product_qty'))

                available_qty = line.money_requisition_lines_id.product_qty - already_requisitioned_qty
                if available_qty < 0:
                    available_qty = 0

                line.product_qty = available_qty

    @api.constrains('product_qty')
    def _check_product_qty_not_exceed(self):
        for line in self:
            if line.money_requisition_lines_id:
                already_requisitioned_qty = sum(
                    line.money_requisition_lines_id.money_money_requisition_line_ids.filtered(
                        lambda l: l.requisition_id.state not in [
                            'cancel'] and l.money_requisition_id.iou_requisition_type == 'money'
                                  and l.id != line.id
                    ).mapped('product_qty'))

                available_qty = line.money_requisition_lines_id.product_qty - already_requisitioned_qty

                if line.product_qty > available_qty:
                    raise ValidationError(
                        _("You cannot request more than the available quantity (%.2f) for the selected requisition line!") % available_qty)

    @api.depends('product_qty', 'received_qty')
    def _compute_remaining_qty(self):
        for rec in self:
            rec.remaining_qty = rec.product_qty - rec.received_qty

    @api.depends('company_id')
    def _compute_company_currency(self):
        for lead_money in self:
            if not lead_money.company_id:
                lead_money.company_currency = self.env.company.currency_id
            else:
                lead_money.company_currency = lead_money.company_id.currency_id


class InheritRequisitionProductSrvice(models.Model):
    _inherit = 'requisition.product.service'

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


class InheritMasterRequisition(models.Model):
    _inherit = 'requisition.master'

    requisition_type = fields.Selection(
        selection_add=[('money', 'Money Requisition')],
        ondelete={'money': 'set default'}
    )

    # multiple pr to money req : to wizard view:
    def action_open_money_requisition_wizard(self):
        if not all(state == 'approved' for state in self.mapped('state')):
            raise UserError(_("You can create Money requisitions only for Approved Requisitions!"))
        else:
            """Opens the wizard to select approved requisitions"""
            return {
                'type': 'ir.actions.act_window',
                'name': 'Create Money Requisition',
                'res_model': 'multi.money.requisition.wizard',
                'view_mode': 'form',
                'target': 'new',
                'context': {
                    'default_initiator_id': self.initiator_id,
                    'default_requisition_ids': self.ids,
                    'default_purchase_requisition_type': self.mapped('purchase_requisition_type')[0]
                                                        if (all(p_tye == self.mapped('purchase_requisition_type')[0] for p_tye in self.mapped('purchase_requisition_type')))
                                                        else '',
                    'default_warehouse_id': self.warehouse_id,
                    'default_requesting_warehouse': self.requesting_warehouse,
                    'default_requisition_type': "money",
                }
            }


class EmployeeIouAccountLine(models.Model):
    _name = 'employee.iou.account.line'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Employee Iou Accounting Line'

    account_id = fields.Many2one('account.account', string='Expense Account')
    expense_date = fields.Date(string='Expense Date')
    expense_amount = fields.Float(string='Expense Money Amount')
    remarks = fields.Text(string='Remarks')
    iou_id = fields.Many2one(
        comodel_name='money.requisition', ondelete='cascade',
        required=True, index=True, copy=False, tracking=True
    )

class InheritedHrEmployee(models.Model):
    _inherit = "hr.employee"
    _description = "Inherited Hr Employee for Employee Charts of Account"
    employee_iou_account_id = fields.Many2one('account.account', string='Employee IOU Account')
    employee_iou_journal_id = fields.Many2one('account.journal',
                                              string='Employee IOU Journal', domain=[('is_cash_purchase', '=', True)])


class InheritedPurchaseOrder(models.Model):
    _inherit = 'purchase.order'
    _description = "Inherited Purchase Order for Money Requisition Reference"

    requisition_master_ids = fields.Many2many('requisition.master', string='Master Requisitions')

    all_money_requisitions_ids = fields.Many2many(
        'money.requisition',
        string='Money Requisitions',
        compute='_compute_all_money_requisitions_ids',
        store=False,
        domain=[('state', '=', 'disbursed')]
    )

    @api.depends('requisition_master_ids')
    def _compute_all_money_requisitions_ids(self):
        for rec in self:
            if rec.requisition_master_ids:
                money_reqs = self.env['money.requisition'].search([
                    ('purchase_requisition_reference_ids', 'in', rec.requisition_master_ids.ids),
                    ('state', '=', 'disbursed')
                ])
                rec.all_money_requisitions_ids = money_reqs
            else:
                rec.all_money_requisitions_ids = False

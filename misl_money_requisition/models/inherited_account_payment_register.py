from odoo import api, models, fields, _


class InheritedAccountPayRegister(models.TransientModel):
    _inherit = 'account.payment.register'
    _description = 'Inherited Account Pay Register for MR appearance on Pay Wizard'

    all_money_requisition_id = fields.Many2one(
        'money.requisition',
        string='Money Requisitions',
        compute='_compute_money_req_to_pay',
        store=False
    )

    iou_journal_id = fields.Many2one(
        related="all_money_requisition_id.iou_journal_id",
        string='IOU Journal',
        domain="[('type', '=', 'general')]",
        tracking=True,
        required=False,
    )

    @api.depends('line_ids')
    def _compute_money_req_to_pay(self):
        print('............Pay from ACC move........')
        for rec in self:
            rec.all_money_requisition_id = self.env['money.requisition'].browse([])
            move_object = self.env['account.move'].browse(rec._context.get('active_id'))
            if move_object and move_object.state == 'posted' and move_object.all_money_requisition_id:
                rec.all_money_requisition_id = move_object.all_money_requisition_id

    @api.model
    def _get_batch_available_journals(self, batch_result):
        journals = super(InheritedAccountPayRegister, self)._get_batch_available_journals(batch_result)

        active_id = self.env.context.get('active_id')
        pay_register = self.browse(active_id) if active_id else None

        if pay_register and pay_register.iou_journal_id:
            journals = pay_register.iou_journal_id

        return journals


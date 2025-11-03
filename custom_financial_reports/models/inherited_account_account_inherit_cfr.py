from odoo import models, fields, api
from num2words import num2words
from odoo.exceptions import ValidationError, UserError

class AccountAccountInheritCFR(models.Model):
    _inherit = "account.account"
    _description = "Account Account Inherit CFR"

    # @api.onchange('parent_id')
    # def _onchange_parent_id_cfr(self):
    #     #super(AccountAccountInheritCFR, self)._onchange_parent_id_dynamic()
    #
    #     if self.parent_id:
    #         parent_id = self.parent_id.id
    #         new_code = self.code or ''
    #         p_code = self.parent_id.code
    #         try:
    #             p_child_code_digit = int(self.parent_id.child_code_digit)
    #         except:
    #             p_child_code_digit = 1
    #         p_child_parent_child_type = self.parent_id.child_parent_child_type
    #
    #         if self.code == '' or self.code == False:
    #             child_row = self.env['account.account'].search([('parent_id', '=', parent_id)], order='code desc', limit=1)
    #             if child_row:
    #                 child_code = child_row.code
    #                 lst_dot_position = child_code.rfind('.')+1
    #                 try:
    #                     last_no = int((child_code)[lst_dot_position:])
    #                     new_code = p_code +'.'+ str(last_no + 1).zfill(p_child_code_digit)
    #                 except:
    #                     raise UserError('Existing invalid child code available.')
    #             else:
    #                 new_code = p_code +'.'+ str(1).zfill(p_child_code_digit)
    #                 #p_code = p_code + str(int((code_row[0].code)[1:]) + 1).zfill(4)
    #
    #         self.code = new_code

    @api.onchange('account_type')
    def _onchange_user_type_id_custom(self):
        self.reconcile = self.account_type in ('asset_receivable', 'liability_payable')
        if self.account_type == 'liquidity':
            self.reconcile = False
        elif self.internal_group == 'off_balance':
            self.reconcile = False
            self.tax_ids = False
        elif self.internal_group == 'income' and not self.tax_ids:
            self.tax_ids = self.company_ids.account_sale_tax_id
        elif self.internal_group == 'expense' and not self.tax_ids:
            self.tax_ids = self.company_ids.account_purchase_tax_id

        if self.account_type:
            pass
            # account_key = self.get_key(self.user_type_id.name)
            # if account_key:
            #     account_codes = self.search([('user_type_id', '=', self.user_type_id.id)], limit=1,
            #                                 order='code desc').code
            #     if account_codes:
            #         try:
            #             self.code = str(int(account_codes) + 1)
            #         except:
            #             if '-' in account_codes:
            #                 code = account_codes.split('-')
            #                 new_code = str(int(code[1]) + 1)
            #                 self.code = code[0] + '-' + new_code.zfill(len(code[1]))
            #             else:
            #                 self.code = account_codes
            #     else:
            #         self.code = account_key
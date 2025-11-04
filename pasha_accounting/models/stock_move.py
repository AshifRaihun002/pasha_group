from odoo import models, fields, api, _
from odoo.exceptions import UserError

class ProductCategory(models.Model):
    _inherit = 'product.category'

    input_categ_account_id = fields.Many2one('account.account', string='Parking Account')
    billing_in_process_account_id = fields.Many2one('account.account', string='Billing In Process Account')
    delivery_interim_account_id = fields.Many2one('account.account', string='Delivery Interim Account')


class StockMove(models.Model):
    _inherit = 'stock.move'

    def _get_src_account(self, accounts_data):
        """ Returns the payable account of the vendor if the move is a purchase move --> Farhan """
        self.ensure_one()
        if self.purchase_line_id and self.product_id.type == "consu" and self.product_id.categ_id.property_valuation == "real_time" and self.product_id.categ_id.property_cost_method == "average":
            if not self.product_id.categ_id.input_categ_account_id:
                raise UserError(_("Product Category doesn't have a input account configured. Please configure a input account for the product category '%s'.") % self.product_id.categ_id.name)
            return self.product_id.categ_id.input_categ_account_id.id

        return super()._get_src_account(accounts_data)


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    finished_good_move_ids = fields.One2many('account.move', 'finished_good_picking_id', string="Finished Good Moves")

    def button_validate(self):
        res = super(StockPicking, self).button_validate()
        for move in self.move_ids_without_package:
            if self.picking_type_code == 'outgoing' and move.sale_line_id and move.product_id.type == "consu" and move.product_id.categ_id.property_valuation == "manual_periodic" and move.product_id.categ_id.property_cost_method == "standard":
                accounts_data = move.product_id.product_tmpl_id.get_product_accounts()
                journal_id = accounts_data['stock_journal'].id
                if not journal_id:
                    raise UserError(_("You don't have any stock journal!"))

                account_move = self.env['account.move'].sudo().create({
                    'ref': f"Extra Journal Entry for {move.picking_id.name}",
                    'date': fields.Date.context_today(self),
                    'journal_id': journal_id,
                    'finished_good_picking_id': move.picking_id.id,
                    'company_id': move.picking_id.company_id.id,
                    'line_ids': [
                        (0, 0, {
                            'account_id': move.product_id.categ_id.delivery_interim_account_id.id,
                            'name': move.product_id.name,
                            'debit': 0.0,
                            'credit': (move.quantity * move.sale_line_id.price_unit),
                            'product_id': move.product_id.id,
                            'company_id': move.picking_id.company_id.id,
                        }),
                        (0, 0, {
                            'account_id': move.product_id.categ_id.billing_in_process_account_id.id,
                            'name': move.product_id.name,
                            'debit': (move.quantity * move.sale_line_id.price_unit),
                            'credit': 0.0,
                            'product_id': move.product_id.id,
                            'company_id': move.picking_id.company_id.id,
                        }),
                    ],
                })

                account_move.action_post()

        return res

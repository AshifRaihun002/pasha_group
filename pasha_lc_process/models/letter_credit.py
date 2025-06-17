from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from odoo.exceptions import UserError
from datetime import datetime


class LetterOfCredit(models.Model):
    _name = "letter.credit"
    _description = "Letter of Credit"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "id desc"

    def _default_warehouse_id(self):
        """Return the default warehouse for the current user and company."""
        warehouse = self.env["stock.warehouse"]
        warehouse |= self.env.user.property_warehouse_id
        warehouse = warehouse.filtered(lambda w: w.company_id == self.env.company)
        if not warehouse:
            warehouse |= self.env.user.warehouse_ids
            warehouse = warehouse.filtered(lambda w: w.company_id == self.env.company)
        return warehouse[0] if warehouse else False

    name = fields.Char(
        string="Letter of Credit",
        default=lambda s: _("New"),
        index="trigram",
        copy=False,
        readonly=True,
        required=True,
    )



    po_id = fields.Many2one(
        "purchase.order",
        string="Purchase Order",
        copy=True,
        index=True,
        readonly=False,
        domain="[('state', '=', 'purchase'), ('company_id', '=', company_id)]",
    )
    user_id = fields.Many2one(
        "res.users",
        string="Responsible",
        default=lambda self: self.env.user,
        check_company=True,
        readonly=True,
        copy=False,
    )

    requisition_id = fields.Many2many(
        "requisition.master",
        string="Requisition",
        copy=True,
        index=True,
        readonly=False,
        domain="[('state', '=', 'done'), ('company_id', '=', company_id)]",)
    origin = fields.Char(string="Source Document", tracking=True)
    lc_number = fields.Char(string="L/C Number", copy=False, tracking=True)
    partner_id = fields.Many2one(
        "res.partner", string="Vendor", tracking=True)
    related_partner_id = fields.Many2one(
        "res.partner", string="Beneficiary Name", tracking=True)
    ordering_date = fields.Date(string="Ordering Date", tracking=True)
    date_end = fields.Datetime(string="Offer Agreement Deadline", tracking=True)
    schedule_date = fields.Date(
        string="Delivery Date",
        tracking=True,
        help="The expected and scheduled delivery date where all the products are received",
    )
    description = fields.Text(string="Description", tracking=True)
    purchase_ids = fields.One2many("purchase.order", "lc_id", string="Purchase Orders", copy=False)
    lc_lines = fields.One2many("letter.credit.line", "lc_id", string="Products to Purchase", copy=True, tracking=True)

    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("confirm", "Confirmed"),
            ("approve", "Rate Approved"),
            ("done", "Done"),
            ("cancel", "Cancelled"),
        ],
        string="State",
        index=True,
        tracking=True,
        copy=False,
        default="draft",
        readonly=True,
    )

    advise_bank = fields.Char(string="Advising Bank", tracking=True)
    issue_bank = fields.Many2one("res.bank", string="Issuing Bank", tracking=True)
    port_land = fields.Char(string="Port of Land", tracking=True)
    port_destination = fields.Char(string="Port of Destination", tracking=True)
    proforma_invoice = fields.Char(string="PI Number", size=100, copy=False, tracking=True)
    customer_invoice = fields.Char(string="CI Number", size=100, copy=False, tracking=True)
    opening_date = fields.Date(string="LC Opening Date", tracking=True)
    last_shipment_date = fields.Date(string="Last Date of Shipment", tracking=True)
    expire_date = fields.Date(string="LC Expire Date", tracking=True)
    internal_notes = fields.Html("Internal Notes")

    company_id = fields.Many2one(
        "res.company",
        string="Company",
        readonly=True,
        required=True,
        index=True,
        default=lambda self: self.env.company,
    )
    warehouse_id = fields.Many2one(
        "stock.warehouse",
        string="Warehouse",
        domain="[('company_id', '=?', company_id)]",
        check_company=True,
        index=True,
        required=True,
        readonly=True,
        help="Location where the system will look for components.",
        default=_default_warehouse_id,
    )

    po_count = fields.Integer(string="Purchase Order Count", compute="_compute_purchase_related")
    offer_count = fields.Integer(string="Quotation Count", compute="_compute_purchase_related")
    picking_ready_count = fields.Integer(string="Receipt Ready Count", compute="_compute_incoming_picking_count")
    picking_done_count = fields.Integer(string="Receipt Done Count", compute="_compute_incoming_picking_count")
    landed_cost_count = fields.Integer(string="Landed Cost Count", compute="_compute_incoming_picking_count")
    landed_cost_posted_count = fields.Integer(string="Landed Cost Posted Count",
                                              compute="_compute_incoming_picking_count")
    landed_cost_actual_count = fields.Integer(string="Landed Cost Actual Count",
                                              compute="_compute_incoming_picking_count")

    _sql_constraints = [
        ("name", "unique (name)", "The name of the Consumption Order must be unique!"),
        ("lc_number", "unique (lc_number)", "The LC Number must be unique!"),
    ]

    @api.depends("po_id.state")
    def _compute_purchase_related(self):
        for lc in self:
            purchases = lc.po_id.filtered(lambda po: po.state in ("purchase", "done"))
            offers = lc.po_id.filtered(lambda po: po.state not in ("purchase", "done"))

            state = lc.state
            if lc.state == "confirm" and purchases:
                state = "approve"
            elif lc.state in ("approve", "done") and not purchases:
                state = "confirm"

            lc.update(
                {"po_count": len(purchases), "offer_count": len(offers), "state": state}
            )

    @api.depends("purchase_ids.picking_ids")
    def _compute_incoming_picking_count(self):
        for lc in self:
            pickings = lc.purchase_ids.filtered(lambda po: po.state in ("purchase", "done")).mapped(
                "picking_ids").filtered(lambda pi: pi.state != "cancel")
            landed_costs = self.env["stock.landed.cost"].search([("picking_ids", "in", pickings.ids)])

            lc.picking_ready_count = len(pickings.filtered(lambda pi: pi.state != "done"))
            lc.picking_done_count = len(pickings.filtered(lambda pi: pi.state == "done"))
            lc.landed_cost_count = len(landed_costs.filtered(lambda lc: lc.state != "cancel"))
            lc.landed_cost_posted_count = len(landed_costs.filtered(lambda lc: lc.state == "done"))
            lc.landed_cost_actual_count = len(landed_costs.filtered(lambda lc: lc.state == "actual"))

    def action_view_picking(self):
        self.ensure_one()
        purchases = self.po_id.filtered(lambda po: po.state in ("purchase", "done"))
        pickings = purchases.picking_ids.filtered(lambda pi: pi.state != "cancel")

        if not purchases or not pickings or self.state != "done":
            return

        return purchases[0]._get_action_view_picking(pickings)

    def action_view_landed_cost(self):
        self.ensure_one()
        picking_ids = self.po_id.mapped("picking_ids").filtered(lambda pi: pi.state == "done").ids
        landed_costs = self.env["stock.landed.cost"].search([("picking_ids", "in", picking_ids)])

        result = self.env["ir.actions.actions"]._for_xml_id("stock_landed_costs.action_stock_landed_cost")
        result["context"] = {"default_picking_ids": picking_ids, "default_company_id": self.company_id.id}

        if len(landed_costs) > 1:
            result["domain"] = [("picking_ids", "in", picking_ids)]
        elif landed_costs:
            result["res_id"] = landed_costs.ids[0]

        return result

    def action_confirm(self):
        without_lc_lines = self.filtered(lambda rec: not rec.lc_lines)

        if without_lc_lines:
            raise UserError(
                _(
                    "You cannot confirm without product lines. %s"
                    % without_lc_lines.mapped("name")
                )
            )

        self.write({"state": "confirm"})

    def action_cancel(self):
        """This will also set all associated quotations to cancel state."""

        done_lc = self.filtered(lambda lc: lc.state == "done")

        if done_lc:
            raise UserError(
                _(
                    "You cannot cancel a L/C that is already done.\n%s"
                    % (done_lc.mapped("name") if len(done_lc) > 1 else "")
                )
            )

        for lc in self:
            lc.purchase_ids.button_cancel()

            for po in lc.purchase_ids:
                po.message_post(
                    body=_("Cancelled by the L/C associated with this quotation.")
                )

        self.write({"state": "cancel"})

    def action_done(self):
        if self.filtered(lambda lc: lc.state != "approve"):
            raise ValidationError(
                _("You can only complete the L/C once it has been rate approved.")
            )

        invalid_records = self.filtered(
            lambda lc: not all(
                [
                    lc.expire_date,
                    lc.opening_date,
                    lc.lc_lines,
                    lc.advise_bank,
                    lc.issue_bank,
                    lc.port_land,
                    lc.port_destination,
                    lc.proforma_invoice,
                ]
            )
        )

        if invalid_records:
            if len(invalid_records) > 1:
                raise ValidationError(
                    _(
                        "Missing required fields. Please provide all required information.\n%s"
                        % invalid_records.mapped("name")
                    )
                )
            else:
                raise ValidationError(
                    _("Missing required fields. Please provide all required information.")
                )

        for rec in self:
            rec._action_done()

    def action_new_landed_cost(self):
        self.ensure_one()

        return {
            "name": _("New Landed Cost"),
            "type": "ir.actions.act_window",
            "target": "current",
            "view_mode": "form",
            "res_model": "stock.landed.cost",
            "context": {
                "default_picking_ids": self.po_id.filtered(
                    lambda po: po.state in ("purchase", "done")
                )
                    .mapped("picking_ids")
                    .filtered(lambda pi: pi.state == "done")
                    .ids,
                "default_company_id": self.company_id.id,
            },
        }

    def action_view_po(self):
        self.ensure_one()

        po_id = self.po_id.ids if self.po_id else False

        result = self.env["ir.actions.actions"]._for_xml_id(
            "purchase.purchase_form_action"
        )
        # Override the context to remove default filtering
        result["context"] = {
            "default_lc_id": self.id,
            "default_origin": self.name,
            "id": po_id,
        }
        # Choose view mode accordingly
        if (self.po_count + self.offer_count) > 1:
            result["domain"] = [("lc_id", "=", self.id)]
        elif (self.po_count + self.offer_count) == 1:
            res = self.env.ref("purchase.purchase_order_form", False)
            form_view = [(res and res.id or False, "form")]
            result["views"] = form_view + [
                (state, view)
                for state, view in result.get("views", [])
                if view != "form"
            ]
            result["res_id"] = self.po_id.filtered(
                lambda po: po.state != "cancel"
            ).ids[0]

        return result

    # def _action_done(self):
    #     self.ensure_one()
    #
    #     if not self.lc_number:
    #         raise ValidationError(
    #             _("Please provide L/C Number for setting status of L/C to done.")
    #         )
    #
    #     done_po = self.po_id.filtered(
    #         lambda po: po.state in ("purchase", "done")
    #     )
    #
    #     if not done_po:
    #         raise ValidationError(_("You must have at least one purchase order."))
    #
    #     for po in done_po:
    #         po_partner = po.partner_id
    #
    #         if po_partner:
    #             vals = {
    #                 # "name": f"{po_partner.name} #{self.lc_number}",
    #                 "property_stock_customer": po_partner.property_stock_customer,
    #                 "property_stock_supplier": po_partner.property_stock_supplier,
    #                 "property_product_pricelist": po_partner.property_product_pricelist,
    #                 "credit_limit": po_partner.credit_limit,
    #                 "total_due": po_partner.total_due,
    #                 "total_overdue": po_partner.total_overdue,
    #                 "user_id": po_partner.user_id.id,
    #                 "trust": po_partner.trust,
    #                 "company_type": po_partner.company_type,
    #             }
    #             po.partner_id = po_partner.copy(vals)
    #             po.picking_ids.write({"partner_id": po.partner_id.id})
    #
    #     keep_lc_offer = (
    #         self.env["ir.config_parameter"].sudo().get_param("brac_lc_process.keep_lc_offer")
    #     )
    #
    #     lc_offers = self.purchase_ids.filtered(
    #         lambda po: po.state not in ("purchase", "done")
    #     )
    #
    #     if lc_offers and not keep_lc_offer:
    #         lc_offers.button_cancel()
    #
    #         for offer in lc_offers:
    #             offer.message_post(
    #                 body=_(
    #                     "Cancelled by the L/C associated with this quotation. Reason: L/C Done"
    #                 )
    #             )
    #
    #     self.write({"state": "done"})

    def _action_done(self):
        self.ensure_one()

        if not self.lc_number:
            raise ValidationError(
                _("Please provide L/C Number for setting status of L/C to done.")
            )

        done_po = self.po_id.filtered(
            lambda po: po.state in ("purchase", "done")
        )

        if not done_po:
            raise ValidationError(_("You must have at least one purchase order."))

        for po in done_po:
            po_partner = po.partner_id

            if po_partner:
                vals = {
                    # Remove or handle the stock location fields
                    "property_product_pricelist": po_partner.property_product_pricelist.id if po_partner.property_product_pricelist else False,
                    "credit_limit": po_partner.credit_limit,
                    "total_due": po_partner.total_due,
                    "total_overdue": po_partner.total_overdue,
                    "user_id": po_partner.user_id.id if po_partner.user_id else False,
                    "trust": po_partner.trust,
                    "company_type": po_partner.company_type,
                }
                # Create the new partner first
                new_partner = po_partner.copy(vals)
                # Then set the stock locations separately
                if po_partner.property_stock_customer:
                    new_partner.property_stock_customer = po_partner.property_stock_customer.id
                if po_partner.property_stock_supplier:
                    new_partner.property_stock_supplier = po_partner.property_stock_supplier.id

                po.partner_id = new_partner
                po.picking_ids.write({"partner_id": new_partner.id})

        keep_lc_offer = (
            self.env["ir.config_parameter"].sudo().get_param("brac_lc_process.keep_lc_offer")
        )

        lc_offers = self.purchase_ids.filtered(
            lambda po: po.state not in ("purchase", "done")
        )

        if lc_offers and not keep_lc_offer:
            lc_offers.button_cancel()

            for offer in lc_offers:
                offer.message_post(
                    body=_(
                        "Cancelled by the L/C associated with this quotation. Reason: L/C Done"
                    )
                )

        self.write({"state": "done"})

    @api.ondelete(at_uninstall=False)
    def _unlink_except_confirmed(self):
        for order in self:
            if order.state == "done":
                raise UserError(_("You cannot delete a completed L/C."))

            if order.state not in ("draft", "cancel"):
                raise UserError(
                    _(
                        "You cannot delete an L/C once it has been confirmed. You must first cancel it."
                    )
                )

    @api.returns("self", lambda value: value.id)
    def copy(self, default=None):
        default = dict(default or {})
        # Generate a new name for the L/C
        copied_lc = super().copy(default)
        copied_lc._message_log(
            body=_("This entry has been duplicated from %s", self._get_html_link())
        )

        return copied_lc

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals["name"] = self.env["ir.sequence"].next_by_code("lc_name") or _("New")

        return super().create(vals_list)


class LetterCreditLine(models.Model):
    _name = "letter.credit.line"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = "L/C Line"
    _rec_name = "product_id"

    lc_id = fields.Many2one(
        "letter.credit",
        string="L/C",
        required=True,
        index=True,
        ondelete="cascade",
        check_company=True,
    )
    product_id = fields.Many2one(
        "product.product",
        string="Product",
        required=True,
        check_company=True,
        domain="['|', ('company_id', '=', company_id), ('company_id', '=', False)]",
    )
    default_code = fields.Char(
        string="Internal Reference", readonly=True, related="product_id.default_code"
    )
    product_uom = fields.Many2one(
        "uom.uom",
        string="Product Unit of Measure",
        compute="_compute_product_uom",
        store=True,
        readonly=False,
        precompute=True,
        required=True,
        domain="[('category_id', '=', product_uom_category_id)]",
    )
    product_uom_category_id = fields.Many2one(
        related="product_id.uom_id.category_id", store=True, readonly=True
    )
    product_qty = fields.Float(
        string="Quantity", default=1.0, digits="Product Unit of Measure", required=True
    )
    ordered_qty = fields.Float(
        compute="_compute_ordered_qty", string="Ordered Quantities", store=True
    )
    requisition_id = fields.Many2one('requisition.master', string='Requisition', tracking=True)
    requisition_line_id = fields.Many2one(
        "requisition.product.service", string="Requisition Line", readonly=False, copy=True
    )
    move_id = fields.Many2one(
        "stock.move", string="Downstream Move", copy=False, readonly=True
    )
    company_id = fields.Many2one(
        related="lc_id.company_id", store=True, index=True, readonly=True
    )

    # @api.constrains("requisition_line_id", "product_id")
    # def _check_requisition_line(self):
    #     for line in self:
    #         if line.lc_id.requisition_id and not line.requisition_line_id:
    #             raise ValidationError(
    #                 _(
    #                     "The L/C line must have a requisition line.\n Product: [%s]"
    #                     % line.product_id.display_name
    #                 )
    #             )

    # def _check_product_line(self):
    #     for line in self:
    #         if line.requisition_line_id:
    #             if line.requisition_line_id.remaining_qty < line.product_qty:
    #                 raise ValidationError(
    #                     _(
    #                         "The quantity of the L/C line can't be greater than the remaining quantity of the requisition line."
    #                     )
    #                 )
    #             if line.requisition_line_id.product_id != line.product_id:
    #                 raise ValidationError(
    #                     _(
    #                         "The product of the requisition line must be the same as the product of the L/C line."
    #                     )
    #                 )

    @api.depends("product_id")
    def _compute_product_uom(self):
        for line in self:
            line.product_uom = line.product_id.uom_id.id

    @api.depends("lc_id.po_id.state")
    def _compute_ordered_qty(self):
        for line in self:
            total = 0.0
            lc = line.lc_id

            # Use the single PO reference from po_id instead of looping over multiple purchase orders
            po = lc.po_id
            if po and po.state in ["purchase", "done"]:
                # Filter PO lines to match the product in the current LC line
                for po_line in po.order_line.filtered(lambda order_line: order_line.product_id == line.product_id):
                    # Convert the quantity to the LC line's UoM if needed
                    if po_line.product_uom != line.product_uom:
                        total += po_line.product_uom._compute_quantity(po_line.product_qty, line.product_uom)
                    else:
                        total += po_line.product_qty

            # Set the total ordered quantity
            line.ordered_qty = total

            # Update the state of the LC based on ordered quantity
            if total > 0 and lc.state == "confirm":
                lc.write({"state": "approve"})
            elif total == 0.0 and lc.state in ("approve", "done"):
                lc.write({"state": "confirm"})

    @api.onchange("product_id")
    def _onchange_product_id(self):
        if self.product_id:
            self.product_uom = self.product_id.uom_id.id
            self.product_qty = 1.0

odoo.define("misl_operating_unit.companies_list", function (require) {
  "use strict";
  const AbstractAction = require("web.AbstractAction");
  const core = require("web.core");
  const _t = core._t;

  const CompaniesTree = AbstractAction.extend({
    contentTemplate: "CompaniesTree",

    events: {
      "click .company_name": "view_company",
    },

    init: function (parent, context) {
      this._super(parent, context);
      this.renderCompanyDetails();
    },

    renderCompanyDetails: function () {
      let self = this;
      this._rpc({
        route: "/get/parent/company",
      }).then(function (result) {
        self.parent_len = result[1];
        $.ajax({
          url: "/get/parent/child_company",
          type: "POST",
          data: JSON.stringify(result[0]),
          success: function (value) {
            $("#o_parent_company").append(value);
          },
        });
      });
    },

    view_company: function (ev) {
      if (ev.target.parentElement.className) {
        let id = parseInt(ev.target.parentElement.parentElement.children[0].id);
        this.do_action({
          name: _t("Company"),
          type: "ir.actions.act_window",
          res_model: "res.company",
          res_id: id,
          view_mode: "form",
          views: [[false, "form"]],
        });
      }
    },
  });

  core.action_registry.add("companies_tree_tag", CompaniesTree);
});

# -*- coding: utf-8 -*-
from odoo import http
from odoo.exceptions import UserError
from odoo.http import request


class CompanyDashboard(http.Controller):
    @http.route(
        "/get/parent/company", type="json", auth="public", methods=["POST"], csrf=False
    )
    def get_company_ids(self):
        companies = (
            request.env["res.company"].sudo().search([("parent_id", "=", False)])
        )
        names = []
        key = []
        if len(companies) == 1:
            key.append(companies.id)
            key.append(len(companies.child_ids))
            return key
        elif len(companies) == 0:
            raise UserError(
                "Should not have parent for the company in the top of the chart"
            )
        else:
            for company in companies:
                names.append(company.name)
            raise UserError("These companies have no parent %s" % (names))

    def get_nodes(self, child_ids):
        if child_ids:
            nodes = "<ul>"
            for child in child_ids:
                view = (
                    """ <li id='"""
                    + str(child.id)
                    + """'><a id='"""
                    + str(child.id)
                    + """' class="o_company_border">"""
                    + str(child.name)
                    + """</a>"""
                )
                if child.child_ids:
                    child_nodes = self.get_nodes(child.child_ids)
                    view += child_nodes
                nodes += view + """</li>"""
            nodes += """</ul>"""
            return nodes
        return ""

    @http.route(
        "/get/parent/child_company",
        type="http",
        auth="user",
        methods=["POST"],
        csrf=False,
    )
    def get_parent_child(self, **post):
        if post:
            val = 0
            for line in post:
                if line:
                    val = int(line)
            child_ids = request.env["res.company"].sudo().browse(val).child_ids
            company = request.env["res.company"].sudo().browse(val)
            table = """<ul>"""
            view = (
                """ <li id="parent" class='o_chart_head'><a id='"""
                + str(val)
                + """' class="o_company_border">"""
                + str(company.name)
                + """</a>"""
            )
            table += view
            nodes = self.get_nodes(child_ids)
            table += nodes
            table += """</li></ul>"""
            return table

    @http.route(
        "/get/child/company_data",
        type="json",
        auth="user",
        methods=["POST"],
        csrf=False,
    )
    def get_child_data(self, click_id):
        if click_id:
            company = request.env["res.company"].sudo().browse(int(click_id))
            if company.child_ids:
                return self.get_nodes(company.child_ids)
        return ""

import logging

from odoo import api, fields, models

# from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class InheritHrPayslipEmployees(models.TransientModel):
    _inherit = "hr.payslip.employees"

    def _get_company_id(self):
        return (
            self.env["hr.payslip.run"]
            .search([("id", "=", self.env.context.get("active_id"))])
            .company_id.id
        )

    def _get_department_id(self):
        return (
            self.env["hr.payslip.run"]
            .search([("id", "=", self.env.context.get("active_id"))])
            .department_id.id
        )

    company_id = fields.Many2one(
        "res.company", string="Company", default=_get_company_id, readonly=True
    )
    department_id = fields.Many2one(
        "hr.department", string="Department", default=_get_department_id, readonly=True
    )
    update_existing_payslips = fields.Boolean(
        string="Update Existing Payslips", default=False
    )

    def _get_payslip_run(self):
        active_id = self.env.context.get("active_id")
        if not active_id:
            return None

        payslip_run = self.env["hr.payslip.run"].browse(active_id)
        return payslip_run

    def _get_employee_domain(self):
        domain = [
            ("active", "=", True),
            ("contract_id.active", "=", True),
            ("contract_id.state", "=", "open"),
        ]
        if self.company_id:
            domain.append(("company_id", "=", self.company_id.id))
        if self.department_id:
            domain.append(("department_id", "=", self.department_id.id))

        payslip_run = self._get_payslip_run()
        if payslip_run:
            domain += [
                ("contract_id.date_start", "<=", payslip_run.date_end),
                "|",
                ("contract_id.date_end", "=", False),
                ("contract_id.date_end", ">=", payslip_run.date_start),
            ]
        return domain

    @api.onchange("company_id", "department_id")
    def set_employee_domain(self):
        domain = self._get_employee_domain()
        return {"domain": {"employee_ids": domain}}

    def update_payslips(self):
        payslip_run = self._get_payslip_run()

        if not payslip_run:
            return None

        existing_payslips = payslip_run.slip_ids
        self.employee_ids = (
            self.env["hr.employee"].sudo().browse(existing_payslips.employee_id.ids)
        )
        existing_payslips.unlink()
        self.env.cr.commit()

        res = super(
            InheritHrPayslipEmployees,
            self.with_context(month=payslip_run.month, year=payslip_run.year),
        ).compute_sheet()
        return res

    def compute_sheet(self):
        payslip_run = self._get_payslip_run()
        if not payslip_run:
            return None

        # ✅ Fetch date_start and date_end if active_id exists
        active_id = self.env.context.get('active_id')
        if active_id:
            [run_data] = self.env['hr.payslip.run'].browse(active_id).read(['date_start', 'date_end'])
            from_date = run_data.get('date_start')
            end_date = run_data.get('date_end')
        else:
            from_date = payslip_run.date_start
            end_date = payslip_run.date_end

        if not self.employee_ids:
            domain = self._get_employee_domain()
            self.employee_ids = self.env["hr.employee"].sudo().search(domain)

        existing_payslips = payslip_run.slip_ids.filtered(
            lambda s: s.employee_id.id in self.employee_ids.ids
        )

        if existing_payslips:
            if self.update_existing_payslips:
                existing_payslips.unlink()
                self.env.cr.commit()
            else:
                existing_employee_ids = existing_payslips.employee_id.ids
                _logger.info(
                    f"SKIPPING...already existed payslip for employee_ids: {existing_employee_ids}."
                )

                self.employee_ids = self.employee_ids.filtered(
                    lambda x: x.id not in existing_employee_ids
                )

        # ✅ Pass dates into context for use downstream
        res = super(
            InheritHrPayslipEmployees,
            self.with_context(
                month=payslip_run.month,
                year=payslip_run.year,
                force_date_from=from_date,
                force_date_to=end_date,
            ),
        ).compute_sheet()

        return res

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError
from datetime import datetime, timedelta
import calendar
from dateutil.relativedelta import relativedelta
from odoo.tools import get_fiscal_year


class AccParticularReportWizard(models.TransientModel):
    _name = "acc.particular.report.wizard"
    _description = "Account Particular Report Wizard"

    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    type = fields.Selection([
        ('BL', 'Balance Sheet'),
        ('PL', 'Profit & Loss'),
    ], string='Report Type')
    #('CF', 'Cash Flow'), ('EQ', 'Equity'),
    acc_particular_id = fields.Many2one('acc.particular', string='Report Name', ondelete='cascade')
    # acc_particular_id = fields.Many2one('acc.particular', string='Report Name', ondelete='cascade', domain="[('type', '=', type)]")

    currency = fields.Selection([
        ('bdt', 'BDT'),
        ('usd', 'USD'),
    ], string='Currency', default='bdt')
    rate = fields.Float(string='Rate', default=1.00)

    is_cmp = fields.Boolean(string='Enable Comparison')
    include_notes = fields.Boolean(string='Include Notes')
    include_op_balance = fields.Boolean(string='Include Opening Balance', default=True)

    start_date = fields.Date(string='Start Date')
    end_date = fields.Date(string='End Date')

    cmp_start_date = fields.Date(string='Start Date')
    cmp_end_date = fields.Date(string='End Date')

    @api.constrains('start_date', 'end_date', 'cmp_start_date', 'cmp_end_date')
    def date_constrains(self):
        if self.start_date > self.end_date:
            raise ValidationError(_('Start date cannot be greater than the end date.'))
        if self.cmp_start_date > self.cmp_end_date:
            raise ValidationError(_('Compared start date cannot be greater than the compared end date.'))

    @api.onchange('date_range', 'financial_year')
    def onchange_date_range(self):
        if self.date_range:
            date = datetime.today()
            if self.date_range == 'today':
                self.start_date = date.strftime("%Y-%m-%d")
                self.end_date = date.strftime("%Y-%m-%d")
            if self.date_range == 'this_week':
                day_today = date - timedelta(days=date.weekday())
                self.start_date = (day_today - timedelta(days=date.weekday())).strftime("%Y-%m-%d")
                self.end_date = (day_today + timedelta(days=6)).strftime("%Y-%m-%d")
            if self.date_range == 'this_month':
                self.start_date = datetime(date.year, date.month, 1).strftime("%Y-%m-%d")
                self.end_date = datetime(date.year, date.month, calendar.mdays[date.month]).strftime("%Y-%m-%d")
            if self.date_range == 'this_quarter':
                if int((date.month - 1) / 3) == 0:  # First quarter
                    self.start_date = datetime(date.year, 1, 1).strftime("%Y-%m-%d")
                    self.end_date = datetime(date.year, 3, calendar.mdays[3]).strftime("%Y-%m-%d")
                if int((date.month - 1) / 3) == 1:  # Second quarter
                    self.start_date = datetime(date.year, 4, 1).strftime("%Y-%m-%d")
                    self.end_date = datetime(date.year, 6, calendar.mdays[6]).strftime("%Y-%m-%d")
                if int((date.month - 1) / 3) == 2:  # Third quarter
                    self.start_date = datetime(date.year, 7, 1).strftime("%Y-%m-%d")
                    self.end_date = datetime(date.year, 9, calendar.mdays[9]).strftime("%Y-%m-%d")
                if int((date.month - 1) / 3) == 3:  # Fourth quarter
                    self.start_date = datetime(date.year, 10, 1).strftime("%Y-%m-%d")
                    self.end_date = datetime(date.year, 12, calendar.mdays[12]).strftime("%Y-%m-%d")
            if self.date_range == 'this_financial_year':
                company = self.env.company
                fiscal_year_start, fiscal_year_end = get_fiscal_year(date, day=company.fiscalyear_last_day,
                                                                     month=int(company.fiscalyear_last_month))

                self.start_date = fiscal_year_start.strftime("%Y-%m-%d")
                self.end_date = fiscal_year_end.strftime("%Y-%m-%d")
            date = (datetime.now() - relativedelta(days=1))
            if self.date_range == 'yesterday':
                self.start_date = date.strftime("%Y-%m-%d")
                self.end_date = date.strftime("%Y-%m-%d")
            date = (datetime.now() - relativedelta(days=7))
            if self.date_range == 'last_week':
                day_today = date - timedelta(days=date.weekday())
                self.start_date = (day_today - timedelta(days=date.weekday())).strftime("%Y-%m-%d")
                self.end_date = (day_today + timedelta(days=6)).strftime("%Y-%m-%d")
            date = (datetime.now() - relativedelta(months=1))
            if self.date_range == 'last_month':
                self.start_date = datetime(date.year, date.month, 1).strftime("%Y-%m-%d")
                self.end_date = datetime(date.year, date.month, calendar.mdays[date.month]).strftime("%Y-%m-%d")
            date = (datetime.now() - relativedelta(months=3))
            if self.date_range == 'last_quarter':
                if int((date.month - 1) / 3) == 0:  # First quarter
                    self.start_date = datetime(date.year, 1, 1).strftime("%Y-%m-%d")
                    self.end_date = datetime(date.year, 3, calendar.mdays[3]).strftime("%Y-%m-%d")
                if int((date.month - 1) / 3) == 1:  # Second quarter
                    self.start_date = datetime(date.year, 4, 1).strftime("%Y-%m-%d")
                    self.end_date = datetime(date.year, 6, calendar.mdays[6]).strftime("%Y-%m-%d")
                if int((date.month - 1) / 3) == 2:  # Third quarter
                    self.start_date = datetime(date.year, 7, 1).strftime("%Y-%m-%d")
                    self.end_date = datetime(date.year, 9, calendar.mdays[9]).strftime("%Y-%m-%d")
                if int((date.month - 1) / 3) == 3:  # Fourth quarter
                    self.start_date = datetime(date.year, 10, 1).strftime("%Y-%m-%d")
                    self.end_date = datetime(date.year, 12, calendar.mdays[12]).strftime("%Y-%m-%d")
            if self.date_range == 'last_financial_year':
                company = self.env.company
                last_year_date = datetime.now() - relativedelta(years=1)
                fiscal_year_start, fiscal_year_end = get_fiscal_year(last_year_date, day=company.fiscalyear_last_day,
                                                                     month=int(company.fiscalyear_last_month))

                self.start_date = fiscal_year_start.strftime("%Y-%m-%d")
                self.end_date = fiscal_year_end.strftime("%Y-%m-%d")

    financial_year = fields.Selection(
        [('april_march', '1 April to 31 March'),
         ('july_june', '1 july to 30 June'),
         ('january_december', '1 Jan to 31 Dec')],
        string='Financial Year')

    date_range = fields.Selection(
        [('today', 'Today'),
         ('this_week', 'This Week'),
         ('this_month', 'This Month'),
         ('this_quarter', 'This Quarter'),
         ('this_financial_year', 'This financial Year'),
         ('yesterday', 'Yesterday'),
         ('last_week', 'Last Week'),
         ('last_month', 'Last Month'),
         ('last_quarter', 'Last Quarter'),
         ('last_financial_year', 'Last Financial Year')],
        string='Date Range',
    )

    @api.onchange('type')
    def _onchange_type(self):
        return {'value': {'acc_particular_id': False}}

    @api.onchange('currency', 'type')
    def _onchange_currency(self):
        if self.currency == 'usd':
            particular_obj = self.env['acc.particular'].search([('type', '=', self.type), ('active', '=', True)], limit=1)
            if particular_obj:
                return {'value': {'rate': particular_obj.usd_rate}}
        else:
            return {'value': {'rate': 1.00}}


    def action_pdf(self):
        start_date = self.start_date
        end_date = self.end_date
        cmp_start_date = self.cmp_start_date
        cmp_end_date = self.cmp_end_date
        type = self.type
        is_cmp = self.is_cmp
        rate = self.rate
        currency = self.currency
        acc_particular_id = self.acc_particular_id

        # get data from sql
        data = {
            'ftr_id': self.id,
            'type': type,
            'start_date': start_date,
            'end_date': end_date,
            'cmp_start_date': cmp_start_date,
            'cmp_end_date': cmp_end_date,
            'is_cmp': is_cmp,
            'rate': rate,
            'currency': currency
        }

        return self.env.ref('custom_financial_reports.acc_particular_report_tmpl_pdf').with_context(landscape=False).report_action(self, data=data)


    def action_html(self):
        start_date = self.start_date
        end_date = self.end_date
        cmp_start_date = self.cmp_start_date
        cmp_end_date = self.cmp_end_date
        type = self.type
        is_cmp = self.is_cmp
        rate = self.rate
        currency = self.currency

        # get data from sql
        data = self.data_sql(type, start_date, end_date, cmp_start_date, cmp_end_date, is_cmp, rate, currency)

        return self.env.ref(
            'custom_financial_reports.acc_particular_report_tmpl_html').with_context(landscape=False).report_action(self,
                                                                                                                   data=data)

    def data_sql(self, type, start_date, end_date, cmp_start_date, cmp_end_date, is_cmp, rate, currency):
        cmp_select_filter = ""
        cmp_filter = ""
        type_domain = ()
        type_filter = ""
        acc_particular_id = self.acc_particular_id.id
        profit_loss_id = self.acc_particular_id.profit_loss_id.id or 0
        rpt_title_name = self.acc_particular_id.rpt_title_name
        if type == 'PL':
            profit_loss_id = acc_particular_id

        if type in ('PL', 'CF'):
            type_domain = (type,)
            #type_filter = "AND acp.type = '%s'" % type
            type_filter = "AND acp.id = %s" % (acc_particular_id,)
        else:
            type_domain = ('BL', 'PL')
            type_domain2 = (acc_particular_id,profit_loss_id)
            #type_filter = "AND acp.type in {0}".format(type_domain)
            type_filter = "AND acp.id in {0}".format(type_domain2)

        #acc_particular_obj = self.env['acc.particular'].search([('type', 'in', type_domain), ('active', '=', True)])
        acc_particular_obj = self.env['acc.particular'].sudo().search([('id', 'in', [acc_particular_id, profit_loss_id]), ('active', '=', True)])

        #line_rows = self.env['acc.particular.line'].search([('acc_particular_id.type', 'in', type_domain), ('acc_particular_id.active', '=', True)])
        line_rows = self.env['acc.particular.line'].sudo().search([('acc_particular_id', 'in', [acc_particular_id, profit_loss_id]), ('acc_particular_id.active', '=', True)])

        # bl_list = {'BL01', 'BL11', 'BL12', 'BL13', 'BL14', 'BL15', 'BL16', 'BL21', 'BL22', 'BL23', 'BL26', 'BL27', 'BL28', 'BL29', 'BL36'}
        # pl_list = {'PL01', 'PL02', 'PL03', 'PL04', 'PL05', 'PL11', 'PL12', 'PL21', 'PL22', 'PL31'}

        bl_list = {'BL01', 'BL02', 'BL03', 'BL04', 'BL11', 'BL12', 'BL13', 'BL14', 'BL21', 'BL22', 'BL23', 'BL24',
                   'BL25', 'BL26', 'BL27', 'BL28', 'BL31', 'BL32', 'BL34', 'BL35', 'BL36', 'BL37', 'BL38', 'BL39'}
        pl_list = {'PL01', 'PL02', 'PL03', 'PL11', 'PL12', 'PL13', 'PL16', 'PL21', 'PL26', 'PL31', 'PL32', 'PL36'}

        cf_list = {'CF01',  'CF02',  'CF03',  'CF04',  'CF05',  'CF06',  'CF11',  'CF12',  'CF16',  'CF17',  'CF18',  'CF26',  'CF27',  'CF28',  'CF29',  'CF36'}

        data_dict = {}
        for row in line_rows:
            code = str(row.code)
            op_amt = 0
            amt = 0
            op_cmp_amt = 0
            cmp_amt = 0
            if row.value_type == 'fixed':
                if currency == 'bdt':
                    amt = row.fixed_amt
                    cmp_amt = row.fixed_cmp_amt
                else:
                    try:
                        amt = row.fixed_amt / rate
                        cmp_amt = row.fixed_cmp_amt / rate
                    except:
                        amt = 0
                        cmp_amt = 0
            data_dict[code] = {
                'name': row.name,
                'code': row.code,
                'notes': row.notes,
                'include_op': row.include_op_balance or False,
                'op_amt': op_amt,
                'amt': amt,
                'op_cmp_amt': op_cmp_amt,
                'cmp_amt': cmp_amt
            }

        if is_cmp:
            cmp_select_filter = ", COALESCE(SUM(main_tbl.op_cmp_amt), 0) AS op_cmp_amt, COALESCE(SUM(main_tbl.cmp_amt), 0) AS cmp_amt"
            cmp_filter = ", COALESCE(SUM(CASE WHEN (acpld.amt_type = 'dr' AND DATE(date) < '{0}') THEN COALESCE(acpld.sign::INT * amvl.debit, 0) ELSE CASE WHEN (acpld.amt_type = 'cr' AND DATE(date) < '{0}') THEN COALESCE(acpld.sign::INT * amvl.credit, 0) ELSE CASE WHEN (acpld.amt_type = 'blnc' AND DATE(date) < '{0}') THEN COALESCE(acpld.sign::INT * amvl.balance, 0) ELSE 0 END END END)/{2}, 0) AS op_cmp_amt, COALESCE(SUM(CASE WHEN (acpld.amt_type = 'dr' AND DATE(date) BETWEEN '{0}' AND '{1}') THEN COALESCE(acpld.sign::INT * amvl.debit, 0) ELSE CASE WHEN (acpld.amt_type = 'cr' AND DATE(date) BETWEEN '{0}' AND '{1}') THEN COALESCE(acpld.sign::INT * amvl.credit, 0) ELSE CASE WHEN (acpld.amt_type = 'blnc' AND DATE(date) BETWEEN '{0}' AND '{1}') THEN COALESCE(acpld.sign::INT * amvl.balance, 0) ELSE 0 END END END)/{2}, 0) AS cmp_amt".format(
                cmp_start_date, cmp_end_date, rate)

        data_sql = """
                    SELECT acpl.name, acpl.code, acpl.notes,
                        COALESCE(SUM(CASE WHEN (acpld.amt_type = 'dr' AND DATE(date) < '{0}') THEN COALESCE(acpld.sign::INT * amvl.debit, 0) ELSE
                            CASE WHEN (acpld.amt_type = 'cr' AND DATE(date) < '{0}') THEN COALESCE(acpld.sign::INT * amvl.credit, 0) ELSE
                            CASE WHEN (acpld.amt_type = 'blnc' AND DATE(date) < '{0}') THEN COALESCE(acpld.sign::INT * amvl.balance, 0) ELSE 0
                            END END END)/{4}, 0) AS op_amt,
                        COALESCE(SUM(CASE WHEN (acpld.amt_type = 'dr' AND DATE(date) BETWEEN '{0}' AND '{1}') THEN COALESCE(acpld.sign::INT * amvl.debit, 0) ELSE
                            CASE WHEN (acpld.amt_type = 'cr' AND DATE(date) BETWEEN '{0}' AND '{1}') THEN COALESCE(acpld.sign::INT * amvl.credit, 0) ELSE
                            CASE WHEN (acpld.amt_type = 'blnc' AND DATE(date) BETWEEN '{0}' AND '{1}') THEN COALESCE(acpld.sign::INT * amvl.balance, 0) ELSE 0
                            END END END)/{4}, 0) AS amt
                        {2}
                    FROM acc_particular acp
                    LEFT JOIN acc_particular_line acpl ON acpl.acc_particular_id = acp.id
                    LEFT JOIN acc_particular_line_details acpld ON acpld.acc_particular_line_id = acpl.id
                    LEFT JOIN account_move_line amvl ON amvl.account_id = acpld.account_id
                    WHERE amvl.parent_state='posted' AND acp.active = 'True'
                    {3}
                    GROUP BY acpl.code, acpl.name, acpl.notes
                    ORDER BY acpl.code
                    """.format(start_date, end_date, cmp_filter, type_filter, rate)
        self.env.cr.execute(data_sql)
        data_list = self.env.cr.dictfetchall()

        for rec in data_list:
            sql_code = rec['code']

            dict_value = data_dict[sql_code]
            if dict_value:
                dict_value['op_amt'] = rec['op_amt']
                dict_value['amt'] = rec['amt']
                if is_cmp:
                    dict_value['op_cmp_amt'] = rec['op_cmp_amt']
                    dict_value['cmp_amt'] = rec['cmp_amt']

        config_codes = set(data_dict.keys())

        report_list = set()

        if type == 'PL':
            report_list = pl_list
        elif type == 'CF':
            report_list = cf_list
        else:
            report_list = bl_list.union(pl_list)

        missing_codes = sorted(report_list.difference(config_codes))

        if missing_codes:
            miss_codes = ', '.join(missing_codes)
            raise UserError(_('%s code(s) missing in account particular configuration.') % (miss_codes,))

        z_view_rule = ''

        if len(acc_particular_obj) < 1:
            if acc_particular_obj.z_view_rule == 'dash':
                z_view_rule = '-'
        else:
            z_view_rule = '-'

        data_bl_detail_sql = ""
        data_pl_detail_sql = ""

        data_bl_detail_list = []
        data_pl_detail_list = []

        if type in ('BL'):
            data_bl_detail_sql = """
                            SELECT main_tbl.notes, main_tbl.name, main_tbl.p_code, main_tbl.include_op, CONCAT((jsonb_each_text(coa.code_store)).value, ' ', jsonb_extract_path_text(coa.name,'en_US')) AS acc_name, COALESCE(SUM(main_tbl.op_amt), 0) AS op_amt, COALESCE(SUM(main_tbl.amt), 0) AS amt {3}
                            FROM account_account coa
                            JOIN (
                                SELECT acpl.name AS name, acpl.code AS p_code, acpl.notes AS notes, COALESCE(acpl.include_op_balance, 'False') AS include_op, acpld.account_id AS account_id,
                                    COALESCE(SUM(CASE WHEN (acpld.amt_type = 'dr' AND DATE(date) < '{0}') THEN COALESCE(acpld.sign::INT * amvl.debit, 0) ELSE
                                        CASE WHEN (acpld.amt_type = 'cr' AND DATE(date) < '{0}') THEN COALESCE(acpld.sign::INT * amvl.credit, 0) ELSE
                                        CASE WHEN (acpld.amt_type = 'blnc' AND DATE(date) < '{0}') THEN COALESCE(acpld.sign::INT * amvl.balance, 0) ELSE 0
                                        END END END)/{4}, 0) AS op_amt,
                                    COALESCE(SUM(CASE WHEN (acpld.amt_type = 'dr' AND DATE(date) BETWEEN '{0}' AND '{1}') THEN COALESCE(acpld.sign::INT * amvl.debit, 0) ELSE
                                        CASE WHEN (acpld.amt_type = 'cr' AND DATE(date) BETWEEN '{0}' AND '{1}') THEN COALESCE(acpld.sign::INT * amvl.credit, 0) ELSE
                                        CASE WHEN (acpld.amt_type = 'blnc' AND DATE(date) BETWEEN '{0}' AND '{1}') THEN COALESCE(acpld.sign::INT * amvl.balance, 0) ELSE 0
                                        END END END)/{4}, 0) AS amt
                                    {2}
                                FROM acc_particular acp
                                LEFT JOIN acc_particular_line acpl ON acpl.acc_particular_id = acp.id
                                LEFT JOIN acc_particular_line_details acpld ON acpld.acc_particular_line_id = acpl.id
                                LEFT JOIN account_move_line amvl ON amvl.account_id = acpld.account_id
                                WHERE amvl.parent_state='posted' AND acp.active = 'True'
                                AND acp.type = 'BL'
                                AND acp.id = {5}
                                GROUP BY acpl.name, acpl.code, acpl.notes, acpld.account_id, acpl.include_op_balance
                            ) main_tbl ON main_tbl.account_id = coa.id
                            GROUP BY main_tbl.notes, main_tbl.p_code, main_tbl.name, coa.code_store, coa.name, main_tbl.include_op
                            ORDER BY main_tbl.notes::TEXT, coa.name ASC
                        """.format(start_date, end_date, cmp_filter, cmp_select_filter, rate, acc_particular_id)
            self.env.cr.execute(data_bl_detail_sql)
            data_bl_detail_list = self.env.cr.dictfetchall()

        if type in ('BL', 'PL'):
            data_pl_detail_sql = """
                            SELECT main_tbl.notes, main_tbl.name, main_tbl.p_code, main_tbl.include_op, CONCAT((jsonb_each_text(coa.code_store)).value, ' ', jsonb_extract_path_text(coa.name,'en_US')) AS acc_name, COALESCE(SUM(main_tbl.op_amt), 0) AS op_amt, COALESCE(SUM(main_tbl.amt), 0) AS amt {3}
                            FROM account_account coa
                            JOIN (
                                SELECT acpl.name AS name, acpl.code AS p_code, acpl.notes AS notes, COALESCE(acpl.include_op_balance, 'False') AS include_op, acpld.account_id AS account_id,
                                    COALESCE(SUM(CASE WHEN (acpld.amt_type = 'dr' AND DATE(date) < '{0}') THEN COALESCE(acpld.sign::INT * amvl.debit, 0) ELSE
                                        CASE WHEN (acpld.amt_type = 'cr' AND DATE(date) < '{0}') THEN COALESCE(acpld.sign::INT * amvl.credit, 0) ELSE
                                        CASE WHEN (acpld.amt_type = 'blnc' AND DATE(date) < '{0}') THEN COALESCE(acpld.sign::INT * amvl.balance, 0) ELSE 0
                                        END END END)/{4}, 0) AS op_amt,
                                    COALESCE(SUM(CASE WHEN (acpld.amt_type = 'dr' AND DATE(date) BETWEEN '{0}' AND '{1}') THEN COALESCE(acpld.sign::INT * amvl.debit, 0) ELSE
                                        CASE WHEN (acpld.amt_type = 'cr' AND DATE(date) BETWEEN '{0}' AND '{1}') THEN COALESCE(acpld.sign::INT * amvl.credit, 0) ELSE
                                        CASE WHEN (acpld.amt_type = 'blnc' AND DATE(date) BETWEEN '{0}' AND '{1}') THEN COALESCE(acpld.sign::INT * amvl.balance, 0) ELSE 0
                                        END END END)/{4}, 0) AS amt
                                    {2}
                                FROM acc_particular acp
                                LEFT JOIN acc_particular_line acpl ON acpl.acc_particular_id = acp.id
                                LEFT JOIN acc_particular_line_details acpld ON acpld.acc_particular_line_id = acpl.id
                                LEFT JOIN account_move_line amvl ON amvl.account_id = acpld.account_id
                                WHERE amvl.parent_state='posted' AND acp.active = 'True'
                                AND acp.type = 'PL'
                                AND acp.id = {5}
                                GROUP BY acpl.name, acpl.code, acpl.notes, acpld.account_id, acpl.include_op_balance
                            ) main_tbl ON main_tbl.account_id = coa.id
                            GROUP BY main_tbl.notes, main_tbl.p_code, main_tbl.name, coa.code_store, coa.name, main_tbl.include_op
                            ORDER BY main_tbl.notes::TEXT, coa.name ASC
                        """.format(start_date, end_date, cmp_filter, cmp_select_filter, rate, profit_loss_id)
            self.env.cr.execute(data_pl_detail_sql)
            data_pl_detail_list = self.env.cr.dictfetchall()

        data = {
            'model': 'acc.particular.report.wizard',
            'form': self.read()[0],
            'csr': data_dict,
            'data_bl_detail_list': data_bl_detail_list,
            'data_pl_detail_list': data_pl_detail_list,
            'z_view_rule': z_view_rule,
            'currency': dict(self._fields['currency'].selection).get(self.currency),
            'rpt_title_name': rpt_title_name
        }

        return data

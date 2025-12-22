import datetime

from odoo import models, fields, api, _


class EmployeeReport(models.TransientModel):
    _name = 'employee.report'
    _description = "Employee Attendance Report"

    def _get_default_company(self):
        return self.env.company.id

    company_id = fields.Many2one('res.company', string='Company', default=_get_default_company)
    department_id = fields.Many2one('hr.department', string='Department',
                                    domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]")
    section_id = fields.Many2one('hr.section',
                                 string='Section',
                                 domain="['|', ('company_id', '=', company_id), ('company_id', '=', False), '|', ('department_id', '=', department_id), ('department_id', '=', False)]")
    district = fields.Many2one('res.country.state', string='District', domain=[('country_id.code', '=', 'BD')])
    job_status = fields.Selection([
        ("probation", "Probation"),
        ("permanent", "Permanent"),
        ("contructual", "Contructual"),
        ("hourly", "Hourly"),
        ("terminate", "Terminate"),
        ("resign", "Resign"),
        ("all", "ALL")
    ], default='all',
        string="Job Status", )
    designation_ids = fields.Many2many('hr.job', string='Designation')
    tag_ids = fields.Many2many('hr.employee.category', string='Tags')
    religion = fields.Selection(
        [("islam", "Islam"),
         ("hindu", "Hindu"),
         ("christian", "Christian"),
         ('others', 'Others'),
         ('all', 'All')], string='Religion',
        default='all'
    )
    blood_group = fields.Many2one('misl.bloodgroup', string='Blood Group')
    gender = fields.Selection(
        [("male", "Male"),
         ("female", "Female"),
         ('others', 'Others'),
         ('all', 'All')], string='Gender',
        default='all'
    )
    marital = fields.Selection([
        ('single', 'Single'),
        ('married', 'Married'),
        ('cohabitant', 'Legal Cohabitant'),
        ('widower', 'Widower'),
        ('divorced', 'Divorced'),
        ('all', 'All')
    ], string='Marital Status', default='all')

    salary_from = fields.Float(string='Salary From')
    salary_to = fields.Float(string='Salary To')

    def _build_contexts(self, data):
        company_id = data['form']['company_id'][0]
        query = """
        select he.id as eid,
               he.emp_id as emp_id,
               he.name as emp_name,
               hj.name as designation,
               he.first_contract_date as joining_date,
               he.birthday as birthday,
               hc.wage as salary,
               he.bank_name as bank_name,
               he.account_no as acc_no,
               he.bank_branch_name as branch_name,
               he.work_email as w_email,
               he.work_phone as w_phone,
               he.insurance_id as insurance
        from hr_employee he
        left join hr_job hj on hj.id = he.job_id
        left join hr_contract hc on hc.id = he.contract_id
        where he.active=True and he.company_id=%s
        """ % company_id

        if data['form'].get('department_id'):
            department_id = data['form']['department_id'][0]
            query += """AND he.department_id=%s""" % department_id

        if data['form'].get('section_id'):
            section_id = data['form']['section_id'][0]
            query += """AND he.section_id=%s""" % section_id

        if data['form'].get('district'):
            district = data['form']['district'][0]
            query += """AND he.state_id=%s""" % district

        if data['form'].get('job_status') and data['form'].get('job_status') != 'all':
            job_status = data['form']['job_status']
            query += """AND he.job_status=%s""" % ("'" + job_status + "'")

        if data['form'].get('religion') and data['form'].get('religion') != 'all':
            religion = data['form']['religion']
            query += """AND he.religion=%s""" % ("'" + religion + "'")

        if data['form'].get('blood_group'):
            blood_group = data['form']['blood_group'][0]
            query += """AND he.group=%s""" % blood_group

        if data['form'].get('gender') and data['form'].get('gender') != 'all':
            gender = data['form']['gender']
            query += """AND he.gender=%s""" % ("'" + gender + "'")

        if data['form'].get('marital') and data['form'].get('marital') != 'all':
            marital = data['form']['marital']
            query += """AND he.marital=%s""" % ("'" + marital + "'")

        if data['form'].get('salary_from') > 0 or data['form'].get('salary_to') > 0:
            query += """AND hc.wage >= %s AND hc.wage <= %s """ % (
            data['form'].get('salary_from'), data['form'].get('salary_to'))

        if data['form'].get('designation_ids') and len(data['form'].get('designation_ids')) > 0:
            designation_ids = data['form']['designation_ids']
            query += """AND he.job_id in %s""" % str(tuple(designation_ids))

        self.env.cr.execute(query)
        row_lines = self.env.cr.dictfetchall()
        sorted_lines = [r for r in row_lines if len(list(set(data['form'].get('tag_ids')).intersection(
            self.sudo().env['hr.employee'].browse(r['eid']).category_ids.ids))) > 0]

        return sorted_lines

    def preview_pdf(self):
        self.ensure_one()
        data = {}
        data['form'] = self.read()[0]
        rows = self._build_contexts(data)
        data['rows'] = rows
        company_info = {'name': self.company_id.name,
                        'logo': self.company_id.logo,
                        'address': self.company_id.partner_id.contact_address_complete,
                        'phone': self.company_id.phone,
                        'email': self.company_id.email,
                        'fax': self.company_id.fax}
        data['company_info'] = company_info
        data['footers'] = {
            'date_time': datetime.datetime.now(),
            'printed_by': self.env.user.name
        }

        return self.env.ref('misl_employee.employee_report_preview').report_action(self, data=data)




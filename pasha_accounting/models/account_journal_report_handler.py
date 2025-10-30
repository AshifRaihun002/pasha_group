# -*- coding: utf-8 -*-
from odoo import models
from odoo.tools import SQL


class JournalReportCustomHandler(models.AbstractModel):
    _inherit = "account.journal.report.handler"

    def _report_custom_engine_journal_report(self, expressions, options, date_scope, current_groupby, next_groupby, offset=0, limit=None, warnings=None):
        """Override to add audited field in the result"""
        
        # Get base dictionary structure with all subformulas when no groupby
        if not current_groupby:
            result = super()._report_custom_engine_journal_report(
                expressions, options, date_scope, current_groupby, next_groupby, offset, limit, warnings
            )
            # Add audited to the base dict
            result['audited'] = None
            return result

        # For grouped results, get parent result
        result = super()._report_custom_engine_journal_report(
            expressions, options, date_scope, current_groupby, next_groupby, offset, limit, warnings
        )
        
        # Add audited data to each line in the result
        # For journal and account groupings, we just set to None
        # The actual per-line audited status will be filled in the postprocessor
        if isinstance(result, list):
            for i, line_data in enumerate(result):
                if isinstance(line_data, tuple) and len(line_data) == 2:
                    grouping_key, result_dict = line_data
                    # Set to None, will be filled per move line in postprocessor
                    result_dict['audited'] = None
                    result[i] = (grouping_key, result_dict)
        
        return result

    def _generate_document_data_for_export(self, report, options, export_type='pdf'):
        """Override to include audited field in the query"""
        # Ensure that all the data is synchronized with the database before we read it
        self.env.flush_all()
        query = report._get_report_query(options, 'strict_range')
        account_alias = query.left_join(lhs_alias='account_move_line', lhs_column='account_id', rhs_table='account_account', rhs_column='id', link='account_id')
        account_code = self.env['account.account']._field_to_sql(account_alias, 'code', query)
        account_name = self.env['account.account']._field_to_sql(account_alias, 'name')

        # Modified query to include am.audited field
        query = SQL(
            """
            SELECT
                account_move_line.id AS move_line_id,
                account_move_line.name,
                account_move_line.date,
                account_move_line.invoice_date,
                account_move_line.amount_currency,
                account_move_line.tax_base_amount,
                account_move_line.currency_id AS move_line_currency,
                account_move_line.display_type AS display_type,
                am.id AS move_id,
                am.name AS move_name,
                am.journal_id,
                am.currency_id AS move_currency,
                am.amount_total_in_currency_signed AS amount_currency_total,
                am.currency_id != cp.currency_id AS is_multicurrency,
                am.audited AS audited,
                p.name AS partner_name,
                %(account_code)s AS account_code,
                %(account_name)s AS account_name,
                %(account_alias)s.account_type AS account_type,
                COALESCE(account_move_line.debit, 0) AS debit,
                COALESCE(account_move_line.credit, 0) AS credit,
                COALESCE(account_move_line.balance, 0) AS balance,
                %(j_name)s AS journal_name,
                j.code AS journal_code,
                j.type AS journal_type,
                cp.currency_id AS company_currency,
                CASE WHEN j.type = 'sale' THEN am.payment_reference WHEN j.type = 'purchase' THEN am.ref END AS reference,
                array_remove(array_agg(DISTINCT %(tax_name)s), NULL) AS taxes,
                array_remove(array_agg(DISTINCT %(tag_name)s), NULL) AS tax_grids
            FROM %(table)s
            JOIN account_move am ON am.id = account_move_line.move_id
            LEFT JOIN res_partner p ON p.id = account_move_line.partner_id
            JOIN account_journal j ON j.id = am.journal_id
            JOIN res_company cp ON cp.id = am.company_id
            LEFT JOIN account_move_line_account_tax_rel aml_at_rel ON aml_at_rel.account_move_line_id = account_move_line.id
            LEFT JOIN account_tax parent_tax ON parent_tax.id = aml_at_rel.account_tax_id and parent_tax.amount_type = 'group'
            LEFT JOIN account_tax_filiation_rel tax_filiation_rel ON tax_filiation_rel.parent_tax = parent_tax.id
            LEFT JOIN account_tax tax ON (tax.id = aml_at_rel.account_tax_id and tax.amount_type != 'group') or tax.id = tax_filiation_rel.child_tax
            LEFT JOIN account_account_tag_account_move_line_rel tag_rel ON tag_rel.account_move_line_id = account_move_line.id
            LEFT JOIN account_account_tag tag ON tag_rel.account_account_tag_id = tag.id
            LEFT JOIN res_currency journal_curr ON journal_curr.id = j.currency_id
            WHERE %(case_statement)s AND %(search_conditions)s
            GROUP BY "account_move_line".id, am.id, p.id, %(account_alias)s.id, j.id, cp.id, journal_curr.id, account_code, account_name
            ORDER BY
                CASE j.type
                    WHEN 'sale' THEN 1
                    WHEN 'purchase' THEN 2
                    WHEN 'general' THEN 3
                    WHEN 'bank' THEN 4
                    ELSE 5
                END,
                j.sequence,
                CASE WHEN am.name = '/' THEN 1 ELSE 0 END, am.date, am.name, am.id,
                CASE %(account_alias)s.account_type
                    WHEN 'liability_payable' THEN 1
                    WHEN 'asset_receivable' THEN 1
                    WHEN 'liability_credit_card' THEN 5
                    WHEN 'asset_cash' THEN 5
                    ELSE 2
                END,
                account_move_line.tax_line_id NULLS FIRST
            """,
            table=query.from_clause,
            case_statement=self._get_payment_lines_filter_case_statement(options),
            search_conditions=query.where_clause,
            account_code=account_code,
            account_name=account_name,
            account_alias=SQL.identifier(account_alias),
            j_name=self.env['account.journal']._field_to_sql('j', 'name'),
            tax_name=self.env['account.tax']._field_to_sql('tax', 'name'),
            tag_name=self.env['account.account.tag']._field_to_sql('tag', 'name')
        )

        self._cr.execute(query)
        result = {}

        # Grouping by journal_id then move_id
        for entry in self._cr.dictfetchall():
            result.setdefault(entry['journal_id'], {})
            result[entry['journal_id']].setdefault(entry['move_id'], [])
            result[entry['journal_id']][entry['move_id']].append(entry)

        journals_vals = []
        any_journal_group_has_taxes = False

        for journal_entry_dict in result.values():
            account_move_vals_list = list(journal_entry_dict.values())
            journal_vals = {
                'id': account_move_vals_list[0][0]['journal_id'],
                'name': account_move_vals_list[0][0]['journal_name'],
                'code': account_move_vals_list[0][0]['journal_code'],
                'type': account_move_vals_list[0][0]['journal_type']
            }

            if self._section_has_tax(options, journal_vals['id']):
                journal_vals['tax_summary'] = self._get_tax_summary_section(options, journal_vals)
                any_journal_group_has_taxes = True

            journal_vals['lines'] = self._get_export_lines_for_journal(report, options, export_type, journal_vals, account_move_vals_list)
            journal_vals['columns'] = self._get_columns_for_journal(journal_vals, export_type)
            journals_vals.append(journal_vals)

        return {
            'journals_vals': journals_vals,
            'global_tax_summary': self._get_tax_summary_section(options) if any_journal_group_has_taxes else False
        }

    def _get_columns_for_journal(self, journal, export_type='pdf'):
        """Override to add audited column"""
        columns = super()._get_columns_for_journal(journal, export_type)

        # Add audited column at the end
        columns.append({
            'name': 'Audited',
            'label': 'audited',
            'class': 'o_center_alignment'
        })

        return columns

    def _get_base_line(self, report, options, export_type, document, line_entry, line_index, even, has_taxes):
        """Override to add audited field to each line"""
        # Get the base line from parent
        line = super()._get_base_line(report, options, export_type, document, line_entry, line_index, even, has_taxes)

        # Add audited field - display "Audited" or "Not Audited" instead of True/False
        audited_value = line_entry.get('audited', False)
        line['audited'] = {
            'data': 'Audited' if audited_value else 'Not Audited',
            'class': 'o_bold ' if audited_value else 'o_muted '
        }

        return line

    def _custom_line_postprocessor(self, report, options, lines):
        """Override to add audited field value to lines for UI display"""
        lines = super()._custom_line_postprocessor(report, options, lines)

        date_from = options.get('date', {}).get('date_from')
        date_to = options.get('date', {}).get('date_to')

        # Add audited information to each line
        for line in lines:
            line_model, res_id = report._get_model_info_from_id(line.get('id', ''))

            # Find the audited column
            audited_col_index = None
            for idx, col in enumerate(line.get('columns', [])):
                if col.get('expression_label') == 'audited':
                    audited_col_index = idx
                    break

            if audited_col_index is None:
                continue

            if line_model == 'account.journal':
                # For journal-level lines, show count of audited moves
                journal_id = res_id

                query = """
                    SELECT 
                        COUNT(*) FILTER (WHERE am.audited = true) as audited_count,
                        COUNT(*) as total_count
                    FROM account_move am
                    WHERE am.journal_id = %s
                """
                params = [journal_id]

                if date_from and date_to:
                    query += " AND am.date >= %s AND am.date <= %s"
                    params.extend([date_from, date_to])

                self._cr.execute(query, params)
                result = self._cr.fetchone()

                if result:
                    audited_count, total_count = result
                    line['columns'][audited_col_index]['name'] = f'{audited_count}/{total_count} Audited'
                    line['columns'][audited_col_index]['no_format'] = audited_count

            elif line_model == 'account.account':
                # For account-level lines, show count for this journal+account combination
                res_ids_map = report._get_res_ids_from_line_id(line.get('id', ''), ['account.journal', 'account.account'])
                journal_id = res_ids_map.get('account.journal')
                account_id = res_ids_map.get('account.account')

                if journal_id and account_id:
                    query = """
                        SELECT 
                            COUNT(DISTINCT am.id) FILTER (WHERE am.audited = true) as audited_count,
                            COUNT(DISTINCT am.id) as total_count
                        FROM account_move am
                        JOIN account_move_line aml ON aml.move_id = am.id
                        WHERE am.journal_id = %s
                          AND aml.account_id = %s
                    """
                    params = [journal_id, account_id]

                    if date_from and date_to:
                        query += " AND am.date >= %s AND am.date <= %s"
                        params.extend([date_from, date_to])

                    self._cr.execute(query, params)
                    result = self._cr.fetchone()

                    if result:
                        audited_count, total_count = result
                        line['columns'][audited_col_index]['name'] = f'{audited_count}/{total_count} Audited'
                        line['columns'][audited_col_index]['no_format'] = audited_count

        return lines


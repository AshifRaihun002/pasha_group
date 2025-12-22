/** @odoo-module **/
import {registry} from "@web/core/registry";
import {useService} from "@web/core/utils/hooks";
import {Component, onMounted, useState, onWillUnmount} from "@odoo/owl";
import {loadJS} from "@web/core/assets";

const actionRegistry = registry.category("actions");

class LeaveDashboard extends Component {
    setup() {
        super.setup();
        this.orm = useService('orm');
        this.action = useService('action');

        this.state = useState({
            isLoading: true,
            sidebarCollapsed: false,

            // Filters
            employeeFilter: '',
            departmentFilter: '',
            leaveTypeFilter: '',
            stateFilter: '',
            dateFrom: '',
            dateTo: '',

            // Filter Options
            employees: [],
            departments: [],
            leaveTypes: [],
            states: [],

            // KPI Data
            kpiData: {
                draft: 0,
                confirm: 0,
                validated: 0,
                refused: 0,
                total_days: 0,
                pending_approval: 0,
                avg_duration: 0
            },

            // Chart Data
            leavesByState: {},
            leavesByType: {},
            leavesByMonth: {},
            leaveDaysByType: {},
            topEmployees: {},
            durationDistribution: {},
            leavesByDepartment: {},
        });

        this.charts = {};

        onMounted(async () => {
            try {
                await loadJS("https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.0/chart.umd.min.js");
                await this._fetchFilterOptions();
                await this.refreshDashboard();
            } finally {
                this.state.isLoading = false;
            }
        });

        onWillUnmount(() => {
            this._destroyAllCharts();
        });
    }

    async _fetchFilterOptions() {
        // Fetch employees
        const employees = await this.orm.searchRead(
            'hr.employee',
            [],
            ['id', 'name']
        );
        this.state.employees = employees;

        // Fetch departments
        const departments = await this.orm.searchRead(
            'hr.department',
            [],
            ['id', 'name']
        );
        this.state.departments = departments;

        // Fetch leave types
        const leaveTypes = await this.orm.searchRead(
            'hr.leave.type',
            [],
            ['id', 'name']
        );
        this.state.leaveTypes = leaveTypes;

        // State options
        this.state.states = [
            {id: 'draft', name: 'Draft'},
            {id: 'confirm', name: 'To Approve'},
            {id: 'refuse', name: 'Refused'},
            {id: 'validate', name: 'Approved'},
            {id: 'validate1', name: 'Second Approval'}
        ];
    }

    _buildDomain() {
        const domain = [];

        if (this.state.employeeFilter) {
            domain.push(['employee_id', '=', parseInt(this.state.employeeFilter)]);
        }
        if (this.state.departmentFilter) {
            domain.push(['employee_id.department_id', '=', parseInt(this.state.departmentFilter)]);
        }
        if (this.state.leaveTypeFilter) {
            domain.push(['holiday_status_id', '=', parseInt(this.state.leaveTypeFilter)]);
        }
        if (this.state.stateFilter) {
            domain.push(['state', '=', this.state.stateFilter]);
        }
        if (this.state.dateFrom) {
            domain.push(['request_date_from', '>=', this.state.dateFrom]);
        }
        if (this.state.dateTo) {
            domain.push(['request_date_to', '<=', this.state.dateTo]);
        }

        return domain;
    }

    async refreshDashboard() {
        this.state.isLoading = true;
        try {
            await this._fetchKPIData();
            await this._fetchChartData();
            this._renderAllCharts();
        } finally {
            this.state.isLoading = false;
        }
    }

    async _fetchKPIData() {
        const domain = this._buildDomain();

        const result = await this.orm.call(
            'hr.leave',
            'get_dashboard_kpi',
            [domain]
        );

        this.state.kpiData = result;
    }

    async _fetchChartData() {
        const domain = this._buildDomain();

        const chartData = await this.orm.call(
            'hr.leave',
            'get_dashboard_charts',
            [domain]
        );

        this.state.leavesByState = chartData.leaves_by_state;
        this.state.leavesByType = chartData.leaves_by_type;
        this.state.leavesByMonth = chartData.leaves_by_month;
        this.state.leaveDaysByType = chartData.leave_days_by_type;
        this.state.topEmployees = chartData.top_employees;
        this.state.durationDistribution = chartData.duration_distribution;
        this.state.leavesByDepartment = chartData.leaves_by_department;
    }

    _renderAllCharts() {
        this._destroyAllCharts();
        this._renderStateChart();
        this._renderTypeChart();
        this._renderMonthChart();
        this._renderDaysByTypeChart();
        this._renderEmployeeChart();
        this._renderDurationChart();
        this._renderDepartmentChart();
    }

    _renderStateChart() {
        const ctx = document.getElementById('stateChart');
        if (!ctx) return;

        const data = this.state.leavesByState;
        this.charts.stateChart = new Chart(ctx, {
            type: 'pie',
            data: {
                labels: data.labels || [],
                datasets: [{
                    data: data.values || [],
                    backgroundColor: [
                        '#6366f1', '#10b981', '#ef4444', '#f59e0b', '#8b5cf6'
                    ]
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom'
                    },
                    title: {
                        display: true,
                        text: 'Leaves by State'
                    }
                }
            }
        });
    }

    _renderTypeChart() {
        const ctx = document.getElementById('typeChart');
        if (!ctx) return;

        const data = this.state.leavesByType;
        this.charts.typeChart = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: data.labels || [],
                datasets: [{
                    data: data.values || [],
                    backgroundColor: ['#8b5cf6', '#ec4899', '#f59e0b', '#10b981', '#6366f1']
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom'
                    },
                    title: {
                        display: true,
                        text: 'Leaves by Type'
                    }
                }
            }
        });
    }

    _renderMonthChart() {
        const ctx = document.getElementById('monthChart');
        if (!ctx) return;

        const data = this.state.leavesByMonth;
        this.charts.monthChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: data.labels || [],
                datasets: [{
                    label: 'Leave Requests',
                    data: data.values || [],
                    borderColor: '#6366f1',
                    backgroundColor: 'rgba(99, 102, 241, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true,
                        text: 'Leave Trend (Monthly)'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    }

    _renderDaysByTypeChart() {
        const ctx = document.getElementById('daysByTypeChart');
        if (!ctx) return;

        const data = this.state.leaveDaysByType;
        this.charts.daysByTypeChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: data.labels || [],
                datasets: [{
                    label: 'Days',
                    data: data.values || [],
                    backgroundColor: '#10b981'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true,
                        text: 'Total Leave Days by Type'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    }

    _renderEmployeeChart() {
        const ctx = document.getElementById('employeeChart');
        if (!ctx) return;

        const data = this.state.topEmployees;
        this.charts.employeeChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: data.labels || [],
                datasets: [{
                    label: 'Days',
                    data: data.values || [],
                    backgroundColor: '#6366f1'
                }]
            },
            options: {
                indexAxis: 'y',
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true,
                        text: 'Top 10 Employees by Leave Days'
                    }
                },
                scales: {
                    x: {
                        beginAtZero: true
                    }
                }
            }
        });
    }

    _renderDurationChart() {
        const ctx = document.getElementById('durationChart');
        if (!ctx) return;

        const data = this.state.durationDistribution;
        this.charts.durationChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: data.labels || [],
                datasets: [{
                    label: 'Count',
                    data: data.values || [],
                    backgroundColor: '#f59e0b'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true,
                        text: 'Leave Duration Distribution'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    }

    _renderDepartmentChart() {
        const ctx = document.getElementById('departmentChart');
        if (!ctx) return;

        const data = this.state.leavesByDepartment;
        this.charts.departmentChart = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: data.labels || [],
                datasets: [{
                    data: data.values || [],
                    backgroundColor: ['#ec4899', '#8b5cf6', '#6366f1', '#10b981', '#f59e0b', '#ef4444']
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom'
                    },
                    title: {
                        display: true,
                        text: 'Leaves by Department'
                    }
                }
            }
        });
    }

    _destroyAllCharts() {
        Object.values(this.charts).forEach(chart => {
            if (chart) chart.destroy();
        });
        this.charts = {};
    }

    toggleSidebar() {
        this.state.sidebarCollapsed = !this.state.sidebarCollapsed;
    }

    async onEmployeeChange(event) {
        this.state.employeeFilter = event.target.value;
        await this.refreshDashboard();
    }

    async onDepartmentChange(event) {
        this.state.departmentFilter = event.target.value;
        await this.refreshDashboard();
    }

    async onLeaveTypeChange(event) {
        this.state.leaveTypeFilter = event.target.value;
        await this.refreshDashboard();
    }

    async onStateChange(event) {
        this.state.stateFilter = event.target.value;
        await this.refreshDashboard();
    }

    async onDateFromChange(event) {
        this.state.dateFrom = event.target.value;
        await this.refreshDashboard();
    }

    async onDateToChange(event) {
        this.state.dateTo = event.target.value;
        await this.refreshDashboard();
    }

    async clearFilters() {
        this.state.employeeFilter = '';
        this.state.departmentFilter = '';
        this.state.leaveTypeFilter = '';
        this.state.stateFilter = '';
        this.state.dateFrom = '';
        this.state.dateTo = '';
        await this.refreshDashboard();
    }

    openLeaveList(state) {
        const domain = this._buildDomain();
        if (state) {
            domain.push(['state', '=', state]);
        }

        this.action.doAction({
            type: 'ir.actions.act_window',
            res_model: 'hr.leave',
            views: [[false, 'list'], [false, 'form']],
            domain: domain,
            name: 'Leave Requests'
        });
    }
}

LeaveDashboard.template = "leave_dashboard.LeaveDashboard";
actionRegistry.add("leave_dashboard_tag", LeaveDashboard);
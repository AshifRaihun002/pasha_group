/** @odoo-module **/
import {registry} from "@web/core/registry";
import {useService} from "@web/core/utils/hooks";
import {Component, onMounted, useState, onWillUnmount} from "@odoo/owl";
import {loadJS} from "@web/core/assets";

const actionRegistry = registry.category("actions");

class TenderDashboard extends Component {
    setup() {
        super.setup();
        this.orm = useService('orm');
        this.action = useService('action');

        this.state = useState({
            isLoading: true,
            sidebarCollapsed: false,

            // Filters
            companyFilter: '',
            stateFilter: '',
            dateFrom: '',
            dateTo: '',

            // Filter Options
            companies: [],
            states: [],

            // KPI Data
            kpiData: {
                submitted: 0,
                won: 0,
                completed: 0,
                purchased: 0,
                draft: 0,
                cancelled: 0,
                totalValue: 0
            },

            // Chart Data
            tendersByState: {},
            selectionStatus: {},
            tendersByMonth: {},
            tenderOpeningStatus: {},
            tendersByType: {},
            topProducts: {},
            preparationStatus: {},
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
        // Fetch companies
        const companies = await this.orm.searchRead(
            'res.company',
            [],
            ['id', 'name']
        );
        this.state.companies = companies;

        // State options
        this.state.states = [
            {id: 'draft', name: 'Draft'},
            {id: 'confirmed', name: 'Confirmed'},
            {id: 'purchased', name: 'Purchased'},
            {id: 'submitted', name: 'Submitted'},
            {id: 'is_won', name: 'Won'},
            {id: 'completed', name: 'Completed'},
            {id: 'cancel', name: 'Cancelled'}
        ];
    }

    _buildDomain() {
        const domain = [];

        if (this.state.companyFilter) {
            domain.push(['company_id', '=', parseInt(this.state.companyFilter)]);
        }
        if (this.state.stateFilter) {
            domain.push(['state', '=', this.state.stateFilter]);
        }
        if (this.state.dateFrom) {
            domain.push(['create_date', '>=', this.state.dateFrom]);
        }
        if (this.state.dateTo) {
            domain.push(['create_date', '<=', this.state.dateTo]);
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
            'tender.floating',
            'get_dashboard_kpi',
            [domain]
        );

        this.state.kpiData = result;
    }

    async _fetchChartData() {
        const domain = this._buildDomain();

        const chartData = await this.orm.call(
            'tender.floating',
            'get_dashboard_charts',
            [domain]
        );

        this.state.tendersByState = chartData.tenders_by_state;
        this.state.selectionStatus = chartData.selection_status;
        this.state.tendersByMonth = chartData.tenders_by_month;
        this.state.tenderOpeningStatus = chartData.tender_opening_status;
        this.state.tendersByType = chartData.tenders_by_type;
        this.state.topProducts = chartData.top_products;
        this.state.preparationStatus = chartData.preparation_status;
    }

    _renderAllCharts() {
        this._destroyAllCharts();
        this._renderStateChart();
        this._renderSelectionChart();
        this._renderMonthChart();
        this._renderOpeningChart();
        this._renderTypeChart();
        this._renderProductChart();
        this._renderPreparationChart();
    }

    _renderStateChart() {
        const ctx = document.getElementById('stateChart');
        if (!ctx) return;

        const data = this.state.tendersByState;
        this.charts.stateChart = new Chart(ctx, {
            type: 'pie',
            data: {
                labels: data.labels || [],
                datasets: [{
                    data: data.values || [],
                    backgroundColor: [
                        '#6366f1', '#8b5cf6', '#ec4899',
                        '#10b981', '#f59e0b', '#ef4444'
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
                        text: 'Tenders by State'
                    }
                }
            }
        });
    }

    _renderSelectionChart() {
        const ctx = document.getElementById('selectionChart');
        if (!ctx) return;

        const data = this.state.selectionStatus;
        this.charts.selectionChart = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: data.labels || [],
                datasets: [{
                    data: data.values || [],
                    backgroundColor: ['#10b981', '#ef4444', '#9ca3af']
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
                        text: 'Selection Status'
                    }
                }
            }
        });
    }

    _renderMonthChart() {
        const ctx = document.getElementById('monthChart');
        if (!ctx) return;

        const data = this.state.tendersByMonth;
        this.charts.monthChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: data.labels || [],
                datasets: [{
                    label: 'Tenders',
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
                        text: 'Tender Trend (Monthly)'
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

    _renderOpeningChart() {
        const ctx = document.getElementById('openingChart');
        if (!ctx) return;

        const data = this.state.tenderOpeningStatus;
        this.charts.openingChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: data.labels || [],
                datasets: [{
                    label: 'Count',
                    data: data.values || [],
                    backgroundColor: ['#10b981', '#f59e0b']
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true,
                        text: 'Tender Opening Status'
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

    _renderTypeChart() {
        const ctx = document.getElementById('typeChart');
        if (!ctx) return;

        const data = this.state.tendersByType;
        this.charts.typeChart = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: data.labels || [],
                datasets: [{
                    data: data.values || [],
                    backgroundColor: ['#8b5cf6', '#ec4899', '#f59e0b', '#10b981']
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
                        text: 'Tenders by Type'
                    }
                }
            }
        });
    }

    _renderProductChart() {
        const ctx = document.getElementById('productChart');
        if (!ctx) return;

        const data = this.state.topProducts;
        this.charts.productChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: data.labels || [],
                datasets: [{
                    label: 'Quantity',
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
                        text: 'Top 10 Products'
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

    _renderPreparationChart() {
        const ctx = document.getElementById('preparationChart');
        if (!ctx) return;

        const data = this.state.preparationStatus;
        this.charts.preparationChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: data.labels || [],
                datasets: [{
                    label: 'Count',
                    data: data.values || [],
                    backgroundColor: ['#10b981', '#ef4444']
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true,
                        text: 'Tender Preparation Status'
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

    _destroyAllCharts() {
        Object.values(this.charts).forEach(chart => {
            if (chart) chart.destroy();
        });
        this.charts = {};
    }

    toggleSidebar() {
        this.state.sidebarCollapsed = !this.state.sidebarCollapsed;
    }

    async onCompanyChange(event) {
        this.state.companyFilter = event.target.value;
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
        this.state.companyFilter = '';
        this.state.stateFilter = '';
        this.state.dateFrom = '';
        this.state.dateTo = '';
        await this.refreshDashboard();
    }

    openTenderList(state) {
        const domain = this._buildDomain();
        if (state) {
            domain.push(['state', '=', state]);
        }

        this.action.doAction({
            type: 'ir.actions.act_window',
            res_model: 'tender.floating',
            views: [[false, 'list'], [false, 'form']],
            domain: domain,
            name: 'Tenders'
        });
    }
}

TenderDashboard.template = "tender_dashboard.TenderDashboard";
actionRegistry.add("tender_dashboard_tag", TenderDashboard);
/** @odoo-module **/
import {registry} from "@web/core/registry";
import {useService} from "@web/core/utils/hooks";
import {Component, onMounted, useState} from "@odoo/owl";
import {loadJS} from "@web/core/assets";

const actionRegistry = registry.category("actions");

class PurchaseDashboard extends Component {
    setup() {
        super.setup();
        this.orm = useService('orm');
        this.action = useService('action');

        this.state = useState({
            sidebarCollapsed: false,
            categoryFilter: '',
            supplierFilter: '',
            dateFrom: '',
            dateTo: '',
            topCountProducts: 5,
            topCountCategory: 5,
            topCountSupplier: 5,
            categories: [],
            suppliers: [],
            poStatusCounts: {
                pending: 0,
                approved: 0,
                cancelled: 0,
                sent: 0,
                total: 0
            },
            // Comparison Chart State
            comparisonPeriodType: 'month', // 'month', 'quarter', 'year', 'custom'
            comparisonPeriod1: '',
            comparisonPeriod2: '',
            comparisonCustom1From: '',
            comparisonCustom1To: '',
            comparisonCustom2From: '',
            comparisonCustom2To: '',
            comparisonMetricView: 'combined', // 'combined', 'amount', 'count'
            isLoading: true,
            isLoadingCharts: false,
            isLoadingComparison: false
        });

        this.productsChart = null;
        this.categoryChart = null;
        this.supplierChart = null;
        this.statusPieChart = null;
        this.comparisonChart = null;

        onMounted(async () => {
            try {
                this.state.isLoading = true;
                await loadJS("https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.0/chart.umd.min.js");
                await this._fetch_filter_options();
                await this.refreshAllCharts();
                this._setDefaultComparisonPeriods();
                await this._render_comparison_chart();
            } finally {
                this.state.isLoading = false;
            }
        });
    }

    _setDefaultComparisonPeriods() {
        const now = new Date();
        const currentMonth = now.getMonth() + 1;
        const currentYear = now.getFullYear();

        // Set default to current month vs last month
        this.state.comparisonPeriod1 = `${currentYear}-${String(currentMonth).padStart(2, '0')}`;

        const lastMonth = currentMonth === 1 ? 12 : currentMonth - 1;
        const lastMonthYear = currentMonth === 1 ? currentYear - 1 : currentYear;
        this.state.comparisonPeriod2 = `${lastMonthYear}-${String(lastMonth).padStart(2, '0')}`;
    }

    async _fetch_filter_options() {
        let filterOptions = await this.orm.call(
            "purchase.order.line",
            "get_purchase_filter_options",
            [], {}
        );
        this.state.categories = filterOptions.categories || [];
        this.state.suppliers = filterOptions.suppliers || [];
    }

    async refreshAllCharts() {
        try {
            this.state.isLoadingCharts = true;
            await this._fetch_po_status_counts();
            await this._render_status_pie_chart();
            await this._render_top_products_chart();
            await this._render_category_chart();
            await this._render_supplier_chart();
        } finally {
            this.state.isLoadingCharts = false;
        }
    }

    async _fetch_po_status_counts() {
        let data = await this.orm.call(
            "purchase.order.line",
            "get_po_status_counts",
            [], {
                category_filter: this.state.categoryFilter || false,
                supplier_filter: this.state.supplierFilter || false,
                date_from: this.state.dateFrom || false,
                date_to: this.state.dateTo || false
            }
        );
        this.state.poStatusCounts = data;
    }

    async _render_status_pie_chart() {
        let data = await this.orm.call(
            "purchase.order.line",
            "get_po_status_chart_data",
            [], {
                category_filter: this.state.categoryFilter || false,
                supplier_filter: this.state.supplierFilter || false,
                date_from: this.state.dateFrom || false,
                date_to: this.state.dateTo || false
            }
        );

        if (this.statusPieChart) {
            this.statusPieChart.destroy();
        }

        const ctx = document.getElementById('statusPieChart')?.getContext('2d');
        if (!ctx) return;

        this.statusPieChart = new Chart(ctx, {
            type: 'pie',
            data: {
                labels: data.labels,
                datasets: [{
                    data: data.counts,
                    backgroundColor: [
                        'rgba(255, 206, 86, 0.8)',
                        'rgba(54, 162, 235, 0.8)',
                        'rgba(255, 159, 64, 0.8)',
                        'rgba(75, 192, 192, 0.8)',
                        'rgba(153, 102, 255, 0.8)',
                        'rgba(255, 99, 132, 0.8)'
                    ],
                    borderColor: [
                        'rgba(255, 206, 86, 1)',
                        'rgba(54, 162, 235, 1)',
                        'rgba(255, 159, 64, 1)',
                        'rgba(75, 192, 192, 1)',
                        'rgba(153, 102, 255, 1)',
                        'rgba(255, 99, 132, 1)'
                    ],
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {padding: 12, font: {size: 10}}
                    },
                    title: {
                        display: true,
                        text: 'PO Status Distribution',
                        font: {size: 14, weight: 'bold'}
                    },
                    tooltip: {
                        callbacks: {
                            label: function (context) {
                                const label = context.label || '';
                                const value = context.parsed || 0;
                                const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                const percentage = total > 0 ? ((value / total) * 100).toFixed(1) : 0;
                                return `${label}: ${value} (${percentage}%)`;
                            }
                        }
                    }
                }
            }
        });
    }

    async _render_top_products_chart() {
        let data = await this.orm.call(
            "purchase.order.line",
            "get_top_products_by_amount",
            [
                parseInt(this.state.topCountProducts) || 5,
                this.state.categoryFilter || false,
                this.state.supplierFilter || false,
                this.state.dateFrom || false,
                this.state.dateTo || false
            ], {}
        );

        if (this.productsChart) {
            this.productsChart.destroy();
        }

        const ctx = document.getElementById('topProductsChart')?.getContext('2d');
        if (!ctx) return;

        this.productsChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: data.labels,
                datasets: [{
                    label: 'Total Amount Spent',
                    data: data.amounts,
                    backgroundColor: 'rgba(102, 126, 234, 0.8)',
                    borderColor: 'rgba(102, 126, 234, 1)',
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                indexAxis: 'y',
                plugins: {
                    legend: {display: false},
                    title: {
                        display: true,
                        text: `Top ${this.state.topCountProducts} Products by Spending`,
                        font: {size: 14, weight: 'bold'}
                    },
                    tooltip: {
                        callbacks: {
                            label: (context) => {
                                return 'Amount: Tk ' + context.parsed.x.toLocaleString('en-US', {
                                    minimumFractionDigits: 2,
                                    maximumFractionDigits: 2
                                });
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        beginAtZero: true,
                        title: {
                            display: true,
                            text: 'Total Amount (TK)',
                            font: {weight: 'bold', size: 11}
                        },
                        ticks: {
                            callback: (value) => {
                                return 'Tk ' + value.toLocaleString();
                            }
                        }
                    },
                    y: {
                        title: {
                            display: true,
                            text: 'Products',
                            font: {weight: 'bold', size: 11}
                        }
                    }
                }
            }
        });
    }

    async _render_category_chart() {
        let data = await this.orm.call(
            "purchase.order.line",
            "get_top_products_by_category",
            [
                parseInt(this.state.topCountCategory) || 5,
                this.state.categoryFilter || false,
                this.state.supplierFilter || false,
                this.state.dateFrom || false,
                this.state.dateTo || false
            ], {}
        );

        if (this.categoryChart) {
            this.categoryChart.destroy();
        }

        const ctx = document.getElementById('categoryChart')?.getContext('2d');
        if (!ctx) return;

        this.categoryChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: data.labels,
                datasets: [{
                    label: 'Total Amount by Category',
                    data: data.amounts,
                    backgroundColor: [
                        'rgba(75, 192, 192, 0.8)',
                        'rgba(153, 102, 255, 0.8)',
                        'rgba(255, 159, 64, 0.8)',
                        'rgba(54, 162, 235, 0.8)',
                        'rgba(255, 99, 132, 0.8)',
                        'rgba(255, 206, 86, 0.8)',
                        'rgba(199, 199, 199, 0.8)',
                        'rgba(83, 102, 255, 0.8)',
                        'rgba(255, 99, 255, 0.8)',
                        'rgba(99, 255, 132, 0.8)'
                    ],
                    borderColor: [
                        'rgba(75, 192, 192, 1)',
                        'rgba(153, 102, 255, 1)',
                        'rgba(255, 159, 64, 1)',
                        'rgba(54, 162, 235, 1)',
                        'rgba(255, 99, 132, 1)',
                        'rgba(255, 206, 86, 1)',
                        'rgba(199, 199, 199, 1)',
                        'rgba(83, 102, 255, 1)',
                        'rgba(255, 99, 255, 1)',
                        'rgba(99, 255, 132, 1)'
                    ],
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {display: false},
                    title: {
                        display: true,
                        text: `Top ${this.state.topCountCategory} Product Categories`,
                        font: {size: 14, weight: 'bold'}
                    },
                    tooltip: {
                        callbacks: {
                            label: (context) => {
                                return 'Total Spent: Tk ' + context.parsed.y.toLocaleString('en-US', {
                                    minimumFractionDigits: 2,
                                    maximumFractionDigits: 2
                                });
                            }
                        }
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        title: {
                            display: true,
                            text: 'Total Amount (TK)',
                            font: {weight: 'bold', size: 11}
                        },
                        ticks: {
                            callback: (value) => {
                                return 'Tk ' + value.toLocaleString();
                            }
                        }
                    },
                    x: {
                        title: {
                            display: true,
                            text: 'Categories',
                            font: {weight: 'bold', size: 11}
                        },
                        ticks: {
                            maxRotation: 45,
                            minRotation: 45
                        }
                    }
                }
            }
        });
    }

    async _render_supplier_chart() {
        let data = await this.orm.call(
            "purchase.order.line",
            "get_top_products_by_supplier",
            [
                parseInt(this.state.topCountSupplier) || 5,
                this.state.categoryFilter || false,
                this.state.supplierFilter || false,
                this.state.dateFrom || false,
                this.state.dateTo || false
            ], {}
        );

        if (this.supplierChart) {
            this.supplierChart.destroy();
        }

        const ctx = document.getElementById('supplierChart')?.getContext('2d');
        if (!ctx) return;

        this.supplierChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: data.labels,
                datasets: [{
                    label: 'Total Amount by Supplier',
                    data: data.amounts,
                    backgroundColor: [
                        'rgba(54, 162, 235, 0.8)',
                        'rgba(255, 206, 86, 0.8)',
                        'rgba(255, 99, 132, 0.8)',
                        'rgba(75, 192, 192, 0.8)',
                        'rgba(153, 102, 255, 0.8)',
                        'rgba(255, 159, 64, 0.8)',
                        'rgba(199, 199, 199, 0.8)',
                        'rgba(83, 102, 255, 0.8)',
                        'rgba(255, 99, 255, 0.8)',
                        'rgba(99, 255, 132, 0.8)'
                    ],
                    borderColor: [
                        'rgba(54, 162, 235, 1)',
                        'rgba(255, 206, 86, 1)',
                        'rgba(255, 99, 132, 1)',
                        'rgba(75, 192, 192, 1)',
                        'rgba(153, 102, 255, 1)',
                        'rgba(255, 159, 64, 1)',
                        'rgba(199, 199, 199, 1)',
                        'rgba(83, 102, 255, 1)',
                        'rgba(255, 99, 255, 1)',
                        'rgba(99, 255, 132, 1)'
                    ],
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {display: false},
                    title: {
                        display: true,
                        text: `Top ${this.state.topCountSupplier} Suppliers`,
                        font: {size: 14, weight: 'bold'}
                    },
                    tooltip: {
                        callbacks: {
                            label: (context) => {
                                return 'Total Spent: Tk ' + context.parsed.y.toLocaleString('en-US', {
                                    minimumFractionDigits: 2,
                                    maximumFractionDigits: 2
                                });
                            }
                        }
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        title: {
                            display: true,
                            text: 'Total Amount (TK)',
                            font: {weight: 'bold', size: 11}
                        },
                        ticks: {
                            callback: (value) => {
                                return 'Tk ' + value.toLocaleString();
                            }
                        }
                    },
                    x: {
                        title: {
                            display: true,
                            text: 'Suppliers',
                            font: {weight: 'bold', size: 11}
                        },
                        ticks: {
                            maxRotation: 45,
                            minRotation: 45
                        }
                    }
                }
            }
        });
    }

    // NEW: Render Comparison Chart
    async _render_comparison_chart() {
        try {
            this.state.isLoadingComparison = true;

            const data = await this.orm.call(
                "purchase.order.line",
                "get_period_comparison_data",
                [],
                {
                    period_type: this.state.comparisonPeriodType,
                    period1: this.state.comparisonPeriod1,
                    period2: this.state.comparisonPeriod2
                }
            );

            if (this.comparisonChart) {
                this.comparisonChart.destroy();
            }

            const ctx = document.getElementById("comparisonChart")?.getContext("2d");
            if (!ctx) return;

            const metricView = this.state.comparisonMetricView;

            const period1_label = data.period1_label || "";
            const period2_label = data.period2_label || "";

            // Keep original data values for correct tooltip display
            const p1_amount = data.period1_amount || 0;
            const p2_amount = data.period2_amount || 0;

            const p1_count = data.period1_count || 0;
            const p2_count = data.period2_count || 0;

            let datasets = [];
            let yAxes = {};

            const COLORS = {
                p1_amount: "rgba(102, 126, 234, 0.9)",
                p2_amount: "rgba(245, 87, 108, 0.9)",
                p1_count: "rgba(56, 249, 215, 0.9)",
                p2_count: "rgba(254, 225, 64, 0.9)"
            };

            // Define minimal amount for visual display (e.g., 0.01 TK)
            const MINIMAL_AMOUNT = 0.01;

            let barCfg = (metricView === "combined")
                ? {barPercentage: 0.5, categoryPercentage: 0.6}
                : {barPercentage: 0.4, categoryPercentage: 0.5};

            // ---------------------------------------------------------------
            // 1. Combined View (Amount + Count) - UPDATED
            // ---------------------------------------------------------------
            if (metricView === "combined") {
                // Apply minimal amount for display if the actual amount is 0 or less than MINIMAL_AMOUNT
                const display_p1_amount = (p1_amount > MINIMAL_AMOUNT) ? p1_amount : MINIMAL_AMOUNT;
                const display_p2_amount = (p2_amount > MINIMAL_AMOUNT) ? p2_amount : MINIMAL_AMOUNT;

                datasets = [
                    {
                        label: `${period1_label} - Amount`,
                        data: [display_p1_amount, null], // Use displayed value
                        backgroundColor: COLORS.p1_amount,
                        yAxisID: "y-amount",
                        ...barCfg
                    },
                    {
                        label: `${period2_label} - Amount`,
                        data: [display_p2_amount, null], // Use displayed value
                        backgroundColor: COLORS.p2_amount,
                        yAxisID: "y-amount",
                        ...barCfg
                    },
                    {
                        label: `${period1_label} - Count`,
                        data: [null, p1_count],
                        backgroundColor: COLORS.p1_count,
                        yAxisID: "y-count",
                        ...barCfg
                    },
                    {
                        label: `${period2_label} - Count`,
                        data: [null, p2_count],
                        backgroundColor: COLORS.p2_count,
                        yAxisID: "y-count",
                        ...barCfg
                    }
                ];

                yAxes = {
                    "y-amount": {
                        type: "linear",
                        position: "left",
                        beginAtZero: true,
                        title: {display: true, text: "Total Amount (TK)"},
                        ticks: {callback: v => "Tk " + v.toLocaleString()},
                    },
                    "y-count": {
                        type: "linear",
                        position: "right",
                        beginAtZero: true,
                        title: {display: true, text: "PO Count"},
                        grid: {drawOnChartArea: false}
                    }
                };
            }

                // ---------------------------------------------------------------
                // 2. Amount Only - UPDATED
            // ---------------------------------------------------------------
            else if (metricView === "amount") {
                // Apply minimal amount for display
                const display_p1_amount = (p1_amount > MINIMAL_AMOUNT) ? p1_amount : MINIMAL_AMOUNT;
                const display_p2_amount = (p2_amount > MINIMAL_AMOUNT) ? p2_amount : MINIMAL_AMOUNT;

                datasets = [
                    {
                        label: period1_label,
                        data: [display_p1_amount], // Use displayed value
                        backgroundColor: COLORS.p1_amount,
                        ...barCfg
                    },
                    {
                        label: period2_label,
                        data: [display_p2_amount], // Use displayed value
                        backgroundColor: COLORS.p2_amount,
                        ...barCfg
                    }
                ];

                yAxes = {
                    y: {
                        beginAtZero: true,
                        title: {display: true, text: "Total Amount (TK)"},
                        ticks: {callback: v => "Tk " + v.toLocaleString()}
                    }
                };
            }

                // ---------------------------------------------------------------
                // 3. Count Only (No change needed)
            // ---------------------------------------------------------------
            else {
                datasets = [
                    {
                        label: period1_label,
                        data: [p1_count],
                        backgroundColor: COLORS.p1_count,
                        ...barCfg
                    },
                    {
                        label: period2_label,
                        data: [p2_count],
                        backgroundColor: COLORS.p2_count,
                        ...barCfg
                    }
                ];

                yAxes = {
                    y: {
                        beginAtZero: true,
                        title: {display: true, text: "Number of Purchase Orders"}
                    }
                };
            }

            // ---------------------------------------------------------------
            // FINAL CHART BUILD - Tooltip adjusted to show actual amount
            // ---------------------------------------------------------------
            this.comparisonChart = new Chart(ctx, {
                type: "bar",
                data: {
                    labels: (metricView === "combined")
                        ? ["Amount", "PO Count"]
                        : ["Comparison"],
                    datasets
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {display: true, position: "bottom"},
                        title: {
                            display: true,
                            text: `Period Comparison: ${period1_label} vs ${period2_label}`
                        },
                        tooltip: {
                            callbacks: {
                                label: function (ctx) {
                                    const lbl = ctx.dataset.label;
                                    // Chart value (may be 0.01 if original value was 0 or very small)
                                    const chart_val = ctx.parsed.y;

                                    let actual_val = chart_val;

                                    // Check if we are displaying an amount metric (Combined or Amount-only view)
                                    if (lbl.includes("Amount") || metricView === "amount") {

                                        // If the displayed value is the minimal amount, use the original period amount
                                        if (chart_val === MINIMAL_AMOUNT) {
                                            if (ctx.datasetIndex === 0) { // First dataset is Period 1
                                                actual_val = p1_amount;
                                            } else if (ctx.datasetIndex === 1) { // Second dataset is Period 2
                                                actual_val = p2_amount;
                                            }
                                        }

                                        // Return the formatted amount string
                                        return `${lbl}: Tk ${actual_val.toLocaleString()}`;
                                    }

                                    // For Count, chart_val is always the actual value
                                    return `${lbl}: ${chart_val} POs`;
                                }
                            }
                        }
                    },
                    scales: {
                        x: {title: {display: true, text: "Metrics"}},
                        ...yAxes
                    }
                }
            });
        } finally {
            this.state.isLoadingComparison = false;
        }
    }


    // Event Handlers for Comparison Chart
    async onComparisonPeriodTypeChange(event) {
        this.state.comparisonPeriodType = event.target.value;
        this.state.comparisonPeriod1 = '';
        this.state.comparisonPeriod2 = '';
        if (event.target.value !== 'custom') {
            this.state.comparisonCustom1From = '';
            this.state.comparisonCustom1To = '';
            this.state.comparisonCustom2From = '';
            this.state.comparisonCustom2To = '';
        }
    }

    async onComparisonPeriod1Change(event) {
        this.state.comparisonPeriod1 = event.target.value;
        if (this.state.comparisonPeriod2) {
            await this._render_comparison_chart();
        }
    }

    async onComparisonPeriod2Change(event) {
        this.state.comparisonPeriod2 = event.target.value;
        if (this.state.comparisonPeriod1) {
            await this._render_comparison_chart();
        }
    }

    async onComparisonCustom1FromChange(event) {
        this.state.comparisonCustom1From = event.target.value;
    }

    async onComparisonCustom1ToChange(event) {
        this.state.comparisonCustom1To = event.target.value;
    }

    async onComparisonCustom2FromChange(event) {
        this.state.comparisonCustom2From = event.target.value;
    }

    async onComparisonCustom2ToChange(event) {
        this.state.comparisonCustom2To = event.target.value;
    }

    async onApplyComparisonFilters() {
        await this._render_comparison_chart();
    }

    async onComparisonMetricViewChange(event) {
        this.state.comparisonMetricView = event.target.value;
        await this._render_comparison_chart();
    }

    // Existing Methods
    async onStatusCardClick(statusType) {
        const action = await this.orm.call(
            "purchase.order.line",
            "open_purchase_orders_by_status",
            [statusType],
            {}
        );
        this.action.doAction(action);
    }

    onToggleSidebar() {
        this.state.sidebarCollapsed = !this.state.sidebarCollapsed;
    }

    async onClearFilters() {
        this.state.categoryFilter = '';
        this.state.supplierFilter = '';
        this.state.dateFrom = '';
        this.state.dateTo = '';
        await this.refreshAllCharts();
    }

    async onCategoryFilterChange(event) {
        this.state.categoryFilter = event.target.value;
        await this.refreshAllCharts();
    }

    async onSupplierFilterChange(event) {
        this.state.supplierFilter = event.target.value;
        await this.refreshAllCharts();
    }

    async onDateFromChange(event) {
        this.state.dateFrom = event.target.value;
        await this.refreshAllCharts();
    }

    async onDateToChange(event) {
        this.state.dateTo = event.target.value;
        await this.refreshAllCharts();
    }

    async onTopCountProductsChange(event) {
        this.state.topCountProducts = event.target.value;
        await this._render_top_products_chart();
    }

    async onTopCountCategoryChange(event) {
        this.state.topCountCategory = event.target.value;
        await this._render_category_chart();
    }

    async onTopCountSupplierChange(event) {
        this.state.topCountSupplier = event.target.value;
        await this._render_supplier_chart();
    }
}

PurchaseDashboard.template = "purchase_dashboard.PurchaseDashboard";
actionRegistry.add("purchase_dashboard_tag", PurchaseDashboard);
/** @odoo-module **/

import { Component, onMounted, useState } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { jsonrpc } from "@web/core/network/rpc";

export class LeavePieChart extends Component {
    setup() {
        this.state = useState({ labels: [], values: [] });
        this.orm = useService("orm");

        onMounted(async () => {
            try {
                console.log("Fetching leave pie chart data...");
                const response = await jsonrpc("/leave/pie_chart_data", {});

                if (response.success && response.data) {
                    this.state.labels = response.data.labels || [];
                    this.state.values = response.data.values || [];
                    this.renderChart();
                } else {
                    console.error("Invalid response format:", response);
                }
            } catch (error) {
                console.error("Error fetching leave pie chart data:", error);
            }
        });
    }

    renderChart() {
    debugger;
    console.log('.........................this pie chart js file..............................................!');
        const ctx = this.el.querySelector("#leavePieChart");

        if (!ctx || !this.state.labels.length) {
            console.warn("Chart canvas not found or empty data");
            return;
        }

        if (typeof Chart === "undefined") {
            console.error("Chart.js is not loaded.");
            return;
        }

        new Chart(ctx, {
            type: "pie",
            data: {
                labels: this.state.labels,
                datasets: [{
                    data: this.state.values,
                    backgroundColor: ["#FF6384", "#36A2EB", "#FFCE56", "#4CAF50", "#9C27B0"],
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                    }
                }
            }
        });
    }
}

LeavePieChart.template = "leave_portal_management.LeavePieChart";

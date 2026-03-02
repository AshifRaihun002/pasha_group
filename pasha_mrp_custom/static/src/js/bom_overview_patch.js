/** @odoo-module **/
// static/src/js/bom_overview_table_patch.js

import { BomOverviewTable } from '@mrp/js/bom_overview_table/bom_overview_table';
import { BomOverviewLine } from '@mrp/js/bom_overview_line/bom_overview_line';
import { BomOverviewComponentsBlock } from '@mrp/js/bom_overview_components_block/bom_overview_components_block';
import { patch } from '@web/core/utils/patch';
import { formatMonetary } from "@web/views/fields/formatters";

// Patch the main BomOverviewTable component
patch(BomOverviewTable.prototype, 'mrp_recent_price.BomOverviewTable', {
    setup() {
        this._super();
        // Add formatter for recent price
        this.formatRecentPrice = (val) => {
            if (this.data && this.data.recent_price_currency_id) {
                return formatMonetary(val, { currencyId: this.data.recent_price_currency_id });
            }
            return formatMonetary(val, { currencyId: this.data.currency_id });
        };
    },

    // Add recent_price to showOptions
    get showOptions() {
        const options = this._super();
        return {
            ...options,
            recent_price: this.props.showOptions.recent_price !== undefined ?
                         this.props.showOptions.recent_price : true,
        };
    },

    // Getter for showing recent price column
    get showRecentPrice() {
        return this.showOptions.recent_price && this.showCosts;
    },

    // Override the data getter to ensure recent price data is present
    get data() {
        const data = this._super();
        if (data && !data.hasOwnProperty('recent_price_cost_per_unit')) {
            data.recent_price_cost_per_unit = data.recent_price || 0;
        }
        return data;
    },
});

// Patch the BomOverviewLine component
patch(BomOverviewLine.prototype, 'mrp_recent_price.BomOverviewLine', {
    // Add getter for showing recent price
    get showRecentPrice() {
        return this.props.showOptions.recent_price && this.props.showOptions.costs;
    },

    // Format recent price for the line
    get lineRecentPrice() {
        return this.formatMonetary(this.lineData.prod_recent_price || this.lineData.recent_price || 0);
    },
});

// Patch the BomOverviewComponentsBlock component
patch(BomOverviewComponentsBlock.prototype, 'mrp_recent_price.BomOverviewComponentsBlock', {
    // Add getter for showing recent price
    get showRecentPrice() {
        return this.props.showOptions.recent_price && this.props.showOptions.costs;
    },

    // Format recent price for a component
    getComponentRecentPrice(component) {
        return this.formatMonetary(component.prod_recent_price || component.recent_price || 0);
    },
});
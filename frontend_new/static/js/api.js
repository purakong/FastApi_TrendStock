// API communication module
const API_BASE_URL = '/api/v1';

const api = {
    /**
     * Get stocks list by country
     */
    async getStocksList(country) {
        const response = await fetch(`${API_BASE_URL}/list/${country}`);
        if (!response.ok) {
            throw new Error(`Failed to fetch stocks list: ${response.statusText}`);
        }
        return await response.json();
    },

    /**
     * Get stock chart data with indicators
     */
    async getStockData(country, symbol, period = '1y', interval = '1d', indicators = null) {
        const response = await fetch(
            `${API_BASE_URL}/data/${country}/${symbol}?period=${period}&interval=${interval}`,
            {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(indicators || {})
            }
        );
        
        if (!response.ok) {
            throw new Error(`Failed to fetch stock data: ${response.statusText}`);
        }
        return await response.json();
    },

    /**
     * Refresh data for a country
     */
    async refreshData(country, force = false) {
        const response = await fetch(`${API_BASE_URL}/refresh/${country}?force=${force}`, {
            method: 'POST'
        });
        
        if (!response.ok) {
            throw new Error(`Failed to refresh data: ${response.statusText}`);
        }
        return await response.json();
    },

    /**
     * Apply filters to stocks
     */
    async filterStocks(country, filterOptions) {
        const response = await fetch(`${API_BASE_URL}/filter/${country}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(filterOptions)
        });
        
        if (!response.ok) {
            throw new Error(`Failed to filter stocks: ${response.statusText}`);
        }
        return await response.json();
    },

    /**
     * Get watchlists
     */
    async getWatchlists() {
        const response = await fetch(`${API_BASE_URL}/watchlists`);
        if (!response.ok) {
            throw new Error(`Failed to fetch watchlists: ${response.statusText}`);
        }
        return await response.json();
    },

    /**
     * Create watchlist
     */
    async createWatchlist(name, symbols = []) {
        const response = await fetch(`${API_BASE_URL}/watchlists`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ name, symbols })
        });
        
        if (!response.ok) {
            throw new Error(`Failed to create watchlist: ${response.statusText}`);
        }
        return await response.json();
    },

    /**
     * Add symbol to watchlist
     */
    async addToWatchlist(watchlistName, symbol) {
        const response = await fetch(`${API_BASE_URL}/watchlists/${watchlistName}/add`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ symbol })
        });
        
        if (!response.ok) {
            throw new Error(`Failed to add to watchlist: ${response.statusText}`);
        }
        return await response.json();
    }
};

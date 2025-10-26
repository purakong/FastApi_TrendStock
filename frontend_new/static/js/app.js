// Main application logic

let currentCountry = 'usa';
let currentSymbol = null;
let currentPeriod = '1y';
let stockList = [];
let watchlists = {};

// Indicator settings (기존 simple_chart_viewer.py와 동일)
let indicatorSettings = {
    show_vwma: false,
    vwma_periods: [50, 150, 200],
    show_sma: false,
    sma_periods: [50, 150, 200],
    show_supertrend: false,
    supertrend_period: 14,
    supertrend_multiplier: 3.0,
    show_squeeze: false,
    bb_period: 20,
    bb_multiplier: 2.0,
    kc_period: 20,
    kc_multiplier: 1.5,
    show_new_high: false,
    new_high_periods: [20, 60, 120]
};

// Filter settings
let filterSettings = {
    check_new_high: false,
    new_high_period: 20,
    check_52week_high: false,
    week_52_threshold: 25,
    check_volume_spike: false,
    volume_multiplier: 1.5,
    check_vwma_sorted: false,
    check_sma_sorted: false
};

// Initialize application
async function initApp() {
    console.log('🚀 Initializing Fast TrendStock...');
    
    setupEventListeners();
    await loadStockList(currentCountry);
    await loadWatchlists();
    
    console.log('✅ Application ready!');
}

// Setup all event listeners
function setupEventListeners() {
    // Country selector
    const countrySelect = document.getElementById('countrySelect');
    if (countrySelect) {
        countrySelect.addEventListener('change', async (e) => {
            currentCountry = e.target.value;
            await loadStockList(currentCountry);
        });
    }
    
    // Period selector
    const periodSelect = document.getElementById('periodSelect');
    if (periodSelect) {
        periodSelect.addEventListener('change', async (e) => {
            currentPeriod = e.target.value;
            if (currentSymbol) {
                await loadStockData(currentSymbol);
            }
        });
    }
    
    // Stock search
    const searchInput = document.getElementById('stockSearch');
    if (searchInput) {
        searchInput.addEventListener('input', (e) => {
            filterStockList(e.target.value);
        });
    }
    
    // Refresh button
    const refreshBtn = document.getElementById('refreshBtn');
    if (refreshBtn) {
        refreshBtn.addEventListener('click', async () => {
            await refreshData();
        });
    }
    
    // Apply filters button
    const applyFiltersBtn = document.getElementById('applyFiltersBtn');
    if (applyFiltersBtn) {
        applyFiltersBtn.addEventListener('click', async () => {
            await applyFilters();
        });
    }
    
    // Clear filters button
    const clearFiltersBtn = document.getElementById('clearFiltersBtn');
    if (clearFiltersBtn) {
        clearFiltersBtn.addEventListener('click', async () => {
            clearAllFilters();
            await loadStockList(currentCountry);
        });
    }
    
    setupIndicatorListeners();
    setupFilterListeners();
}

// Setup indicator checkbox listeners
function setupIndicatorListeners() {
    const indicators = [
        { id: 'showVWMA', key: 'show_vwma' },
        { id: 'showSMA', key: 'show_sma' },
        { id: 'showSupertrend', key: 'show_supertrend' },
        { id: 'showSqueeze', key: 'show_squeeze' },
        { id: 'showNewHigh', key: 'show_new_high' }
    ];
    
    indicators.forEach(({ id, key }) => {
        const checkbox = document.getElementById(id);
        if (checkbox) {
            checkbox.addEventListener('change', async (e) => {
                indicatorSettings[key] = e.target.checked;
                if (currentSymbol) {
                    await loadStockData(currentSymbol);
                }
            });
        }
    });
}

// Setup filter checkbox listeners
function setupFilterListeners() {
    const filters = [
        { id: 'filterNewHigh', key: 'check_new_high' },
        { id: 'filter52WeekHigh', key: 'check_52week_high' },
        { id: 'filterVolumeSpike', key: 'check_volume_spike' },
        { id: 'filterVWMASorted', key: 'check_vwma_sorted' },
        { id: 'filterSMASorted', key: 'check_sma_sorted' }
    ];
    
    filters.forEach(({ id, key }) => {
        const checkbox = document.getElementById(id);
        if (checkbox) {
            checkbox.addEventListener('change', (e) => {
                filterSettings[key] = e.target.checked;
            });
        }
    });
}

// Load stock list
async function loadStockList(country) {
    try {
        showLoading(true, `Loading ${country.toUpperCase()} stocks...`);
        
        const data = await api.getStocksList(country);
        stockList = data.stocks || [];
        
        renderStockList(stockList);
        showSuccess(`Loaded ${stockList.length} stocks`);
        showLoading(false);
    } catch (error) {
        console.error('Error loading stock list:', error);
        showError('Failed to load stock list: ' + error.message);
        showLoading(false);
    }
}

// Filter stock list by search term
function filterStockList(searchTerm) {
    const filteredStocks = stockList.filter(stock => {
        const symbol = stock.symbol.toLowerCase();
        const name = stock.name ? stock.name.toLowerCase() : '';
        const term = searchTerm.toLowerCase();
        return symbol.includes(term) || name.includes(term);
    });
    
    renderStockList(filteredStocks);
}

// Render stock list in sidebar
function renderStockList(stocks) {
    const container = document.getElementById('stockList');
    if (!container) return;
    
    container.innerHTML = '';
    
    if (stocks.length === 0) {
        container.innerHTML = '<div class="no-stocks">No stocks found</div>';
        return;
    }
    
    stocks.forEach(stock => {
        const item = document.createElement('div');
        item.className = 'stock-item';
        if (currentSymbol === stock.symbol) {
            item.classList.add('active');
        }
        
        item.innerHTML = `
            <div class="stock-symbol">${stock.symbol}</div>
            <div class="stock-name">${stock.name || ''}</div>
        `;
        
        item.addEventListener('click', () => selectStock(stock.symbol));
        container.appendChild(item);
    });
}

// Select a stock
async function selectStock(symbol) {
    currentSymbol = symbol;
    await loadStockData(symbol);
    renderStockList(stockList);
}

// Load stock chart data
async function loadStockData(symbol) {
    try {
        showLoading(true, `Loading ${symbol} data...`);
        
        const data = await api.getStockData(
            currentCountry,
            symbol,
            currentPeriod,
            '1d',
            indicatorSettings
        );
        
        if (data && data.data) {
            updateStockHeader(data.symbol, data.name);
            renderChart(data);
            showSuccess(`Loaded ${data.metadata.total_rows} data points for ${symbol}`);
        }
        
        showLoading(false);
    } catch (error) {
        console.error('Error loading stock data:', error);
        showError('Failed to load stock data: ' + error.message);
        showLoading(false);
    }
}

// Update stock header
function updateStockHeader(symbol, name) {
    const symbolEl = document.getElementById('currentSymbol');
    const nameEl = document.getElementById('currentName');
    
    if (symbolEl) symbolEl.textContent = symbol;
    if (nameEl) nameEl.textContent = name || symbol;
}

// Refresh data
async function refreshData() {
    try {
        showLoading(true, 'Refreshing data from source...');
        
        const result = await api.refreshData(currentCountry, true);
        
        if (result.success) {
            showSuccess(`Refreshed ${result.count} stocks`);
            await loadStockList(currentCountry);
            if (currentSymbol) {
                await loadStockData(currentSymbol);
            }
        }
        
        showLoading(false);
    } catch (error) {
        console.error('Error refreshing data:', error);
        showError('Failed to refresh data: ' + error.message);
        showLoading(false);
    }
}

// Apply filters
async function applyFilters() {
    try {
        // Check if any filter is enabled
        const hasActiveFilter = Object.values(filterSettings).some(v => v === true);
        
        if (!hasActiveFilter) {
            showError('Please select at least one filter');
            return;
        }
        
        showLoading(true, 'Applying filters...');
        
        const result = await api.filterStocks(currentCountry, filterSettings);
        
        if (result && result.stocks) {
            stockList = result.stocks;
            renderStockList(stockList);
            showSuccess(`Found ${result.total} stocks matching filters`);
        }
        
        showLoading(false);
    } catch (error) {
        console.error('Error applying filters:', error);
        showError('Failed to apply filters: ' + error.message);
        showLoading(false);
    }
}

// Clear all filters
function clearAllFilters() {
    // Reset filter settings
    filterSettings = {
        check_new_high: false,
        new_high_period: 20,
        check_52week_high: false,
        week_52_threshold: 25,
        check_volume_spike: false,
        volume_multiplier: 1.5,
        check_vwma_sorted: false,
        check_sma_sorted: false
    };
    
    // Uncheck all filter checkboxes
    document.querySelectorAll('#filterControls input[type="checkbox"]').forEach(cb => {
        cb.checked = false;
    });
    
    showSuccess('Filters cleared');
}

// Load watchlists
async function loadWatchlists() {
    try {
        const data = await api.getWatchlists();
        watchlists = data.watchlists || {};
        renderWatchlists();
    } catch (error) {
        console.error('Error loading watchlists:', error);
    }
}

// Render watchlists
function renderWatchlists() {
    const container = document.getElementById('watchlistsList');
    if (!container) return;
    
    container.innerHTML = '';
    
    if (Object.keys(watchlists).length === 0) {
        container.innerHTML = '<div class="no-watchlists">No watchlists yet</div>';
        return;
    }
    
    for (const [name, stocks] of Object.entries(watchlists)) {
        const item = document.createElement('div');
        item.className = 'watchlist-item';
        item.innerHTML = `
            <div class="watchlist-name">${name}</div>
            <div class="watchlist-count">${stocks.length} stocks</div>
        `;
        
        item.addEventListener('click', () => loadWatchlist(name));
        container.appendChild(item);
    }
}

// Load watchlist
function loadWatchlist(name) {
    if (watchlists[name]) {
        stockList = watchlists[name].map(symbol => ({
            symbol: symbol,
            name: symbol
        }));
        renderStockList(stockList);
        showSuccess(`Loaded watchlist: ${name}`);
    }
}

// UI Helpers
function showLoading(show, message = 'Loading...') {
    const loader = document.getElementById('loadingIndicator');
    const msg = document.getElementById('loadingMessage');
    
    if (loader) {
        loader.style.display = show ? 'flex' : 'none';
    }
    
    if (msg && show) {
        msg.textContent = message;
    }
}

function showError(message) {
    showToast(message, 'error');
    console.error(message);
}

function showSuccess(message) {
    showToast(message, 'success');
    console.log(message);
}

function showToast(message, type = 'info') {
    // Create toast element
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    
    // Add to body
    document.body.appendChild(toast);
    
    // Show toast
    setTimeout(() => toast.classList.add('show'), 100);
    
    // Remove toast after 3 seconds
    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', initApp);

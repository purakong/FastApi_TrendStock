// Chart rendering module using Plotly.js

/**
 * Render stock chart with Plotly
 */
function renderChart(stockData) {
    const chartDiv = document.getElementById('chartContainer');
    if (!chartDiv) {
        console.error('Chart container not found');
        return;
    }

    const data = stockData.data;
    if (!data || data.length === 0) {
        chartDiv.innerHTML = '<div class="no-data">No data available</div>';
        return;
    }

    // Extract data for plotting
    const dates = data.map(d => d.Date);
    const open = data.map(d => d.Open);
    const high = data.map(d => d.High);
    const low = data.map(d => d.Low);
    const close = data.map(d => d.Close);
    const volume = data.map(d => d.Volume);

    // Create traces
    const traces = [];

    // Candlestick chart
    traces.push({
        type: 'candlestick',
        x: dates,
        open: open,
        high: high,
        low: low,
        close: close,
        name: stockData.symbol,
        yaxis: 'y',
        increasing: { line: { color: '#26a69a' } },
        decreasing: { line: { color: '#ef5350' } }
    });

    // Add VWMA if available
    if (data[0].VWMA_50) {
        traces.push({
            type: 'scatter',
            mode: 'lines',
            x: dates,
            y: data.map(d => d.VWMA_50),
            name: 'VWMA 50',
            line: { color: '#2196F3', width: 1 },
            yaxis: 'y'
        });
    }
    if (data[0].VWMA_150) {
        traces.push({
            type: 'scatter',
            mode: 'lines',
            x: dates,
            y: data.map(d => d.VWMA_150),
            name: 'VWMA 150',
            line: { color: '#FF9800', width: 1 },
            yaxis: 'y'
        });
    }
    if (data[0].VWMA_200) {
        traces.push({
            type: 'scatter',
            mode: 'lines',
            x: dates,
            y: data.map(d => d.VWMA_200),
            name: 'VWMA 200',
            line: { color: '#F44336', width: 1 },
            yaxis: 'y'
        });
    }

    // Add SMA if available
    if (data[0].SMA_50) {
        traces.push({
            type: 'scatter',
            mode: 'lines',
            x: dates,
            y: data.map(d => d.SMA_50),
            name: 'SMA 50',
            line: { color: '#00BCD4', width: 1, dash: 'dash' },
            yaxis: 'y'
        });
    }
    if (data[0].SMA_150) {
        traces.push({
            type: 'scatter',
            mode: 'lines',
            x: dates,
            y: data.map(d => d.SMA_150),
            name: 'SMA 150',
            line: { color: '#FFC107', width: 1, dash: 'dash' },
            yaxis: 'y'
        });
    }
    if (data[0].SMA_200) {
        traces.push({
            type: 'scatter',
            mode: 'lines',
            x: dates,
            y: data.map(d => d.SMA_200),
            name: 'SMA 200',
            line: { color: '#E91E63', width: 1, dash: 'dash' },
            yaxis: 'y'
        });
    }

    // Add SuperTrend if available
    if (data[0].SuperTrend) {
        traces.push({
            type: 'scatter',
            mode: 'lines',
            x: dates,
            y: data.map(d => d.SuperTrend),
            name: 'SuperTrend',
            line: { color: '#9C27B0', width: 2 },
            yaxis: 'y'
        });
    }

    // Volume bar chart
    traces.push({
        type: 'bar',
        x: dates,
        y: volume,
        name: 'Volume',
        yaxis: 'y2',
        marker: {
            color: volume.map((v, i) => 
                i > 0 && close[i] >= close[i-1] ? 'rgba(38, 166, 154, 0.5)' : 'rgba(239, 83, 80, 0.5)'
            )
        }
    });

    // Layout configuration
    const layout = {
        title: {
            text: `${stockData.symbol} - ${stockData.name}`,
            font: { size: 20 }
        },
        xaxis: {
            type: 'date',
            rangeslider: { visible: false }
        },
        yaxis: {
            title: 'Price',
            domain: [0.25, 1],
            showgrid: true
        },
        yaxis2: {
            title: 'Volume',
            domain: [0, 0.2],
            showgrid: false
        },
        plot_bgcolor: '#f8f9fa',
        paper_bgcolor: '#ffffff',
        showlegend: true,
        legend: {
            orientation: 'h',
            y: -0.15
        },
        margin: {
            l: 60,
            r: 40,
            t: 80,
            b: 100
        },
        hovermode: 'x unified'
    };

    // Configuration
    const config = {
        responsive: true,
        displayModeBar: true,
        displaylogo: false,
        modeBarButtonsToRemove: ['lasso2d', 'select2d'],
        toImageButtonOptions: {
            format: 'png',
            filename: `${stockData.symbol}_chart`,
            height: 1000,
            width: 1600,
            scale: 1
        }
    };

    // Render chart
    Plotly.newPlot(chartDiv, traces, layout, config);
}

/**
 * Clear chart
 */
function clearChart() {
    const chartDiv = document.getElementById('chartContainer');
    if (chartDiv) {
        Plotly.purge(chartDiv);
        chartDiv.innerHTML = '<div class="no-data">Select a stock to view chart</div>';
    }
}

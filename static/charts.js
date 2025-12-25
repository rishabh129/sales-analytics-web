/**
 * Sales Performance Analytics - Charts and UI Logic
 * Handles file upload, API calls, and Chart.js visualizations
 */

// Chart instances
let monthlyRevenueChart = null;
let topProductsChart = null;
let regionChart = null;
let regionPieChart = null;

// DOM Elements
const uploadForm = document.getElementById('uploadForm');
const csvFileInput = document.getElementById('csvFile');
const fileName = document.getElementById('fileName');
const uploadBtn = document.getElementById('uploadBtn');
const downloadBtn = document.getElementById('downloadBtn');
const uploadStatus = document.getElementById('uploadStatus');
const loadingOverlay = document.getElementById('loadingOverlay');

// Sections
const kpiSection = document.getElementById('kpiSection');
const chartsSection = document.getElementById('chartsSection');
const tablesSection = document.getElementById('tablesSection');

// Chart color palette
const colors = {
    primary: '#4f46e5',
    secondary: '#10b981',
    accent: '#f59e0b',
    danger: '#ef4444',
    purple: '#8b5cf6',
    pink: '#ec4899',
    teal: '#14b8a6',
    orange: '#f97316'
};

const chartColors = [
    colors.primary,
    colors.secondary,
    colors.accent,
    colors.purple,
    colors.pink,
    colors.teal,
    colors.orange,
    colors.danger
];

// Sample Data Button
const sampleBtn = document.getElementById('sampleBtn');

// Event Listeners
csvFileInput.addEventListener('change', handleFileSelect);
uploadForm.addEventListener('submit', handleUpload);
downloadBtn.addEventListener('click', handleDownload);
sampleBtn.addEventListener('click', handleSampleData);

/**
 * Handle file selection
 */
function handleFileSelect(e) {
    const file = e.target.files[0];
    if (file) {
        fileName.textContent = file.name;
    } else {
        fileName.textContent = 'Choose CSV file...';
    }
}

/**
 * Handle sample data generation
 */
async function handleSampleData() {
    showLoading(true);
    
    try {
        // Generate sample data
        const generateResponse = await fetch('/generate-sample', {
            method: 'POST'
        });
        
        const generateResult = await generateResponse.json();
        
        if (!generateResponse.ok) {
            throw new Error(generateResult.error || 'Sample generation failed');
        }
        
        showStatus(`✅ ${generateResult.message}`, 'success');
        fileName.textContent = `Sample Data (${generateResult.records.toLocaleString()} records)`;
        
        // Fetch analytics
        const analyzeResponse = await fetch('/analyze');
        const analyzeResult = await analyzeResponse.json();
        
        if (!analyzeResponse.ok) {
            throw new Error(analyzeResult.error || 'Analysis failed');
        }
        
        // Update UI with results
        updateKPIs(analyzeResult.kpis);
        updateCharts(analyzeResult);
        updateTables(analyzeResult);
        
        // Show sections
        kpiSection.style.display = 'block';
        chartsSection.style.display = 'block';
        tablesSection.style.display = 'block';
        
        // Enable download button
        downloadBtn.disabled = false;
        
    } catch (error) {
        showStatus(`❌ ${error.message}`, 'error');
    } finally {
        showLoading(false);
    }
}

/**
 * Handle file upload and analysis
 */
async function handleUpload(e) {
    e.preventDefault();
    
    const file = csvFileInput.files[0];
    if (!file) {
        showStatus('Please select a CSV file', 'error');
        return;
    }

    // Show loading
    showLoading(true);
    
    try {
        // Upload file
        const formData = new FormData();
        formData.append('file', file);
        
        const uploadResponse = await fetch('/upload', {
            method: 'POST',
            body: formData
        });
        
        const uploadResult = await uploadResponse.json();
        
        if (!uploadResponse.ok) {
            throw new Error(uploadResult.error || 'Upload failed');
        }
        
        showStatus(`✅ ${uploadResult.message}`, 'success');
        
        // Fetch analytics
        const analyzeResponse = await fetch('/analyze');
        const analyzeResult = await analyzeResponse.json();
        
        if (!analyzeResponse.ok) {
            throw new Error(analyzeResult.error || 'Analysis failed');
        }
        
        // Update UI with results
        updateKPIs(analyzeResult.kpis);
        updateCharts(analyzeResult);
        updateTables(analyzeResult);
        
        // Show sections
        kpiSection.style.display = 'block';
        chartsSection.style.display = 'block';
        tablesSection.style.display = 'block';
        
        // Enable download button
        downloadBtn.disabled = false;
        
    } catch (error) {
        showStatus(`❌ ${error.message}`, 'error');
    } finally {
        showLoading(false);
    }
}

/**
 * Handle report download
 */
async function handleDownload() {
    try {
        const response = await fetch('/download-report');
        
        if (!response.ok) {
            throw new Error('Download failed');
        }
        
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'sales_analytics_report.csv';
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        a.remove();
        
    } catch (error) {
        showStatus(`❌ ${error.message}`, 'error');
    }
}

/**
 * Update KPI cards
 */
function updateKPIs(kpis) {
    document.getElementById('totalRevenue').textContent = formatCurrency(kpis.total_revenue);
    document.getElementById('totalOrders').textContent = formatNumber(kpis.total_orders);
    document.getElementById('totalCustomers').textContent = formatNumber(kpis.total_customers);
    document.getElementById('avgOrderValue').textContent = formatCurrency(kpis.avg_order_value);
}

/**
 * Update all charts
 */
function updateCharts(data) {
    createMonthlyRevenueChart(data.monthly_revenue);
    createTopProductsChart(data.top_products);
    createRegionChart(data.region_performance);
    createRegionPieChart(data.region_performance);
}

/**
 * Create monthly revenue line chart
 */
function createMonthlyRevenueChart(data) {
    const ctx = document.getElementById('monthlyRevenueChart').getContext('2d');
    
    // Destroy existing chart
    if (monthlyRevenueChart) {
        monthlyRevenueChart.destroy();
    }
    
    monthlyRevenueChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: data.map(d => d.month),
            datasets: [{
                label: 'Revenue',
                data: data.map(d => d.revenue),
                borderColor: colors.primary,
                backgroundColor: 'rgba(79, 70, 229, 0.1)',
                borderWidth: 3,
                fill: true,
                tension: 0.4,
                pointBackgroundColor: colors.primary,
                pointBorderColor: '#fff',
                pointBorderWidth: 2,
                pointRadius: 5,
                pointHoverRadius: 7
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return `Revenue: ${formatCurrency(context.raw)}`;
                        }
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        callback: function(value) {
                            return formatCurrency(value);
                        }
                    },
                    grid: {
                        color: 'rgba(0, 0, 0, 0.05)'
                    }
                },
                x: {
                    grid: {
                        display: false
                    }
                }
            }
        }
    });
}

/**
 * Create top products bar chart
 */
function createTopProductsChart(data) {
    const ctx = document.getElementById('topProductsChart').getContext('2d');
    
    if (topProductsChart) {
        topProductsChart.destroy();
    }
    
    topProductsChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: data.map(d => d.product_id),
            datasets: [{
                label: 'Revenue',
                data: data.map(d => d.revenue),
                backgroundColor: chartColors.slice(0, data.length),
                borderRadius: 8,
                borderSkipped: false
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return `Revenue: ${formatCurrency(context.raw)}`;
                        }
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        callback: function(value) {
                            return formatCurrency(value);
                        }
                    },
                    grid: {
                        color: 'rgba(0, 0, 0, 0.05)'
                    }
                },
                x: {
                    grid: {
                        display: false
                    }
                }
            }
        }
    });
}

/**
 * Create region performance bar chart
 */
function createRegionChart(data) {
    const ctx = document.getElementById('regionChart').getContext('2d');
    
    if (regionChart) {
        regionChart.destroy();
    }
    
    regionChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: data.map(d => d.region),
            datasets: [{
                label: 'Revenue',
                data: data.map(d => d.revenue),
                backgroundColor: colors.secondary,
                borderRadius: 8,
                borderSkipped: false
            }, {
                label: 'Orders',
                data: data.map(d => d.orders * 100), // Scale for visibility
                backgroundColor: colors.accent,
                borderRadius: 8,
                borderSkipped: false,
                hidden: true
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            if (context.dataset.label === 'Revenue') {
                                return `Revenue: ${formatCurrency(context.raw)}`;
                            }
                            return `Orders: ${context.raw / 100}`;
                        }
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        callback: function(value) {
                            return formatCurrency(value);
                        }
                    },
                    grid: {
                        color: 'rgba(0, 0, 0, 0.05)'
                    }
                },
                x: {
                    grid: {
                        display: false
                    }
                }
            }
        }
    });
}

/**
 * Create region pie chart
 */
function createRegionPieChart(data) {
    const ctx = document.getElementById('regionPieChart').getContext('2d');
    
    if (regionPieChart) {
        regionPieChart.destroy();
    }
    
    regionPieChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: data.map(d => d.region),
            datasets: [{
                data: data.map(d => d.revenue),
                backgroundColor: chartColors.slice(0, data.length),
                borderWidth: 0,
                hoverOffset: 10
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    position: 'right',
                    labels: {
                        padding: 20,
                        usePointStyle: true
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const total = context.dataset.data.reduce((a, b) => a + b, 0);
                            const percentage = ((context.raw / total) * 100).toFixed(1);
                            return `${context.label}: ${formatCurrency(context.raw)} (${percentage}%)`;
                        }
                    }
                }
            },
            cutout: '60%'
        }
    });
}

/**
 * Update data tables
 */
function updateTables(data) {
    // Products table
    const productsBody = document.querySelector('#productsTable tbody');
    productsBody.innerHTML = data.top_products.map(p => `
        <tr>
            <td><strong>${p.product_id}</strong></td>
            <td>${formatCurrency(p.revenue)}</td>
            <td>${formatNumber(p.quantity)}</td>
            <td>${formatNumber(p.orders)}</td>
        </tr>
    `).join('');
    
    // Regions table
    const regionsBody = document.querySelector('#regionsTable tbody');
    regionsBody.innerHTML = data.region_performance.map(r => `
        <tr>
            <td><strong>${r.region}</strong></td>
            <td>${formatCurrency(r.revenue)}</td>
            <td>${formatNumber(r.orders)}</td>
            <td>${formatNumber(r.customers)}</td>
        </tr>
    `).join('');
}

/**
 * Show/hide loading overlay
 */
function showLoading(show) {
    loadingOverlay.style.display = show ? 'flex' : 'none';
}

/**
 * Show status message
 */
function showStatus(message, type) {
    uploadStatus.textContent = message;
    uploadStatus.className = `status-message ${type}`;
}

/**
 * Format number as currency
 */
function formatCurrency(value) {
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD',
        minimumFractionDigits: 0,
        maximumFractionDigits: 0
    }).format(value);
}

/**
 * Format number with commas
 */
function formatNumber(value) {
    return new Intl.NumberFormat('en-US').format(value);
}

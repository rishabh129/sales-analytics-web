/**
 * Sales Performance Analytics - Charts and UI Logic
 * Includes Data Quality Validation Flow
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
const loadingText = document.getElementById('loadingText');

// Quality Section Elements
const qualityBanner = document.getElementById('qualityBanner');
const qualitySection = document.getElementById('qualitySection');
const qualityStatus = document.getElementById('qualityStatus');
const qualityIcon = document.getElementById('qualityIcon');
const qualityTitle = document.getElementById('qualityTitle');
const qualityMessage = document.getElementById('qualityMessage');
const qualityTableBody = document.getElementById('qualityTableBody');
const qualityContent = document.getElementById('qualityContent');
const noIssues = document.getElementById('noIssues');
const autoFixBtn = document.getElementById('autoFixBtn');
const downloadQualityBtn = document.getElementById('downloadQualityBtn');
const proceedBtn = document.getElementById('proceedBtn');
const analyticsActions = document.getElementById('analyticsActions');

// Stats badges
const statRecords = document.getElementById('statRecords');
const statErrors = document.getElementById('statErrors');
const statWarnings = document.getElementById('statWarnings');

// Sections
const kpiSection = document.getElementById('kpiSection');
const chartsSection = document.getElementById('chartsSection');
const tablesSection = document.getElementById('tablesSection');

// Sample Data Button
const sampleBtn = document.getElementById('sampleBtn');
const includeBadDataToggle = document.getElementById('includeBadData');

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

// Event Listeners
csvFileInput.addEventListener('change', handleFileSelect);
uploadForm.addEventListener('submit', handleUpload);
downloadBtn.addEventListener('click', handleDownload);
sampleBtn.addEventListener('click', handleSampleData);
autoFixBtn.addEventListener('click', handleAutoFix);
downloadQualityBtn.addEventListener('click', handleDownloadQualityReport);
proceedBtn.addEventListener('click', handleProceedAnalysis);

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
    // Reset UI when new file selected
    hideAnalytics();
    qualityBanner.style.display = 'none';
    qualitySection.style.display = 'none';
}

/**
 * Handle file upload - validates first, doesn't analyze immediately
 */
async function handleUpload(e) {
    e.preventDefault();
    
    const file = csvFileInput.files[0];
    if (!file) {
        showStatus('Please select a CSV file', 'error');
        return;
    }

    showLoading(true, 'Uploading and validating data...');
    hideAnalytics();
    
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
        
        // Show validation results
        showValidationResults(uploadResult.validation);
        showStatus(`📁 File uploaded: ${uploadResult.records.toLocaleString()} records`, 'success');
        
        // Auto-proceed to analysis if no issues found
        if (uploadResult.validation.can_analyze && 
            uploadResult.validation.error_count === 0 && 
            uploadResult.validation.warning_count === 0) {
            await runAnalysis();
        }
        
    } catch (error) {
        showStatus(`❌ ${error.message}`, 'error');
        qualityBanner.style.display = 'none';
        qualitySection.style.display = 'none';
    } finally {
        showLoading(false);
    }
}

/**
 * Handle sample data generation
 */
async function handleSampleData() {
    const includeBadData = includeBadDataToggle.checked;
    const loadingMsg = includeBadData 
        ? 'Generating sample data with issues (50K-150K records)...'
        : 'Generating clean sample data (50K-150K records)...';
    showLoading(true, loadingMsg);
    hideAnalytics();
    
    try {
        // Generate sample data
        const generateResponse = await fetch('/generate-sample', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ include_bad_data: includeBadData })
        });
        
        const generateResult = await generateResponse.json();
        
        if (!generateResponse.ok) {
            throw new Error(generateResult.error || 'Sample generation failed');
        }
        
        showStatus(`✅ ${generateResult.message}`, 'success');
        fileName.textContent = `Sample Data (${generateResult.records.toLocaleString()} records)`;
        
        // Show validation results
        showValidationResults(generateResult.validation);
        
        // Auto-proceed to analysis only if clean data
        if (generateResult.validation.can_analyze && !includeBadData) {
            await runAnalysis();
        }
        
    } catch (error) {
        showStatus(`❌ ${error.message}`, 'error');
    } finally {
        showLoading(false);
    }
}

/**
 * Show validation results in UI
 */
function showValidationResults(validation) {
    qualityBanner.style.display = 'block';
    qualitySection.style.display = 'block';
    
    // Clear any previous corrections display
    const existingCorrections = document.querySelector('.corrections-applied');
    if (existingCorrections) existingCorrections.remove();
    
    // Update banner based on status
    qualityStatus.className = `quality-status quality-${validation.status}`;
    
    if (validation.status === 'passed') {
        qualityIcon.textContent = '🟢';
        qualityTitle.textContent = 'Data Quality: Passed';
        qualityMessage.textContent = validation.status_message;
    } else if (validation.status === 'warning') {
        qualityIcon.textContent = '🟡';
        qualityTitle.textContent = 'Data Quality: Warnings Found';
        qualityMessage.textContent = validation.status_message;
    } else {
        qualityIcon.textContent = '🔴';
        qualityTitle.textContent = 'Data Quality: Errors Found';
        qualityMessage.textContent = validation.status_message;
    }
    
    // Update stats
    statRecords.textContent = `${validation.total_records.toLocaleString()} records`;
    
    if (validation.error_count > 0) {
        statErrors.textContent = `${validation.error_count} errors`;
        statErrors.style.display = 'inline-block';
    } else {
        statErrors.style.display = 'none';
    }
    
    if (validation.warning_count > 0) {
        statWarnings.textContent = `${validation.warning_count} warnings`;
        statWarnings.style.display = 'inline-block';
    } else {
        statWarnings.style.display = 'none';
    }
    
    // Populate issues table
    if (validation.issues && validation.issues.length > 0) {
        qualityTableBody.innerHTML = validation.issues.map(issue => `
            <tr class="issue-${issue.severity}">
                <td>
                    <span class="severity-badge severity-${issue.severity}">
                        ${issue.severity === 'error' ? '❌ Error' : '⚠️ Warning'}
                    </span>
                </td>
                <td>${issue.check_type}</td>
                <td><code>${issue.column}</code></td>
                <td>${issue.issue}</td>
                <td><strong>${issue.count.toLocaleString()}</strong></td>
            </tr>
        `).join('');
        document.querySelector('.quality-table').style.display = 'table';
        noIssues.style.display = 'none';
    } else {
        document.querySelector('.quality-table').style.display = 'none';
        noIssues.style.display = 'block';
    }
    
    // Show/hide action buttons based on status
    const hasWarnings = validation.warning_count > 0;
    const hasErrors = validation.error_count > 0;
    
    autoFixBtn.style.display = (hasWarnings || hasErrors) ? 'inline-flex' : 'none';
    
    // Only show Proceed button if there are issues to review, otherwise auto-proceed
    if (validation.can_analyze && (hasWarnings || hasErrors)) {
        proceedBtn.style.display = 'inline-flex';
    } else {
        proceedBtn.style.display = 'none';
    }
    
    // Show corrections if applied
    if (validation.corrections_applied && validation.corrections_applied.length > 0) {
        let correctionsHtml = '<div class="corrections-applied"><h4>✅ Corrections Applied:</h4><ul>';
        validation.corrections_applied.forEach(c => {
            correctionsHtml += `<li>${c.action} (${c.count} affected)</li>`;
        });
        correctionsHtml += '</ul></div>';
        
        const existingCorrections = document.querySelector('.corrections-applied');
        if (existingCorrections) existingCorrections.remove();
        
        qualityContent.insertAdjacentHTML('beforeend', correctionsHtml);
    }
}

/**
 * Toggle quality report visibility
 */
function toggleQualityReport() {
    const content = document.getElementById('qualityContent');
    const icon = document.getElementById('toggleIcon');
    
    if (content.style.display === 'none') {
        content.style.display = 'block';
        icon.textContent = '▼';
    } else {
        content.style.display = 'none';
        icon.textContent = '▶';
    }
}

// Make toggleQualityReport available globally
window.toggleQualityReport = toggleQualityReport;

/**
 * Handle auto-fix button click
 */
async function handleAutoFix() {
    showLoading(true, 'Applying auto-corrections...');
    
    try {
        const response = await fetch('/auto-fix', { method: 'POST' });
        const result = await response.json();
        
        if (!response.ok) {
            throw new Error(result.error || 'Auto-fix failed');
        }
        
        showStatus(`✅ ${result.message}`, 'success');
        showValidationResults(result.validation);
        
        // Auto-proceed to analysis if all issues are now fixed
        if (result.validation.can_analyze && 
            result.validation.error_count === 0 && 
            result.validation.warning_count === 0) {
            await runAnalysis();
        }
        
    } catch (error) {
        showStatus(`❌ ${error.message}`, 'error');
    } finally {
        showLoading(false);
    }
}

/**
 * Handle download quality report
 */
async function handleDownloadQualityReport() {
    try {
        const response = await fetch('/download-quality-report');
        if (!response.ok) throw new Error('Download failed');
        
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'data_quality_report.csv';
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        a.remove();
    } catch (error) {
        showStatus(`❌ ${error.message}`, 'error');
    }
}

/**
 * Handle proceed to analysis
 */
async function handleProceedAnalysis() {
    showLoading(true, 'Loading data for analysis...');
    
    try {
        const response = await fetch('/proceed-analysis', { method: 'POST' });
        const result = await response.json();
        
        if (!response.ok) {
            throw new Error(result.error || 'Failed to proceed');
        }
        
        await runAnalysis();
        
    } catch (error) {
        showStatus(`❌ ${error.message}`, 'error');
        showLoading(false);
    }
}

/**
 * Run analysis and display results
 */
async function runAnalysis() {
    showLoading(true, 'Running analytics...');
    
    try {
        const analyzeResponse = await fetch('/analyze');
        const analyzeResult = await analyzeResponse.json();
        
        if (!analyzeResponse.ok) {
            throw new Error(analyzeResult.error || 'Analysis failed');
        }
        
        // Update UI with results
        updateKPIs(analyzeResult.kpis);
        updateCharts(analyzeResult);
        updateTables(analyzeResult);
        
        // Show analytics sections
        kpiSection.style.display = 'block';
        chartsSection.style.display = 'block';
        tablesSection.style.display = 'block';
        analyticsActions.style.display = 'block';
        
        showStatus('✅ Analysis complete!', 'success');
        
    } catch (error) {
        showStatus(`❌ ${error.message}`, 'error');
    } finally {
        showLoading(false);
    }
}

/**
 * Hide analytics sections
 */
function hideAnalytics() {
    kpiSection.style.display = 'none';
    chartsSection.style.display = 'none';
    tablesSection.style.display = 'none';
    analyticsActions.style.display = 'none';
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
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        label: ctx => `Revenue: ${formatCurrency(ctx.raw)}`
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: { callback: value => formatCurrency(value) },
                    grid: { color: 'rgba(0, 0, 0, 0.05)' }
                },
                x: { grid: { display: false } }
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
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        label: ctx => `Revenue: ${formatCurrency(ctx.raw)}`
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: { callback: value => formatCurrency(value) },
                    grid: { color: 'rgba(0, 0, 0, 0.05)' }
                },
                x: { grid: { display: false } }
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
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        label: ctx => `Revenue: ${formatCurrency(ctx.raw)}`
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: { callback: value => formatCurrency(value) },
                    grid: { color: 'rgba(0, 0, 0, 0.05)' }
                },
                x: { grid: { display: false } }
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
                    labels: { padding: 20, usePointStyle: true }
                },
                tooltip: {
                    callbacks: {
                        label: ctx => {
                            const total = ctx.dataset.data.reduce((a, b) => a + b, 0);
                            const pct = ((ctx.raw / total) * 100).toFixed(1);
                            return `${ctx.label}: ${formatCurrency(ctx.raw)} (${pct}%)`;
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
    const productsBody = document.querySelector('#productsTable tbody');
    productsBody.innerHTML = data.top_products.map(p => `
        <tr>
            <td><strong>${p.product_id}</strong></td>
            <td>${formatCurrency(p.revenue)}</td>
            <td>${formatNumber(p.quantity)}</td>
            <td>${formatNumber(p.orders)}</td>
        </tr>
    `).join('');
    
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
function showLoading(show, text = 'Processing...') {
    loadingOverlay.style.display = show ? 'flex' : 'none';
    if (loadingText) loadingText.textContent = text;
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
    if (value >= 1000000) {
        return `$${(value / 1000000).toFixed(2)}M`;
    }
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

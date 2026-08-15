/* ============================================================
   WasteSense AI - Frontend JavaScript
   API Integration, Charts, Form Handling, History Management
   ============================================================ */

// ==================== CONFIGURATION ====================

const API_BASE_URL = window.location.origin;
const API_PREDICT_ENDPOINT = `${API_BASE_URL}/api/predict`;
const API_ANALYTICS_ENDPOINT = `${API_BASE_URL}/api/analytics`;
const STORAGE_KEY = 'wastesense_history';

// ==================== ANALYTICS DATA STORAGE ====================
// These will be populated with REAL data from the API
let ANALYTICS_DATA = null;
let MEAL_CHART_DATA = null;
let CATEGORY_CHART_DATA = null;
let SECTION_CHART_DATA = null;
let DISTRIBUTION_CHART_DATA = null;
let WASTE_TREND_DATA = [];

// Chart instances (global for later updating)
let mealChart = null;
let categoryChart = null;
let sectionChart = null;
let distributionChart = null;
let trendChart = null;
let TREND_VIEW = 'average';

// ==================== ANALYTICS FETCHING ====================

/**
 * Fetch analytics data from the backend API
 */
async function fetchAnalytics() {
    try {
        const response = await fetch(API_ANALYTICS_ENDPOINT);
        
        if (!response.ok) {
            throw new Error(`API error: ${response.status}`);
        }
        
        const data = await response.json();
        ANALYTICS_DATA = data;
        
        // Update dataset info bar
        updateDatasetInfoBar(data);
        
        // Update dashboard with real data
        updateDashboardCards(data);
        
        // Update ML status card
        updateMLStatusCard(data);
        
        // Update prediction form visibility based on ML compatibility
        updatePredictionFormVisibility(data);
        
        // Reload dataset values for dropdowns
        loadAndPopulateDatasetValues();
        
        // Load and display insights
        loadAndDisplayInsights();
        
        // Prepare chart data from analytics
        prepareChartData(data);
        
        return true;
        
    } catch (error) {
        console.error('Error fetching analytics:', error);
        showAnalyticsError();
        return false;
    }
}

/**
 * Update the dataset info bar
 */
function updateDatasetInfoBar(data) {
    if (!data.dataset_info) return;
    
    const isCustom = data.dataset_info.is_custom;
    const filename = data.dataset_info.filename;
    const rows = data.total_records;
    
    // Update status icon and text
    const statusIcon = document.getElementById('datasetStatusIcon');
    const statusText = document.getElementById('datasetStatus');
    const filenameEl = document.getElementById('datasetFilename');
    const rowsEl = document.getElementById('datasetRows');
    const resetBtn = document.getElementById('resetDatasetBtn');
    
    if (isCustom) {
        statusIcon.textContent = '🟢';
        statusText.textContent = 'Using custom uploaded dataset';
        resetBtn.style.display = 'inline-block';
    } else {
        statusIcon.textContent = '🔵';
        statusText.textContent = 'Using default dataset';
        resetBtn.style.display = 'none';
    }
    
    filenameEl.textContent = filename;
    rowsEl.textContent = rows.toLocaleString() + ' rows';
}

/**
 * Reset to default dataset
 */
async function resetDataset() {
    try {
        const response = await fetch('/api/dataset/reset', {
            method: 'POST'
        });
        
        if (!response.ok) {
            alert('Failed to reset dataset');
            return;
        }
        
        console.log('✓ Dataset reset to default');
        
        // Refresh analytics
        await fetchAnalytics();
        
        // Show success message
        const resetBtn = document.getElementById('resetDatasetBtn');
        const originalText = resetBtn.textContent;
        resetBtn.textContent = '✓ Dataset reset!';
        setTimeout(() => {
            resetBtn.textContent = originalText;
        }, 3000);
        
    } catch (error) {
        console.error('Error resetting dataset:', error);
        alert('Error resetting dataset');
    }
}

/**
 * Update dashboard summary cards with real data
 */
function updateDashboardCards(data) {
    // Update Total Records (always show)
    const totalRecordsElement = document.getElementById('total-records');
    if (totalRecordsElement) {
        totalRecordsElement.textContent = data.total_records.toLocaleString();
    }
    
    // Update Average Waste (always show if waste_amount exists)
    const avgWasteElement = document.getElementById('avg-waste');
    if (avgWasteElement) {
        avgWasteElement.textContent = data.average_waste + ' kg';
    }
    
    // Update Total Cost Loss (only if cost_loss field exists)
    const costLossCard = document.getElementById('cost-loss')?.closest('.summary-card');
    const costLossElement = document.getElementById('cost-loss');
    if (costLossCard && costLossElement) {
        if (data.capabilities && data.capabilities.cost_loss && data.total_cost_loss !== null) {
            costLossCard.style.display = 'flex';
            costLossElement.textContent = '₹' + data.total_cost_loss.toLocaleString();
        } else {
            costLossCard.style.display = 'none';
        }
    }
    
    // Update High Waste Records (only if classification available)
    const highWasteCard = document.getElementById('high-waste')?.closest('.summary-card');
    const highWasteElement = document.getElementById('high-waste');
    if (highWasteCard && highWasteElement && data.capabilities && data.capabilities.waste_amount) {
        highWasteCard.style.display = 'flex';
        const percentage = ((data.high_waste_records / data.total_records) * 100).toFixed(1);
        highWasteElement.textContent = data.high_waste_records.toLocaleString();
    }
}

/**
 * Update ML Status Card based on compatibility
 */
function updateMLStatusCard(data) {
    const mlCard = document.getElementById('mlStatusCard');
    const mlStatusIcon = document.getElementById('mlStatusIcon');
    const mlStatusTitle = document.getElementById('mlStatusTitle');
    const mlStatusMessage = document.getElementById('mlStatusMessage');
    const mlMissingFeatures = document.getElementById('mlMissingFeatures');
    const mlMissingList = document.getElementById('mlMissingList');
    const mlAnalyzeBtn = document.getElementById('mlAnalyzeBtn');
    
    // Only show ML status card for custom datasets
    if (!data.dataset_info || !data.dataset_info.is_custom) {
        mlCard.style.display = 'none';
        return;
    }
    
    // Show the card
    mlCard.style.display = 'block';
    
    // Check if ML is compatible
    if (data.ml_compatibility && data.ml_compatibility.available) {
        // ML is available
        mlStatusIcon.textContent = '🟢';
        mlStatusTitle.textContent = 'ML Prediction Available';
        mlStatusMessage.textContent = data.ml_compatibility.message;
        mlMissingFeatures.style.display = 'none';
        mlAnalyzeBtn.style.display = 'inline-block';
    } else {
        // ML is not available
        mlStatusIcon.textContent = '🔵';
        mlStatusTitle.textContent = 'Analytics Only';
        mlStatusMessage.textContent = data.ml_compatibility ? data.ml_compatibility.message : 'Analytics are available, but ML prediction is unavailable.';
        
        // Show missing features
        if (data.ml_compatibility && data.ml_compatibility.missing_features && data.ml_compatibility.missing_features.length > 0) {
            mlMissingFeatures.style.display = 'block';
            mlMissingList.innerHTML = '';
            
            data.ml_compatibility.missing_features.forEach(feature => {
                const li = document.createElement('li');
                li.textContent = feature.charAt(0).toUpperCase() + feature.slice(1).replace('_', ' ');
                mlMissingList.appendChild(li);
            });
        } else {
            mlMissingFeatures.style.display = 'none';
        }
        
        mlAnalyzeBtn.style.display = 'none';
    }
}

/**
 * Update prediction form visibility based on ML compatibility
 */
function updatePredictionFormVisibility(data) {
    const formContainer = document.getElementById('predictionFormContainer');
    const incompatibleMsg = document.getElementById('incompatibleDatasetMessage');
    const missingList = document.getElementById('missingFeaturesList');
    
    if (!formContainer || !incompatibleMsg) return;
    
    // Check if ML compatibility info exists and is not compatible
    if (data.ml_compatibility && !data.ml_compatibility.available) {
        // Hide prediction form, show incompatible message
        formContainer.style.display = 'none';
        incompatibleMsg.style.display = 'block';
        
        // Populate missing features list
        missingList.innerHTML = '';
        if (data.ml_compatibility.missing_features && data.ml_compatibility.missing_features.length > 0) {
            data.ml_compatibility.missing_features.forEach(feature => {
                const li = document.createElement('li');
                li.textContent = feature.charAt(0).toUpperCase() + feature.slice(1).replace('_', ' ');
                missingList.appendChild(li);
            });
        }
    } else {
        // Show prediction form, hide incompatible message
        formContainer.style.display = 'block';
        incompatibleMsg.style.display = 'none';
    }
}

/**
 * Fetch and display data-driven insights from the active dataset
 */
async function loadAndDisplayInsights() {
    try {
        const response = await fetch('/api/insights');
        if (!response.ok) {
            throw new Error(`API error: ${response.status}`);
        }
        
        const data = await response.json();
        displayInsights(data.insights);
        
    } catch (error) {
        console.error('Error loading insights:', error);
        displayInsightsError();
    }
}

/**
 * Display insights in the insights container
 */
function displayInsights(insights) {
    const container = document.getElementById('insightsContainer');
    if (!container) return;
    
    // Clear container
    container.innerHTML = '';
    
    // If no insights
    if (!insights || insights.length === 0) {
        container.innerHTML = '<div class="insights-empty">Not enough data available for insights.</div>';
        return;
    }
    
    // Display each insight as a card
    insights.forEach(insight => {
        const card = createInsightCard(insight);
        container.appendChild(card);
    });
}

/**
 * Create an insight card DOM element
 */
function createInsightCard(insight) {
    const card = document.createElement('div');
    card.className = `insight-card priority-${insight.priority} type-${insight.type}`;
    
    // Icon based on type
    const iconMap = {
        'overview': '📊',
        'waste': '🍽️',
        'trend': '📈',
        'category': '📋',
        'financial': '💰',
        'data_quality': '✅'
    };
    
    const icon = iconMap[insight.type] || '📌';
    
    // Build card HTML
    let html = `
        <div class="insight-icon">${icon}</div>
        <div class="insight-title">${insight.title}</div>
        <div class="insight-message">${insight.message}</div>
    `;
    
    // Add metric if available
    if (insight.metric !== null && insight.metric !== undefined) {
        // Format metric nicely
        let formattedMetric = insight.metric;
        if (typeof insight.metric === 'number') {
            if (insight.metric > 100) {
                formattedMetric = insight.metric.toLocaleString();
            } else if (insight.metric > 1) {
                formattedMetric = insight.metric.toFixed(2);
            } else {
                formattedMetric = insight.metric.toFixed(2);
            }
        }
        html += `<div class="insight-metric">${formattedMetric}</div>`;
    }
    
    card.innerHTML = html;
    return card;
}

/**
 * Display error message when insights fail to load
 */
function displayInsightsError() {
    const container = document.getElementById('insightsContainer');
    if (!container) return;
    
    container.innerHTML = `
        <div class="insights-empty">
            <p>Could not generate insights at this time.</p>
            <p style="font-size: 12px; margin-top: 8px;">Please ensure your dataset has valid data and try refreshing.</p>
        </div>
    `;
}

/**
 * Prepare chart data from analytics
 */
function prepareChartData(data) {
    // Chart 1: Average Waste by Meal
    if (data.average_waste_by_meal) {
        MEAL_CHART_DATA = {
            labels: Object.keys(data.average_waste_by_meal),
            data: Object.values(data.average_waste_by_meal)
        };
    }
    
    // Chart 2: Average Waste by Food Category
    if (data.average_waste_by_food_category) {
        CATEGORY_CHART_DATA = {
            labels: Object.keys(data.average_waste_by_food_category),
            data: Object.values(data.average_waste_by_food_category)
        };
    }
    
    // Chart 3: Average Waste by Canteen Section
    if (data.average_waste_by_section) {
        SECTION_CHART_DATA = {
            labels: Object.keys(data.average_waste_by_section).map(s => `Section ${s}`),
            data: Object.values(data.average_waste_by_section)
        };
    }
    
    // Chart 4: Waste Distribution
    if (data.waste_distribution) {
        DISTRIBUTION_CHART_DATA = {
            labels: ['LOW', 'MODERATE', 'HIGH'],
            data: [
                data.waste_distribution.LOW,
                data.waste_distribution.MODERATE,
                data.waste_distribution.HIGH
            ]
        };
    }

    // Chart 5: Real date-wise waste trend
    if (Array.isArray(data.waste_trend)) {
        const validTrend = data.waste_trend
            .filter(item => item && item.date &&
                Number.isFinite(Number(item.average_waste)) &&
                Number.isFinite(Number(item.total_waste)) &&
                Number.isFinite(Number(item.records)) &&
                !Number.isNaN(new Date(item.date).getTime()))
            .sort((a, b) => new Date(a.date) - new Date(b.date));

        WASTE_TREND_DATA = validTrend;

        const recordsLabel = document.getElementById('trendRecordsLabel');
        if (recordsLabel) {
            const totalRecords = validTrend.reduce((sum, item) => sum + (Number(item.records) || 0), 0);
            recordsLabel.textContent = `Records analyzed: ${totalRecords}`;
        }
    } else {
        WASTE_TREND_DATA = [];
    }
}

/**
 * Show loading state for analytics
 */
function showAnalyticsLoading() {
    const dashboardSection = document.querySelector('.dashboard-section');
    if (dashboardSection) {
        const existingLoader = dashboardSection.querySelector('.analytics-loader');
        if (!existingLoader) {
            const loader = document.createElement('div');
            loader.className = 'analytics-loader';
            loader.innerHTML = `
                <div class="spinner"></div>
                <p>Loading analytics...</p>
            `;
            dashboardSection.insertBefore(loader, dashboardSection.firstChild);
        }
    }
}

/**
 * Hide loading state for analytics
 */
function hideAnalyticsLoading() {
    const loader = document.querySelector('.analytics-loader');
    if (loader) {
        loader.remove();
    }
}

/**
 * Show error state for analytics
 */
function showAnalyticsError() {
    const dashboardSection = document.querySelector('.dashboard-section');
    if (dashboardSection) {
        const existingError = dashboardSection.querySelector('.analytics-error');
        if (!existingError) {
            const error = document.createElement('div');
            error.className = 'analytics-error';
            error.innerHTML = `
                <div style="background: #FFEBEE; color: #F44336; padding: 16px; border-radius: 8px; border-left: 4px solid #F44336;">
                    <strong>Unable to load analytics</strong><br>
                    Please make sure the Flask server is running at ${API_BASE_URL}
                </div>
            `;
            dashboardSection.insertBefore(error, dashboardSection.firstChild);
        }
    }
}

/**
 * Initialize all charts on page load
 */
function initializeCharts() {
    // Destroy existing charts before creating new ones to prevent "canvas already in use" errors
    if (mealChart) {
        mealChart.destroy();
        mealChart = null;
    }
    if (categoryChart) {
        categoryChart.destroy();
        categoryChart = null;
    }
    if (sectionChart) {
        sectionChart.destroy();
        sectionChart = null;
    }
    if (distributionChart) {
        distributionChart.destroy();
        distributionChart = null;
    }
    if (trendChart) {
        trendChart.destroy();
        trendChart = null;
    }
    
    // ONLY initialize charts if real data is available
    // DO NOT use fallback/fake data for production
    
    // Chart 1: Average Waste by Meal (only if data exists)
    if (MEAL_CHART_DATA && MEAL_CHART_DATA.labels && MEAL_CHART_DATA.data) {
        const mealCtx = document.getElementById('mealChart');
        if (mealCtx) {
            mealChart = new Chart(mealCtx.getContext('2d'), {
                type: 'bar',
                data: {
                    labels: MEAL_CHART_DATA.labels,
                    datasets: [{
                        label: 'Average Waste (kg)',
                        data: MEAL_CHART_DATA.data,
                        backgroundColor: [
                            'rgba(33, 150, 243, 0.8)',
                            'rgba(76, 175, 80, 0.8)',
                            'rgba(255, 152, 0, 0.8)',
                            'rgba(244, 67, 54, 0.8)'
                        ],
                        borderColor: [
                            'rgb(33, 150, 243)',
                            'rgb(76, 175, 80)',
                            'rgb(255, 152, 0)',
                            'rgb(244, 67, 54)'
                        ],
                        borderWidth: 2,
                        borderRadius: 8
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: true,
                    plugins: {
                        legend: {
                            display: true,
                            position: 'bottom'
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            ticks: {
                                callback: function(value) {
                                    return value + ' kg';
                                }
                            }
                        }
                    }
                }
            });
        }
    } else {
        // Hide meal chart if no data
        const mealContainer = document.querySelector('.chart-container:has(#mealChart)');
        if (mealContainer) {
            mealContainer.style.display = 'none';
        }
    }

    // Chart 2: Average Waste by Food Category (only if data exists)
    if (CATEGORY_CHART_DATA && CATEGORY_CHART_DATA.labels && CATEGORY_CHART_DATA.data) {
        const categoryCtx = document.getElementById('categoryChart');
        if (categoryCtx) {
            categoryChart = new Chart(categoryCtx.getContext('2d'), {
                type: 'bar',
                data: {
                    labels: CATEGORY_CHART_DATA.labels,
                    datasets: [{
                        label: 'Average Waste (kg)',
                        data: CATEGORY_CHART_DATA.data,
                        backgroundColor: 'rgba(76, 175, 80, 0.8)',
                        borderColor: 'rgb(76, 175, 80)',
                        borderWidth: 2,
                        borderRadius: 8
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: true,
                    plugins: {
                        legend: {
                            display: true,
                            position: 'bottom'
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            ticks: {
                                callback: function(value) {
                                    return value + ' kg';
                                }
                            }
                        }
                    }
                }
            });
        }
    } else {
        // Hide category chart if no data
        const categoryContainer = document.querySelector('.chart-container:has(#categoryChart)');
        if (categoryContainer) {
            categoryContainer.style.display = 'none';
        }
    }

    // Chart 3: Average Waste by Canteen Section (only if data exists)
    if (SECTION_CHART_DATA && SECTION_CHART_DATA.labels && SECTION_CHART_DATA.data) {
        const sectionCtx = document.getElementById('sectionChart');
        if (sectionCtx) {
            sectionChart = new Chart(sectionCtx.getContext('2d'), {
                type: 'radar',
                data: {
                    labels: SECTION_CHART_DATA.labels,
                    datasets: [{
                        label: 'Average Waste (kg)',
                        data: SECTION_CHART_DATA.data,
                        borderColor: 'rgb(33, 150, 243)',
                        backgroundColor: 'rgba(33, 150, 243, 0.2)',
                        borderWidth: 2,
                        pointBackgroundColor: 'rgb(33, 150, 243)',
                        pointBorderColor: '#fff',
                        pointBorderWidth: 2
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: true,
                    plugins: {
                        legend: {
                            display: true,
                            position: 'bottom'
                        }
                    },
                    scales: {
                        r: {
                            beginAtZero: true,
                            ticks: {
                                callback: function(value) {
                                    return value + ' kg';
                                }
                            }
                        }
                    }
                }
            });
        }
    } else {
        // Hide section chart if no data
        const sectionContainer = document.querySelector('.chart-container:has(#sectionChart)');
        if (sectionContainer) {
            sectionContainer.style.display = 'none';
        }
    }

    // Chart 4: Waste Level Distribution (only if data exists)
    if (DISTRIBUTION_CHART_DATA && DISTRIBUTION_CHART_DATA.labels && DISTRIBUTION_CHART_DATA.data) {
        const distributionCtx = document.getElementById('distributionChart');
        if (distributionCtx) {
            distributionChart = new Chart(distributionCtx.getContext('2d'), {
                type: 'doughnut',
                data: {
                    labels: DISTRIBUTION_CHART_DATA.labels,
                    datasets: [{
                        data: DISTRIBUTION_CHART_DATA.data,
                        backgroundColor: [
                            'rgba(76, 175, 80, 0.8)',
                            'rgba(255, 152, 0, 0.8)',
                            'rgba(244, 67, 54, 0.8)'
                        ],
                        borderColor: [
                            'rgb(76, 175, 80)',
                            'rgb(255, 152, 0)',
                            'rgb(244, 67, 54)'
                        ],
                        borderWidth: 2
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: true,
                    plugins: {
                        legend: {
                            display: true,
                            position: 'bottom'
                        }
                    }
                }
            });
        }
    } else {
        // Hide distribution chart if no data
        const distributionContainer = document.querySelector('.chart-container:has(#distributionChart)');
        if (distributionContainer) {
            distributionContainer.style.display = 'none';
        }
    }

    setupTrendToggle();
    renderTrendChart();
}

function getValidTrendData() {
    if (!Array.isArray(WASTE_TREND_DATA)) {
        return [];
    }

    return WASTE_TREND_DATA
        .filter(item => item && item.date &&
            Number.isFinite(Number(item.average_waste)) &&
            Number.isFinite(Number(item.total_waste)) &&
            Number.isFinite(Number(item.records)) &&
            !Number.isNaN(new Date(item.date).getTime()))
        .sort((a, b) => new Date(a.date) - new Date(b.date));
}

function setupTrendToggle() {
    const buttons = document.querySelectorAll('.trend-toggle-btn');
    buttons.forEach(button => {
        button.addEventListener('click', function() {
            const mode = this.getAttribute('data-trend-mode');
            if (!mode) {
                return;
            }
            TREND_VIEW = mode;
            buttons.forEach(btn => btn.classList.toggle('active', btn === this));
            renderTrendChart();
        });
    });
}

function renderTrendChart() {
    const trendCtx = document.getElementById('trendChart');
    const trendContainer = document.querySelector('.trend-chart-container');
    const titleElement = document.getElementById('trendChartTitle');

    if (!trendCtx || !trendContainer) {
        return;
    }

    const trendError = trendContainer.querySelector('.trend-error');
    if (trendError) {
        trendError.remove();
    }

    const validTrend = getValidTrendData();
    if (!validTrend.length) {
        const error = document.createElement('div');
        error.className = 'trend-error';
        error.textContent = 'Unable to load waste trend.';
        trendContainer.appendChild(error);
        return;
    }

    const recordsLabel = document.getElementById('trendRecordsLabel');
    if (recordsLabel) {
        const totalRecords = validTrend.reduce((sum, item) => sum + (Number(item.records) || 0), 0);
        recordsLabel.textContent = `Records analyzed: ${totalRecords}`;
    }

    const titleText = TREND_VIEW === 'total'
        ? '📈 Total Food Waste Over Time'
        : '📈 Average Waste Over Time';
    if (titleElement) {
        titleElement.textContent = titleText;
    }

    const yKey = TREND_VIEW === 'total' ? 'total_waste' : 'average_waste';
    const yLabel = TREND_VIEW === 'total' ? 'Total Waste (kg)' : 'Average Waste (kg)';

    if (trendChart) {
        trendChart.destroy();
    }

    trendChart = new Chart(trendCtx.getContext('2d'), {
        type: 'line',
        data: {
            labels: validTrend.map(item => item.date),
            datasets: [{
                label: yLabel,
                data: validTrend.map(item => Number(item[yKey])),
                borderColor: '#2563eb',
                backgroundColor: 'rgba(37, 99, 235, 0.15)',
                borderWidth: 3,
                pointRadius: 4,
                pointHoverRadius: 6,
                fill: true,
                tension: 0.25
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            interaction: {
                intersect: false,
                mode: 'index'
            },
            plugins: {
                legend: {
                    display: true,
                    position: 'bottom'
                },
                tooltip: {
                    callbacks: {
                        title: function(context) {
                            const date = context[0]?.label || '';
                            return date;
                        },
                        label: function(context) {
                            const item = validTrend[context.dataIndex];
                            if (!item) {
                                return `${yLabel}: ${Number(context.parsed.y).toFixed(2)} kg`;
                            }
                            const formattedDate = new Date(item.date).toLocaleDateString('en-US', {
                                year: 'numeric',
                                month: 'long',
                                day: 'numeric'
                            });
                            return [
                                `${formattedDate}`,
                                `Average Waste: ${Number(item.average_waste).toFixed(2)} kg`,
                                `Total Waste: ${Number(item.total_waste).toFixed(2)} kg`,
                                `Records: ${Number(item.records)}`
                            ];
                        }
                    }
                }
            },
            scales: {
                x: {
                    title: {
                        display: true,
                        text: 'Date'
                    },
                    ticks: {
                        maxTicksLimit: 8,
                        autoSkip: true
                    }
                },
                y: {
                    beginAtZero: false,
                    title: {
                        display: true,
                        text: yLabel
                    },
                    ticks: {
                        callback: function(value) {
                            return value + ' kg';
                        }
                    }
                }
            }
        }
    });
}

// ==================== FORM HANDLING ====================

/**
 * Initialize form submission handler
 */
function initializeFormHandler() {
    const form = document.getElementById('predictionForm');
    form.addEventListener('submit', async function(e) {
        e.preventDefault();
        await handleFormSubmission(form);
    });
    
    // Load dataset values and populate dropdowns
    loadAndPopulateDatasetValues();
    
    // Initialize date input handler
    initializeDateInput();
}

/**
 * Load dataset values and populate all dropdown options
 */
async function loadAndPopulateDatasetValues() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/dataset/values`);
        if (!response.ok) {
            console.error('Failed to load dataset values');
            return;
        }
        
        const data = await response.json();
        console.log('Dataset values loaded:', data);
        
        // Populate meal dropdown
        populateDropdown('meal', data.meal);
        
        // Populate food category dropdown
        populateDropdown('category', data.food_category);
        
        // Populate canteen section dropdown
        populateDropdown('section', data.canteen_section);
        
        // Display unit price info
        displayUnitPriceInfo(data);
        
        // Show dataset context message
        displayDatasetContextMessage(data);
        
    } catch (error) {
        console.error('Error loading dataset values:', error);
    }
}

/**
 * Populate a select element with options from an array
 */
function populateDropdown(selectId, values) {
    const select = document.getElementById(selectId);
    if (!select) return;
    
    // Keep the first option (placeholder)
    const firstOption = select.querySelector('option');
    select.innerHTML = '';
    if (firstOption) {
        select.appendChild(firstOption.cloneNode(true));
    }
    
    // Add options from dataset values
    values.forEach(value => {
        const option = document.createElement('option');
        option.value = value;
        option.textContent = value;
        select.appendChild(option);
    });
}

/**
 * Display unit price information (min, max, mean)
 */
function displayUnitPriceInfo(data) {
    const priceInput = document.getElementById('price');
    if (!priceInput) return;
    
    // Set placeholder with price range
    const minPrice = data.unit_price_min;
    const maxPrice = data.unit_price_max;
    const meanPrice = data.unit_price_mean;
    
    priceInput.placeholder = `e.g., ${meanPrice.toFixed(1)} (Range: ₹${minPrice.toFixed(1)} - ₹${maxPrice.toFixed(1)})`;
    
    // Set default value to mean
    if (!priceInput.value || priceInput.value === '') {
        priceInput.value = meanPrice.toFixed(1);
    }
}

/**
 * Display dataset context message
 */
function displayDatasetContextMessage(data) {
    const contextMsg = document.getElementById('datasetContextMessage');
    if (!contextMsg) return;
    
    if (data.is_custom) {
        contextMsg.textContent = `🤖 Prediction using the WasteSense ML model with features from your uploaded dataset (${data.dataset}).`;
    } else {
        contextMsg.textContent = '🤖 Prediction using the WasteSense ML model.';
    }
}

/**
 * Initialize date input handler to auto-derive day of week, month, weekend/weekday
 */
function initializeDateInput() {
    // First, try to get the date input from HTML (new static version)
    let dateInput = document.getElementById('date');
    
    // Fall back to legacy dynamic version if not found
    if (!dateInput) {
        dateInput = document.getElementById('dateInput');
    }
    
    // Create date input if still not found (backward compatibility)
    if (!dateInput) {
        const priceGroup = document.querySelector('.form-group:has(#price)');
        if (priceGroup && priceGroup.parentNode) {
            const dateGroup = document.createElement('div');
            dateGroup.className = 'form-group';
            dateGroup.innerHTML = `
                <label for="dateInput">Date of Waste Record *</label>
                <input type="date" id="dateInput" name="date" required>
                <small class="form-hint">Automatically fills day, month, and weekday information</small>
            `;
            priceGroup.parentNode.insertBefore(dateGroup, priceGroup);
            dateInput = document.getElementById('dateInput');
        }
    }
    
    if (dateInput) {
        // Remove existing listener if any
        dateInput.removeEventListener('change', handleDateChange);
        dateInput.addEventListener('change', handleDateChange);
    }
}

/**
 * Handle date change and auto-derive day of week, month, weekend/weekday
 */
function handleDateChange(e) {
    const dateStr = e.target.value;
    if (!dateStr) return;
    
    const date = new Date(dateStr + 'T00:00:00');
    
    // Get day of week
    const daysOfWeek = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
    const dayOfWeek = daysOfWeek[date.getDay()];
    
    // Get month
    const months = ['January', 'February', 'March', 'April', 'May', 'June', 
                    'July', 'August', 'September', 'October', 'November', 'December'];
    const month = months[date.getMonth()];
    
    // Determine weekend/weekday
    const dayNumber = date.getDay();
    const weekendOrWeekday = (dayNumber === 0 || dayNumber === 6) ? 'Weekend' : 'Weekday';
    
    // Set the derived fields
    const daySelect = document.getElementById('day');
    const monthSelect = document.getElementById('month');
    const weekendSelect = document.getElementById('weekend');
    
    if (daySelect) {
        daySelect.value = dayOfWeek;
    }
    if (monthSelect) {
        monthSelect.value = month;
    }
    if (weekendSelect) {
        weekendSelect.value = weekendOrWeekday;
    }
    
    console.log(`Date: ${dateStr}, Day: ${dayOfWeek}, Month: ${month}, Type: ${weekendOrWeekday}`);
}

/**
 * Collect form data and send prediction request to API
 */
async function handleFormSubmission(form) {
    // Hide previous error/result
    hideFormError();
    hideErrorMessage();
    hidePrediction();
    
    // Collect form values
    const formData = {
        Meal: document.getElementById('meal').value,
        Canteen_Section: document.getElementById('section').value,
        Food_Category: document.getElementById('category').value,
        Day_of_Week: document.getElementById('day').value,
        Month: document.getElementById('month').value,
        Weekend_or_Weekday: document.getElementById('weekend').value,
        Unit_Price_per_kg: parseFloat(document.getElementById('price').value)
    };
    
    // Validate form data
    const validationError = validateFormData(formData);
    if (validationError) {
        showFormError(validationError);
        return;
    }
    
    // Show loading indicator and disable submit button
    showLoadingIndicator();
    disableSubmitButton();
    
    try {
        // Send request to API
        const response = await fetch(API_PREDICT_ENDPOINT, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(formData)
        });
        
        // Handle response
        if (!response.ok) {
            const errorData = await response.json();
            showErrorMessage('API Error: ' + (errorData.error || 'Unknown error'));
            return;
        }
        
        const result = await response.json();
        
        // Display prediction result
        displayPredictionResult(result, formData);
        
        // Save to history
        addToHistory(result, formData);
        
    } catch (error) {
        console.error('Error:', error);
        showErrorMessage('Failed to connect to API. Make sure the Flask server is running at ' + API_BASE_URL);
    } finally {
        // Hide loading indicator and enable submit button
        hideLoadingIndicator();
        enableSubmitButton();
    }
}

/**
 * Validate form data and return error message if invalid
 */
function validateFormData(data) {
    // Check Meal
    if (!data.Meal || data.Meal === '') {
        return '❌ Please select a Meal.';
    }
    
    // Check Canteen Section
    if (!data.Canteen_Section || data.Canteen_Section === '') {
        return '❌ Please select a Canteen Section.';
    }
    
    // Check Food Category
    if (!data.Food_Category || data.Food_Category === '') {
        return '❌ Please select a Food Category.';
    }
    
    // Check Day of Week
    if (!data.Day_of_Week || data.Day_of_Week === '') {
        return '❌ Please select a Day of Week.';
    }
    
    // Check Month
    if (!data.Month || data.Month === '') {
        return '❌ Please select a Month.';
    }
    
    // Check Weekend/Weekday
    if (!data.Weekend_or_Weekday || data.Weekend_or_Weekday === '') {
        return '❌ Please select a Day Type (Weekday/Weekend).';
    }
    
    // Check Unit Price
    if (isNaN(data.Unit_Price_per_kg) || data.Unit_Price_per_kg === '') {
        return '❌ Please enter a valid Unit Price per kg.';
    }
    
    // Validate price is not negative
    if (data.Unit_Price_per_kg < 0) {
        return '❌ Unit Price must be greater than or equal to 0.';
    }
    
    return null; // No errors
}

// ==================== PREDICTION RESULT DISPLAY ====================

/**
 * Display the prediction result
 */
function displayPredictionResult(prediction, formData) {
    const resultCard = document.getElementById('resultCard');
    const predictionElement = document.getElementById('resultPrediction');
    const confidenceElement = document.getElementById('resultConfidence');
    const timeElement = document.getElementById('resultTime');
    const confidenceFill = document.getElementById('confidenceFill');
    
    // Extract values
    const wasteLevelKey = prediction.prediction.toLowerCase();
    const confidence = parseFloat(prediction.confidence);
    
    // Set content
    predictionElement.textContent = prediction.prediction;
    confidenceElement.textContent = confidence.toFixed(2) + '%';
    
    // Format timestamp
    const now = new Date();
    const timeString = now.toLocaleString();
    timeElement.textContent = timeString;
    
    // Update confidence bar
    confidenceFill.style.width = confidence + '%';
    
    // Set color class based on prediction
    resultCard.classList.remove('low', 'moderate', 'high');
    resultCard.classList.add(wasteLevelKey);
    
    // Display explainability if available
    displayExplainability(prediction);
    
    // Show result card
    resultCard.classList.remove('result-hidden');
    
    // Scroll to result
    resultCard.scrollIntoView({ behavior: 'smooth', block: 'center' });
}

/**
 * Display explainability information (key factors and explanation)
 */
function displayExplainability(prediction) {
    const explainabilitySection = document.getElementById('explainabilitySection');
    const keyFactorsContainer = document.getElementById('keyFactorsContainer');
    const explanationText = document.getElementById('explanationText');
    
    // Check if explainability data is available
    if (!prediction.key_factors || !prediction.explanation) {
        explainabilitySection.style.display = 'none';
        return;
    }
    
    // Display key factors
    keyFactorsContainer.innerHTML = '';
    
    if (prediction.key_factors && prediction.key_factors.length > 0) {
        prediction.key_factors.forEach(factor => {
            const factorElement = document.createElement('div');
            factorElement.className = 'key-factor';
            
            const name = document.createElement('div');
            name.className = 'key-factor-name';
            name.textContent = factor.feature.replace(/_/g, ' ');
            
            const barContainer = document.createElement('div');
            barContainer.className = 'key-factor-bar';
            
            const fill = document.createElement('div');
            fill.className = 'key-factor-fill';
            fill.style.width = factor.importance + '%';
            
            barContainer.appendChild(fill);
            
            const percentage = document.createElement('div');
            percentage.className = 'key-factor-percentage';
            percentage.textContent = factor.importance.toFixed(1) + '%';
            
            factorElement.appendChild(name);
            factorElement.appendChild(barContainer);
            factorElement.appendChild(percentage);
            
            keyFactorsContainer.appendChild(factorElement);
        });
    }
    
    // Display explanation
    if (prediction.explanation) {
        explanationText.textContent = prediction.explanation;
    } else {
        explanationText.textContent = 'Additional explanation is currently unavailable.';
    }
    
    // Show explainability section
    explainabilitySection.style.display = 'block';
}

/**
 * Close prediction result card
 */
function closePrediction() {
    document.getElementById('resultCard').classList.add('result-hidden');
}

// ==================== HISTORY MANAGEMENT ====================

/**
 * Add prediction to browser storage history
 */
function addToHistory(prediction, formData) {
    let history = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
    
    // Get current dataset info
    let dataset = 'Default Dataset';
    if (ANALYTICS_DATA && ANALYTICS_DATA.dataset_info) {
        if (ANALYTICS_DATA.dataset_info.is_custom) {
            dataset = ANALYTICS_DATA.dataset_info.filename;
        }
    }
    
    // Create history entry
    const entry = {
        timestamp: new Date().toLocaleString(),
        dataset: dataset,
        meal: formData.Meal,
        category: formData.Food_Category,
        section: formData.Canteen_Section,
        prediction: prediction.prediction,
        confidence: parseFloat(prediction.confidence).toFixed(2)
    };
    
    // Add to history (keep last 100 entries)
    history.unshift(entry);
    if (history.length > 100) {
        history = history.slice(0, 100);
    }
    
    // Save to localStorage
    localStorage.setItem(STORAGE_KEY, JSON.stringify(history));
    
    // Update UI
    displayHistory();
}

/**
 * Display prediction history table
 */
function displayHistory() {
    const history = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
    const historyTable = document.getElementById('historyTable');
    const historyTableBody = document.getElementById('historyTableBody');
    const emptyState = document.getElementById('emptyHistoryState');
    
    if (history.length === 0) {
        historyTable.style.display = 'none';
        emptyState.style.display = 'block';
    } else {
        // Show table, hide empty state
        historyTable.style.display = 'table';
        emptyState.style.display = 'none';
        
        // Clear previous rows
        historyTableBody.innerHTML = '';
        
        // Add rows (newest first)
        history.forEach(entry => {
            const row = document.createElement('tr');
            const predictionClass = entry.prediction.toLowerCase();
            
            row.innerHTML = `
                <td>${entry.timestamp}</td>
                <td><small>${entry.dataset || 'Default Dataset'}</small></td>
                <td>${entry.meal}</td>
                <td>${entry.category}</td>
                <td>${entry.section}</td>
                <td><span class="prediction-badge ${predictionClass}">${entry.prediction}</span></td>
                <td>${entry.confidence}%</td>
            `;
            
            historyTableBody.appendChild(row);
        });
    }
    
    // Update history statistics
    updateHistoryStatistics(history);
}

/**
 * Update history statistics (Total, High Waste, Average Confidence)
 */
function updateHistoryStatistics(history) {
    const totalElement = document.getElementById('statTotalPredictions');
    const highWasteElement = document.getElementById('statHighWaste');
    const avgConfidenceElement = document.getElementById('statAvgConfidence');
    
    if (!history || history.length === 0) {
        if (totalElement) totalElement.textContent = '0';
        if (highWasteElement) highWasteElement.textContent = '0';
        if (avgConfidenceElement) avgConfidenceElement.textContent = '--';
        return;
    }
    
    // Calculate Total Predictions
    const totalPredictions = history.length;
    if (totalElement) {
        totalElement.textContent = totalPredictions;
    }
    
    // Calculate High Waste Predictions
    const highWastePredictions = history.filter(entry => entry.prediction === 'HIGH').length;
    if (highWasteElement) {
        highWasteElement.textContent = highWastePredictions;
    }
    
    // Calculate Average Confidence
    const totalConfidence = history.reduce((sum, entry) => sum + parseFloat(entry.confidence), 0);
    const avgConfidence = (totalConfidence / totalPredictions).toFixed(2);
    if (avgConfidenceElement) {
        avgConfidenceElement.textContent = avgConfidence + '%';
    }
}

/**
 * Clear all history
 */
function clearHistory() {
    if (confirm('Are you sure you want to clear all prediction history?')) {
        localStorage.removeItem(STORAGE_KEY);
        displayHistory();
    }
}

// ==================== UI STATE HELPERS ====================

/**
 * Show loading indicator
 */
function showLoadingIndicator() {
    document.getElementById('loadingIndicator').style.display = 'flex';
}

/**
 * Hide loading indicator
 */
function hideLoadingIndicator() {
    document.getElementById('loadingIndicator').style.display = 'none';
}

/**
 * Disable submit button and change text
 */
function disableSubmitButton() {
    const submitBtn = document.getElementById('submitBtn');
    const submitBtnText = document.getElementById('submitBtnText');
    if (submitBtn) {
        submitBtn.disabled = true;
        if (submitBtnText) {
            submitBtnText.textContent = 'Analyzing...';
        }
    }
}

/**
 * Enable submit button and restore text
 */
function enableSubmitButton() {
    const submitBtn = document.getElementById('submitBtn');
    const submitBtnText = document.getElementById('submitBtnText');
    if (submitBtn) {
        submitBtn.disabled = false;
        if (submitBtnText) {
            submitBtnText.textContent = 'ANALYZE WASTE';
        }
    }
}

/**
 * Show form error message
 */
function showFormError(message) {
    const errorDiv = document.getElementById('formError');
    errorDiv.textContent = message;
    errorDiv.style.display = 'block';
}

/**
 * Hide form error message
 */
function hideFormError() {
    document.getElementById('formError').style.display = 'none';
}

/**
 * Show API error message
 */
function showErrorMessage(message) {
    const errorDiv = document.getElementById('errorMessage');
    errorDiv.textContent = message;
    errorDiv.style.display = 'block';
}

/**
 * Hide API error message
 */
function hideErrorMessage() {
    document.getElementById('errorMessage').style.display = 'none';
}

/**
 * Hide prediction result
 */
function hidePrediction() {
    document.getElementById('resultCard').classList.add('result-hidden');
}

// ==================== NAVIGATION SCROLL ====================

/**
 * Initialize smooth scroll navigation with active highlighting
 */
function initializeNavigation() {
    const navButtons = document.querySelectorAll('.nav-btn');
    
    navButtons.forEach(button => {
        button.addEventListener('click', function() {
            const sectionId = this.getAttribute('data-scroll');
            const section = document.getElementById(sectionId);
            
            if (section) {
                section.scrollIntoView({ behavior: 'smooth' });
                // Update active button
                updateActiveNavButton(sectionId);
            }
        });
    });
    
    // Update active button on scroll
    window.addEventListener('scroll', updateActiveNavButtonOnScroll);
}

/**
 * Update active navigation button
 */
function updateActiveNavButton(sectionId) {
    const navButtons = document.querySelectorAll('.nav-btn');
    navButtons.forEach(button => {
        if (button.getAttribute('data-scroll') === sectionId) {
            button.classList.add('active');
        } else {
            button.classList.remove('active');
        }
    });
}

/**
 * Update active nav button based on scroll position
 */
function updateActiveNavButtonOnScroll() {
    const sections = document.querySelectorAll('.section');
    let currentSection = null;
    
    sections.forEach(section => {
        const rect = section.getBoundingClientRect();
        // Check if section is in view (with some tolerance)
        if (rect.top <= window.innerHeight / 2 && rect.bottom >= window.innerHeight / 2) {
            currentSection = section.id;
        }
    });
    
    if (currentSection) {
        updateActiveNavButton(currentSection);
    }
}

// ==================== INITIALIZATION ====================

/**
 * Initialize all components on page load
 */
document.addEventListener('DOMContentLoaded', async function() {
    // Show loading indicator
    showAnalyticsLoading();
    
    // Fetch real analytics data first
    const analyticsLoaded = await fetchAnalytics();
    
    // Hide loading indicator
    hideAnalyticsLoading();
    
    // Initialize charts ONLY if real data was loaded
    if (analyticsLoaded) {
        initializeCharts();
    } else {
        console.warn('⚠ Analytics data not available, charts will not be initialized');
    }
    
    // Initialize form handling
    initializeFormHandler();
    
    // Initialize navigation
    initializeNavigation();
    
    // Initialize reset dataset button
    const resetBtn = document.getElementById('resetDatasetBtn');
    if (resetBtn) {
        resetBtn.addEventListener('click', resetDataset);
    }
    
    // Initialize ML Analyze button
    const mlAnalyzeBtn = document.getElementById('mlAnalyzeBtn');
    if (mlAnalyzeBtn) {
        mlAnalyzeBtn.addEventListener('click', scrollToPredictSection);
    }
    
    // Load and display history
    displayHistory();
    
    console.log('✅ WasteSense AI Frontend initialized');
    console.log('API Base URL:', API_BASE_URL);
    console.log('API Predict Endpoint:', API_PREDICT_ENDPOINT);
    console.log('Analytics Endpoint:', API_ANALYTICS_ENDPOINT);
    if (analyticsLoaded) {
        console.log('✓ Real analytics data loaded and charts initialized');
    } else {
        console.log('⚠ Analytics data unavailable - charts were not initialized');
    }
    
    // Add Escape key support to close prediction results
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape') {
            const resultCard = document.getElementById('resultCard');
            if (resultCard && !resultCard.classList.contains('result-hidden')) {
                closePrediction();
            }
        }
    });
});

// ==================== UTILITY FUNCTIONS ====================

/**
 * Get prediction confidence color (for future enhancements)
 */
function getConfidenceColor(confidence) {
    if (confidence >= 70) return '#4CAF50';      // Green
    if (confidence >= 50) return '#FF9800';      // Orange
    return '#F44336';                            // Red
}

/**
 * Format waste level for display
 */
function formatWasteLevel(level) {
    const levels = {
        'LOW': '🟢 Low Waste',
        'MODERATE': '🟠 Moderate Waste',
        'HIGH': '🔴 High Waste'
    };
    return levels[level] || level;
}

/**
 * Scroll to predict section (for ML Analyze button)
 */
function scrollToPredictSection() {
    const predictSection = document.getElementById('predict');
    if (predictSection) {
        predictSection.scrollIntoView({ behavior: 'smooth' });
    }
}

// ==================== CSV UPLOAD & COLUMN DETECTION ====================

/**
 * Global state for uploaded datasets
 */
let CURRENT_DATASET = {
    id: null,
    filename: null,
    rows: 0,
    columns: 0,
    columnNames: [],
    preview: [],
    detectedSchema: {},
    mapping: null
};

/**
 * Initialize CSV upload UI
 */
function initializeUploadUI() {
    const uploadBox = document.getElementById('uploadBox');
    const csvFileInput = document.getElementById('csvFileInput');
    const uploadBtn = document.getElementById('uploadBtn');
    const columnMappingForm = document.getElementById('columnMappingForm');
    
    if (!uploadBox || !csvFileInput) return;
    
    // Handle drag and drop
    uploadBox.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadBox.classList.add('drag-over');
    });
    
    uploadBox.addEventListener('dragleave', () => {
        uploadBox.classList.remove('drag-over');
    });
    
    uploadBox.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadBox.classList.remove('drag-over');
        if (e.dataTransfer.files.length > 0) {
            csvFileInput.files = e.dataTransfer.files;
            onFileSelected();
        }
    });
    
    // Handle file input change
    csvFileInput.addEventListener('change', onFileSelected);
    
    // Handle upload button
    if (uploadBtn) {
        uploadBtn.addEventListener('click', uploadCSV);
    }
    
    // Handle column mapping form submission (only once)
    if (columnMappingForm) {
        columnMappingForm.addEventListener('submit', confirmMapping);
    }
}

/**
 * Handle file selection
 */
function onFileSelected() {
    const csvFileInput = document.getElementById('csvFileInput');
    const uploadBox = document.getElementById('uploadBox');
    const fileInfoBox = document.getElementById('fileInfoBox');
    
    if (csvFileInput.files.length === 0) return;
    
    const file = csvFileInput.files[0];
    
    // Validate file type
    if (!file.name.endsWith('.csv')) {
        showUploadError('Please select a CSV file');
        return;
    }
    
    // Show file info
    const fileSize = (file.size / 1024).toFixed(2);
    document.getElementById('selectedFileName').textContent = file.name;
    document.getElementById('selectedFileSize').textContent = `File size: ${fileSize} KB`;
    
    uploadBox.style.display = 'none';
    fileInfoBox.style.display = 'flex';
}

/**
 * Upload CSV and detect columns
 */
async function uploadCSV() {
    const csvFileInput = document.getElementById('csvFileInput');
    const fileInfoBox = document.getElementById('fileInfoBox');
    const loadingBox = document.getElementById('uploadLoadingBox');
    
    if (csvFileInput.files.length === 0) {
        showUploadError('No file selected');
        return;
    }
    
    const file = csvFileInput.files[0];
    
    // Show loading state
    fileInfoBox.style.display = 'none';
    loadingBox.style.display = 'block';
    
    try {
        const formData = new FormData();
        formData.append('file', file);
        
        const response = await fetch(`${API_BASE_URL}/api/upload-csv`, {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Upload failed');
        }
        
        const data = await response.json();
        
        // Store dataset info
        CURRENT_DATASET.id = data.dataset_id;
        CURRENT_DATASET.filename = data.filename;
        CURRENT_DATASET.rows = data.rows;
        CURRENT_DATASET.columns = data.columns;
        CURRENT_DATASET.columnNames = data.column_names;
        CURRENT_DATASET.preview = data.preview;
        CURRENT_DATASET.detectedSchema = data.detected_schema;
        
        // Show success state briefly
        loadingBox.style.display = 'none';
        const successBox = document.getElementById('uploadSuccessBox');
        if (successBox) {
            successBox.style.display = 'block';
            document.getElementById('uploadSuccessMessage').textContent = `✅ "${data.filename}" uploaded successfully!`;
            document.getElementById('uploadSuccessDetails').textContent = `Detected ${data.rows} records with ${data.columns} columns`;
            
            // Transition to schema detection after brief pause
            setTimeout(() => {
                successBox.style.display = 'none';
                displayDetectedSchema(data);
            }, 1500);
        } else {
            displayDetectedSchema(data);
        }
        
    } catch (error) {
        console.error('Upload error:', error);
        loadingBox.style.display = 'none';
        showUploadError(error.message);
    }
}

/**
 * Display detected schema and mapping UI
 */
function displayDetectedSchema(data) {
    const schemaSection = document.getElementById('schema');
    const uploadSection = document.getElementById('upload');
    
    // Update dataset info
    document.getElementById('schemaFilename').textContent = data.filename;
    document.getElementById('schemaRows').textContent = data.rows.toLocaleString();
    document.getElementById('schemaColumns').textContent = data.columns;
    
    // Display detected columns as cards
    displayDetectedColumnsGrid(data.detected_schema);
    
    // Build column mapping form
    buildColumnMappingForm(data.column_names, data.detected_schema);
    
    // Display data preview
    displayDataPreview(data.column_names, data.preview);
    
    // Show schema section
    uploadSection.style.display = 'none';
    schemaSection.style.display = 'block';
    
    // Scroll to schema section
    setTimeout(() => {
        schemaSection.scrollIntoView({ behavior: 'smooth' });
    }, 100);
}

/**
 * Display detected columns as cards
 */
function displayDetectedColumnsGrid(detectedSchema) {
    const grid = document.getElementById('detectedColumnsGrid');
    grid.innerHTML = '';
    
    const semanticFields = [
        { key: 'waste_amount', label: 'Waste Amount', required: true },
        { key: 'date', label: 'Date', required: false },
        { key: 'meal', label: 'Meal', required: false },
        { key: 'food_category', label: 'Food Category', required: false },
        { key: 'canteen_section', label: 'Canteen Section', required: false },
        { key: 'unit_price', label: 'Unit Price', required: false },
        { key: 'cost_loss', label: 'Cost Loss', required: false }
    ];
    
    semanticFields.forEach(field => {
        const detection = detectedSchema[field.key];
        if (!detection) return;
        
        const card = document.createElement('div');
        card.className = 'detected-column-card';
        
        let confidenceClass = 'confidence-low';
        let confidenceText = '❌ Not Detected';
        
        if (detection.column) {
            if (detection.confidence >= 0.9) {
                confidenceClass = 'confidence-high';
                confidenceText = '✅ High';
            } else if (detection.confidence >= 0.75) {
                confidenceClass = 'confidence-medium';
                confidenceText = '⚠️ Medium';
            }
        }
        
        card.innerHTML = `
            <h4>${field.label} ${field.required ? '*' : ''}</h4>
            ${detection.column ? `
                <div class="detected-column-field">
                    <span class="detected-column-label">Column:</span>
                    <span class="detected-column-value">${detection.column}</span>
                </div>
                <div class="confidence-badge ${confidenceClass}">
                    ${confidenceText} (${(detection.confidence * 100).toFixed(0)}%)
                </div>
            ` : `
                <div class="detected-column-field">
                    <span class="not-detected">Not detected in CSV</span>
                </div>
            `}
        `;
        
        grid.appendChild(card);
    });
}

/**
 * Build column mapping form with dropdowns
 */
/**
 * Build column mapping form with dropdowns
 */
function buildColumnMappingForm(columnNames, detectedSchema) {
    const container = document.getElementById('mappingFieldsContainer');
    container.innerHTML = '';
    
    const semanticFields = [
        { key: 'waste_amount', label: 'Waste Amount', required: true },
        { key: 'date', label: 'Date', required: false },
        { key: 'meal', label: 'Meal', required: false },
        { key: 'food_category', label: 'Food Category', required: false },
        { key: 'canteen_section', label: 'Canteen Section', required: false },
        { key: 'unit_price', label: 'Unit Price', required: false },
        { key: 'cost_loss', label: 'Cost Loss', required: false }
    ];
    
    // DEBUG: Log detected schema
    console.log('Building form with detected schema:', detectedSchema);
    console.log('Available columns:', columnNames);
    
    semanticFields.forEach(field => {
        const detection = detectedSchema[field.key];
        if (!detection) {
            console.warn(`No detection result for field: ${field.key}`);
            return;
        }
        
        const fieldDiv = document.createElement('div');
        fieldDiv.className = 'mapping-field';
        
        const label = document.createElement('label');
        label.innerHTML = field.label + (field.required ? '<span class="mapping-required"></span>' : '');
        
        const select = document.createElement('select');
        select.name = field.key;
        select.id = `select_${field.key}`;  // Add ID for easier debugging
        select.required = field.required;
        
        // Add empty/default option
        const emptyOption = document.createElement('option');
        emptyOption.value = '';
        
        if (detection.column === null) {
            emptyOption.textContent = '-- Not detected --';
            emptyOption.selected = true;
        } else {
            emptyOption.textContent = '-- Not selected --';
        }
        
        select.appendChild(emptyOption);
        
        // Add all column options
        columnNames.forEach(colName => {
            const option = document.createElement('option');
            option.value = colName;
            option.textContent = colName;
            
            // Pre-select detected column if it matches
            if (detection.column !== null && detection.column === colName) {
                option.selected = true;
                console.log(`✓ Pre-selecting "${colName}" for field "${field.key}"`);
            }
            
            select.appendChild(option);
        });
        
        // Add change listener for waste_amount to update button state
        if (field.key === 'waste_amount') {
            select.addEventListener('change', updateConfirmButtonState);
        }
        
        fieldDiv.appendChild(label);
        fieldDiv.appendChild(select);
        container.appendChild(fieldDiv);
    });
    
    // Update button state after form is built
    updateConfirmButtonState();
    
    // DEBUG: Log final dropdown states
    console.log('Form built. Current dropdown states:');
    semanticFields.forEach(field => {
        const select = document.getElementById(`select_${field.key}`);
        if (select) {
            console.log(`  ${field.key}: "${select.value}"`);
        }
    });
}

/**
 * Update confirm button state
 */
function updateConfirmButtonState() {
    const wasteSelect = document.querySelector('select[name="waste_amount"]');
    const confirmBtn = document.getElementById('confirmMappingBtn');
    
    if (!wasteSelect || !confirmBtn) return;
    
    confirmBtn.disabled = !wasteSelect.value;
}

/**
 * Confirm column mapping
 */
async function confirmMapping(e) {
    e.preventDefault();
    
    if (!CURRENT_DATASET.id) {
        showMappingError('No dataset loaded. Please upload a CSV file first.');
        return;
    }
    
    const confirmBtn = document.getElementById('confirmMappingBtn');
    const originalText = confirmBtn.textContent;
    
    try {
        // Collect mapping from form fields
        const mapping = {
            dataset_id: CURRENT_DATASET.id,
            waste_amount: document.getElementById('select_waste_amount')?.value || '',
            date: document.getElementById('select_date')?.value || null,
            meal: document.getElementById('select_meal')?.value || null,
            food_category: document.getElementById('select_food_category')?.value || null,
            canteen_section: document.getElementById('select_canteen_section')?.value || null,
            unit_price: document.getElementById('select_unit_price')?.value || null,
            cost_loss: document.getElementById('select_cost_loss')?.value || null
        };
        
        // Remove null values for cleaner payload
        Object.keys(mapping).forEach(key => {
            if (mapping[key] === '' || mapping[key] === null) {
                mapping[key] = null;
            }
        });
        
        // DEBUG: Log mapping before sending
        console.log('=== MAPPING CONFIRMATION DEBUG ===');
        console.log('Detected mapping:', CURRENT_DATASET.detectedSchema);
        console.log('Current form values:', mapping);
        console.log('Dataset ID:', CURRENT_DATASET.id);
        console.log('Payload being sent:', JSON.stringify(mapping, null, 2));
        console.log('===================================');
        
        // Validate waste_amount is selected
        if (!mapping.waste_amount) {
            showMappingError('❌ Waste Amount column is required. Please select a column.');
            return;
        }
        
        // Show loading state
        confirmBtn.disabled = true;
        confirmBtn.textContent = 'Confirming...';
        
        // Send to backend
        const response = await fetch(`${API_BASE_URL}/api/dataset/confirm`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(mapping)
        });
        
        console.log('Backend response status:', response.status);
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || 'Confirmation failed');
        }
        
        const data = await response.json();
        console.log('Backend response:', data);
        
        // Store confirmed mapping
        CURRENT_DATASET.mapping = data.mapping;
        
        // Show success message
        showMappingSuccess('✅ Dataset mapping confirmed successfully! Your dataset is ready for analysis.');
        
        // Refresh analytics with the new dataset
        console.log('Refreshing analytics with confirmed dataset...');
        await fetchAnalytics();
        
        // Reset form after success
        setTimeout(() => {
            confirmBtn.textContent = originalText;
            confirmBtn.disabled = false;
        }, 2000);
        
    } catch (error) {
        console.error('Confirmation error:', error);
        showMappingError(`❌ Mapping confirmation failed: ${error.message}`);
        
        // Reset button
        confirmBtn.disabled = false;
        confirmBtn.textContent = originalText;
    }
}

/**
 * Show mapping error message
 */
function showMappingError(message) {
    // Create or update error display
    let errorDiv = document.getElementById('mappingErrorBox');
    
    if (!errorDiv) {
        errorDiv = document.createElement('div');
        errorDiv.id = 'mappingErrorBox';
        errorDiv.className = 'mapping-error';
        const container = document.getElementById('mappingFieldsContainer');
        if (container && container.parentNode) {
            container.parentNode.insertBefore(errorDiv, container);
        }
    }
    
    errorDiv.innerHTML = message;
    errorDiv.style.display = 'block';
    
    // Auto-hide after 5 seconds
    setTimeout(() => {
        errorDiv.style.display = 'none';
    }, 5000);
}

/**
 * Show mapping success message
 */
function showMappingSuccess(message) {
    let successDiv = document.getElementById('mappingSuccessBox');
    
    if (!successDiv) {
        successDiv = document.createElement('div');
        successDiv.id = 'mappingSuccessBox';
        successDiv.className = 'mapping-success';
        const container = document.getElementById('mappingFieldsContainer');
        if (container && container.parentNode) {
            container.parentNode.insertBefore(successDiv, container);
        }
    }
    
    successDiv.innerHTML = message;
    successDiv.style.display = 'block';
}

/**
 * Display data preview table
 */
function displayDataPreview(columnNames, preview) {
    const thead = document.getElementById('previewTableHead');
    const tbody = document.getElementById('previewTableBody');
    
    // Clear existing content
    thead.innerHTML = '';
    tbody.innerHTML = '';
    
    // Build header
    const headerRow = document.createElement('tr');
    columnNames.forEach(colName => {
        const th = document.createElement('th');
        th.textContent = colName;
        headerRow.appendChild(th);
    });
    thead.appendChild(headerRow);
    
    // Build body rows
    preview.forEach(row => {
        const tr = document.createElement('tr');
        columnNames.forEach(colName => {
            const td = document.createElement('td');
            td.textContent = row[colName] ?? '-';
            tr.appendChild(td);
        });
        tbody.appendChild(tr);
    });
}

/**
 * Show upload error
 */
function showUploadError(message) {
    const errorBox = document.getElementById('uploadErrorBox');
    const errorMsg = document.getElementById('uploadErrorMessage');
    const uploadBox = document.getElementById('uploadBox');
    const fileInfoBox = document.getElementById('fileInfoBox');
    const loadingBox = document.getElementById('uploadLoadingBox');
    
    uploadBox.style.display = 'none';
    fileInfoBox.style.display = 'none';
    loadingBox.style.display = 'none';
    
    errorMsg.textContent = message;
    errorBox.style.display = 'block';
}

/**
 * Reset upload UI
 */
function resetUpload() {
    const uploadBox = document.getElementById('uploadBox');
    const fileInfoBox = document.getElementById('fileInfoBox');
    const errorBox = document.getElementById('uploadErrorBox');
    const csvFileInput = document.getElementById('csvFileInput');
    const schemaSection = document.getElementById('schema');
    const uploadSection = document.getElementById('upload');
    
    csvFileInput.value = '';
    errorBox.style.display = 'none';
    uploadBox.style.display = 'block';
    fileInfoBox.style.display = 'none';
    
    schemaSection.style.display = 'none';
    uploadSection.style.display = 'block';
    
    CURRENT_DATASET = {
        id: null,
        filename: null,
        rows: 0,
        columns: 0,
        columnNames: [],
        preview: [],
        detectedSchema: {},
        mapping: null
    };
}

/**
 * Go back to upload from schema view
 */
function goBackToUpload() {
    const schemaSection = document.getElementById('schema');
    const uploadSection = document.getElementById('upload');
    
    schemaSection.style.display = 'none';
    uploadSection.style.display = 'block';
    uploadSection.scrollIntoView({ behavior: 'smooth' });
}

// ==================== INITIALIZATION ====================

/**
 * Initialize the application on page load
 */
window.addEventListener('DOMContentLoaded', () => {
    // Initialize upload UI
    initializeUploadUI();
    
    // Fetch and display analytics
    fetchAnalytics().then(success => {
        if (success) {
            initializeCharts();
        }
    });
    
    // Initialize history from localStorage
    displayHistory();
    
    // Initialize navigation
    initializeNavigation();
});

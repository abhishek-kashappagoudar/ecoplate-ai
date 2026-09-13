// Reads chart data that Django safely prints into <script type="application/json"> tags.
function readJsonScript(id, fallback) {
    const element = document.getElementById(id);
    if (!element) {
        return fallback;
    }

    try {
        return JSON.parse(element.textContent);
    } catch (error) {
        // If the JSON is missing or malformed, keep the page usable with fallback data.
        return fallback;
    }
}

// Builds the dashboard line chart showing weekly wasted quantity.
function renderWeeklyChart() {
    const chartElement = document.getElementById('weeklyChart');
    if (!chartElement || typeof Chart === 'undefined') {
        return;
    }

    new Chart(chartElement, {
        type: 'line',
        data: {
            labels: readJsonScript('weekly-chart-labels', []),
            datasets: [{
                label: 'Quantity wasted',
                data: readJsonScript('weekly-chart-values', []),
                borderColor: '#b24d33',
                backgroundColor: 'rgba(178,77,51,.14)',
                pointBackgroundColor: '#4f7a3b',
                fill: true,
                tension: .35,
            }],
        },
        options: {
            responsive: true,
            plugins: { legend: { display: false } },
            scales: {
                x: { grid: { color: 'rgba(62,41,34,.08)' } },
                y: { grid: { color: 'rgba(62,41,34,.08)' } },
            },
        },
    });
}

// Builds a pie chart from Django-provided label/value JSON script tags.
function renderPieChart(chartId, labelsId, valuesId) {
    const chartElement = document.getElementById(chartId);
    if (!chartElement || typeof Chart === 'undefined') {
        return;
    }

    new Chart(chartElement, {
        type: 'pie',
        data: {
            labels: readJsonScript(labelsId, []),
            datasets: [{
                data: readJsonScript(valuesId, []),
                backgroundColor: ['#4f7a3b', '#b24d33', '#dca83b', '#2d6979', '#dc7d5a'],
            }],
        },
        options: { responsive: true },
    });
}

// Builds the waste page pie chart from current at-risk inventory.
function renderWasteChart() {
    renderPieChart('wasteChart', 'waste-chart-labels', 'waste-chart-values');
}

// Builds the report preview pie chart from the same waste-risk data used in the PDF.
function renderReportWasteChart() {
    renderPieChart('reportWasteChart', 'report-waste-chart-labels', 'report-waste-chart-values');
}

// Shows browser confirmation dialogs for delete, archive, and cancel actions.
function bindConfirmActions() {
    document.querySelectorAll('[data-confirm-message]').forEach(function (element) {
        element.addEventListener('click', function (event) {
            const message = element.dataset.confirmMessage;

            if (message && !window.confirm(message)) {
                event.preventDefault();
            }
        });
    });
}

// Scrolls the user back to the first form when an empty-state "Create one" link is clicked.
function bindFormScrollLinks() {
    document.querySelectorAll('[data-scroll-to-form]').forEach(function (element) {
        element.addEventListener('click', function (event) {
            const form = document.querySelector('form');

            event.preventDefault();
            if (form) {
                form.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
        });
    });
}

// Starts all page behavior after the HTML is ready.
document.addEventListener('DOMContentLoaded', function () {
    renderWeeklyChart();
    renderWasteChart();
    renderReportWasteChart();
    bindConfirmActions();
    bindFormScrollLinks();
});

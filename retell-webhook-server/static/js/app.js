/**
 * Go Eco Call Dashboard - Frontend JavaScript
 */

// Toast notification system
const Toast = {
    container: null,

    init() {
        this.container = document.getElementById('toast');
        if (!this.container) {
            this.container = document.createElement('div');
            this.container.id = 'toast';
            this.container.className = 'fixed bottom-4 right-4 bg-gray-900 text-white px-4 py-2 rounded-lg shadow-lg transform translate-y-full opacity-0 transition-all duration-300 z-50';
            this.container.innerHTML = '<span id="toastMessage"></span>';
            document.body.appendChild(this.container);
        }
    },

    show(message, duration = 2000) {
        if (!this.container) this.init();

        const messageEl = document.getElementById('toastMessage') || this.container.querySelector('span');
        messageEl.textContent = message;

        this.container.classList.remove('translate-y-full', 'opacity-0');

        setTimeout(() => {
            this.container.classList.add('translate-y-full', 'opacity-0');
        }, duration);
    }
};

// Initialize toast on load
document.addEventListener('DOMContentLoaded', () => {
    Toast.init();
});

/**
 * Copy text to clipboard
 * @param {string} text - Text to copy
 */
function copyToClipboard(text) {
    navigator.clipboard.writeText(text)
        .then(() => {
            Toast.show('Copied to clipboard');
        })
        .catch(err => {
            console.error('Failed to copy:', err);
            Toast.show('Failed to copy');
        });
}

/**
 * Show toast notification
 * @param {string} message - Message to display
 */
function showToast(message) {
    Toast.show(message);
}

/**
 * Format phone number for display
 * @param {string} phone - Raw phone number
 * @returns {string} Formatted phone number
 */
function formatPhoneNumber(phone) {
    if (!phone) return '';

    // Remove non-digits
    const cleaned = phone.replace(/\D/g, '');

    // Format as +1 (XXX) XXX-XXXX
    if (cleaned.length === 11 && cleaned.startsWith('1')) {
        return `+1 (${cleaned.slice(1, 4)}) ${cleaned.slice(4, 7)}-${cleaned.slice(7)}`;
    }

    if (cleaned.length === 10) {
        return `(${cleaned.slice(0, 3)}) ${cleaned.slice(3, 6)}-${cleaned.slice(6)}`;
    }

    return phone;
}

/**
 * Format duration in seconds to MM:SS
 * @param {number} seconds - Duration in seconds
 * @returns {string} Formatted duration
 */
function formatDuration(seconds) {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
}

/**
 * Format cost as currency
 * @param {number} cost - Cost value
 * @returns {string} Formatted cost
 */
function formatCost(cost) {
    return `$${cost.toFixed(3)}`;
}

/**
 * Debounce function for search input
 * @param {Function} func - Function to debounce
 * @param {number} wait - Wait time in ms
 * @returns {Function} Debounced function
 */
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

/**
 * Sort table by column
 * @param {string} column - Column name to sort by
 */
function sortTable(column) {
    const url = new URL(window.location.href);
    const currentSort = url.searchParams.get('sort');
    const currentOrder = url.searchParams.get('order') || 'desc';

    let newOrder = 'desc';
    if (column === currentSort) {
        newOrder = currentOrder === 'desc' ? 'asc' : 'desc';
    }

    url.searchParams.set('sort', column);
    url.searchParams.set('order', newOrder);
    window.location.href = url.toString();
}

/**
 * Export call log to Google Sheets
 */
async function exportToSheets() {
    const url = new URL(window.location.href);
    const filters = {
        division: url.searchParams.get('division') || '',
        date_from: url.searchParams.get('date_from') || '',
        date_to: url.searchParams.get('date_to') || ''
    };

    Toast.show('Exporting to Google Sheets...');

    try {
        const response = await fetch('/api/export/sheets', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(filters)
        });

        const data = await response.json();

        if (data.success) {
            Toast.show('Export successful!');
            window.open(data.url, '_blank');
        } else {
            Toast.show('Export failed: ' + (data.error || 'Unknown error'));
        }
    } catch (error) {
        Toast.show('Export failed: ' + error.message);
    }
}

/**
 * Initialize auto-refresh functionality
 */
function initAutoRefresh() {
    const checkbox = document.getElementById('autoRefresh');
    if (!checkbox) return;

    let refreshInterval;

    checkbox.addEventListener('change', function() {
        if (this.checked) {
            refreshInterval = setInterval(() => {
                window.location.reload();
            }, 30000);
            Toast.show('Auto-refresh enabled (30s)');
        } else {
            clearInterval(refreshInterval);
            Toast.show('Auto-refresh disabled');
        }
    });
}

/**
 * Initialize search with debounce
 */
function initSearch() {
    const searchInput = document.querySelector('input[name="search"]');
    if (!searchInput) return;

    const debouncedSearch = debounce((value) => {
        const url = new URL(window.location.href);
        if (value) {
            url.searchParams.set('search', value);
        } else {
            url.searchParams.delete('search');
        }
        url.searchParams.set('page', '1'); // Reset to first page
        window.location.href = url.toString();
    }, 500);

    // Don't auto-submit on type, wait for form submit or Enter key
    searchInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            e.preventDefault();
            searchInput.closest('form').submit();
        }
    });
}

/**
 * Initialize date pickers
 */
function initDatePickers() {
    const datePickers = document.querySelectorAll('.datepicker');
    if (datePickers.length === 0) return;

    // Check if flatpickr is available
    if (typeof flatpickr !== 'undefined') {
        datePickers.forEach(picker => {
            flatpickr(picker, {
                dateFormat: 'Y-m-d',
                allowInput: true
            });
        });
    }
}

/**
 * Initialize keyboard shortcuts
 */
function initKeyboardShortcuts() {
    document.addEventListener('keydown', (e) => {
        // Ctrl/Cmd + K for search focus
        if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
            e.preventDefault();
            const searchInput = document.querySelector('input[name="search"]');
            if (searchInput) {
                searchInput.focus();
                searchInput.select();
            }
        }

        // Escape to clear search
        if (e.key === 'Escape') {
            const searchInput = document.querySelector('input[name="search"]');
            if (searchInput && document.activeElement === searchInput) {
                searchInput.value = '';
                searchInput.blur();
            }
        }
    });
}

/**
 * Initialize row click handlers
 */
function initRowClicks() {
    const rows = document.querySelectorAll('tr[onclick]');
    rows.forEach(row => {
        row.style.cursor = 'pointer';
    });
}

/**
 * Refresh dashboard stats via AJAX
 */
async function refreshStats() {
    try {
        const response = await fetch('/api/stats');
        const data = await response.json();

        // Update stat elements if they exist
        const statElements = {
            'total_calls': document.querySelector('[data-stat="total"]'),
            'calls_today': document.querySelector('[data-stat="today"]'),
            'escalations_today': document.querySelector('[data-stat="escalations"]')
        };

        Object.entries(statElements).forEach(([key, el]) => {
            if (el && data[key] !== undefined) {
                el.textContent = data[key];
            }
        });
    } catch (error) {
        console.error('Failed to refresh stats:', error);
    }
}

// Initialize everything on DOM ready
document.addEventListener('DOMContentLoaded', () => {
    initAutoRefresh();
    initSearch();
    initDatePickers();
    initKeyboardShortcuts();
    initRowClicks();
});

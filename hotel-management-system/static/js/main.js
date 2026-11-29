// Grand Azure Hotel Management System - Core Client-Side Logic

document.addEventListener('DOMContentLoaded', function () {
    // 1. Mobile Sidebar Navigation Toggle
    const sidebar = document.getElementById('appSidebar');
    const sidebarToggle = document.getElementById('sidebarToggle');
    const sidebarCloseBtn = document.getElementById('sidebarCloseBtn');
    const sidebarBackdrop = document.getElementById('sidebarBackdrop');

    function openSidebar() {
        if (sidebar) sidebar.classList.add('show');
        if (sidebarBackdrop) sidebarBackdrop.classList.add('show');
        document.body.style.overflow = 'hidden';
    }

    function closeSidebar() {
        if (sidebar) sidebar.classList.remove('show');
        if (sidebarBackdrop) sidebarBackdrop.classList.remove('show');
        document.body.style.overflow = '';
    }

    if (sidebarToggle) sidebarToggle.addEventListener('click', openSidebar);
    if (sidebarCloseBtn) sidebarCloseBtn.addEventListener('click', closeSidebar);
    if (sidebarBackdrop) sidebarBackdrop.addEventListener('click', closeSidebar);

    // Auto-close sidebar on mobile when navigating
    const sidebarLinks = document.querySelectorAll('.sidebar-link');
    sidebarLinks.forEach(link => {
        link.addEventListener('click', () => {
            if (window.innerWidth < 992) closeSidebar();
        });
    });

    // 2. Auto-dismiss alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert-dismissible');
    alerts.forEach(function (alert) {
        setTimeout(function () {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            if (bsAlert) {
                bsAlert.close();
            }
        }, 5000);
    });

    // 3. Confirm Deletion
    const deleteForms = document.querySelectorAll('form.confirm-delete');
    deleteForms.forEach(function (form) {
        form.addEventListener('submit', function (e) {
            const itemName = form.getAttribute('data-item-name') || 'this item';
            if (!confirm(`Are you sure you want to delete ${itemName}? This action cannot be undone.`)) {
                e.preventDefault();
            }
        });
    });

    // 4. Live Table Search Filter (instant as user types)
    const searchInputs = document.querySelectorAll('input[name="search"]');
    searchInputs.forEach(input => {
        input.addEventListener('input', function () {
            const term = this.value.toLowerCase().trim();
            const table = document.querySelector('.table-custom, .table-hover');
            if (!table) return;

            const rows = table.querySelectorAll('tbody tr');
            let matchCount = 0;

            rows.forEach(row => {
                if (row.classList.contains('no-match-row')) return;
                const text = row.innerText.toLowerCase();
                if (text.includes(term) || term === '') {
                    row.style.display = '';
                    matchCount++;
                } else {
                    row.style.display = 'none';
                }
            });

            // Handle "No matching records" placeholder
            let noMatchRow = table.querySelector('.no-match-row');
            if (matchCount === 0 && term !== '') {
                if (!noMatchRow) {
                    const colCount = table.querySelectorAll('thead th').length || 6;
                    noMatchRow = document.createElement('tr');
                    noMatchRow.className = 'no-match-row text-center text-muted py-4';
                    noMatchRow.innerHTML = `<td colspan="${colCount}" class="py-4">No matching records found for "<strong>${term}</strong>"</td>`;
                    table.querySelector('tbody').appendChild(noMatchRow);
                }
            } else if (noMatchRow) {
                noMatchRow.remove();
            }
        });
    });

    // 5. Dynamic price calculation on Booking form
    const roomSelect = document.getElementById('booking_room_select');
    const checkInInput = document.getElementById('booking_check_in');
    const checkOutInput = document.getElementById('booking_check_out');
    const nightsDisplay = document.getElementById('booking_nights_display');
    const priceDisplay = document.getElementById('booking_total_display');
    const rateDisplay = document.getElementById('booking_rate_display');

    function updateBookingSummary() {
        if (!checkInInput || !checkOutInput || !roomSelect) return;

        const checkInVal = checkInInput.value;
        const checkOutVal = checkOutInput.value;
        const selectedOpt = roomSelect.options[roomSelect.selectedIndex];

        if (checkInVal && checkOutVal && selectedOpt && selectedOpt.value) {
            const d1 = new Date(checkInVal);
            const d2 = new Date(checkOutVal);
            const diffTime = d2 - d1;
            const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));

            if (diffDays > 0) {
                const rate = parseFloat(selectedOpt.getAttribute('data-price') || 0);
                const total = diffDays * rate;

                if (nightsDisplay) nightsDisplay.textContent = diffDays;
                if (rateDisplay) rateDisplay.textContent = '$' + rate.toFixed(2);
                if (priceDisplay) priceDisplay.textContent = '$' + total.toFixed(2);
            } else {
                if (nightsDisplay) nightsDisplay.textContent = 'Invalid dates';
                if (priceDisplay) priceDisplay.textContent = '$0.00';
            }
        }
    }

    if (roomSelect) roomSelect.addEventListener('change', updateBookingSummary);
    if (checkInInput) checkInInput.addEventListener('change', updateBookingSummary);
    if (checkOutInput) checkOutInput.addEventListener('change', updateBookingSummary);
    if (roomSelect && checkInInput && checkOutInput) updateBookingSummary();
});

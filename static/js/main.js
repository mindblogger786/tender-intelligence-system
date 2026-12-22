
document.addEventListener('DOMContentLoaded', function () {
    // 1. Auto-dismiss alerts after 4 seconds
    const alerts = document.querySelectorAll('.alert-dismissible');
    alerts.forEach(function (alert) {
        setTimeout(function () {
            if (typeof bootstrap !== 'undefined' && bootstrap.Alert) {
                const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
                if (bsAlert) bsAlert.close();
            }
        }, 4000);
    });

    // 2. Loading state spinner on AI analysis trigger
    const aiForms = document.querySelectorAll('form[action*="analyze"]');
    aiForms.forEach(function (form) {
        form.addEventListener('submit', function () {
            const btn = form.querySelector('button[type="submit"]');
            if (btn) {
                btn.disabled = true;
                btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>Analyzing Tender with AI...';
            }
        });
    });

    // 3. Initialize Bootstrap Tooltips if present
    if (typeof bootstrap !== 'undefined' && bootstrap.Tooltip) {
        const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
        tooltipTriggerList.map(function (tooltipTriggerEl) {
            return new bootstrap.Tooltip(tooltipTriggerEl);
        });
    }

    // 4. Subtle navbar elevation while scrolling
    const navbar = document.querySelector('.navbar');
    if (navbar) {
        const updateNavbar = function () {
            navbar.style.boxShadow = window.scrollY > 8
                ? '0 12px 34px rgba(2, 6, 23, .24)'
                : '0 8px 30px rgba(2, 6, 23, .18)';
        };
        window.addEventListener('scroll', updateNavbar, { passive: true });
        updateNavbar();
    }

    // 5. Keyboard-friendly focus treatment for actionable controls
    document.querySelectorAll('button, a, input, select, textarea').forEach(function (el) {
        el.addEventListener('focus', function () { el.classList.add('ui-focus'); });
        el.addEventListener('blur', function () { el.classList.remove('ui-focus'); });
    });
});

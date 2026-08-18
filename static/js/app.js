function getCsrfToken() {
    const meta = document.querySelector('meta[name="csrf-token"]');
    if (meta) return meta.getAttribute('content');
    const input = document.querySelector('input[name="csrf_token"]');
    if (input) return input.value;
    const cookies = document.cookie.split(';');
    for (let c of cookies) {
        c = c.trim();
        if (c.startsWith('csrftoken=')) return c.split('=')[1];
    }
    return '';
}

function formatCurrency(amount) {
    return new Intl.NumberFormat('uz-UZ').format(amount) + ' so\'m';
}

function formatDate(dateStr) {
    if (!dateStr) return '-';
    return new Date(dateStr).toLocaleDateString('uz-UZ');
}

function formatDateTime(dateStr) {
    if (!dateStr) return '-';
    const d = new Date(dateStr);
    return d.toLocaleDateString('uz-UZ') + ' ' + d.toLocaleTimeString('uz-UZ', { hour: '2-digit', minute: '2-digit' });
}

function showToast(message, type) {
    if (typeof Swal === 'undefined') return;
    Swal.mixin({ toast: true, position: 'top-end', showConfirmButton: false, timer: 3000, timerProgressBar: true })
        .fire({ icon: type || 'success', title: message });
}

function apiCall(url, method, data, showLoading) {
    var spinner = null;
    if (showLoading && typeof Swal !== 'undefined') {
        spinner = Swal.fire({ title: 'Yuklanmoqda...', allowOutsideClick: false, didOpen: function() { Swal.showLoading(); } });
    }
    var opts = {
        method: method || 'GET',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCsrfToken() },
        credentials: 'same-origin',
    };
    if (data) opts.body = JSON.stringify(data);

    return fetch(url, opts).then(function(response) {
        if (response.status === 401) {
            if (!window.location.pathname.includes('/login')) {
                window.location.href = '/login';
            }
            return null;
        }
        if (response.status === 403) {
            if (spinner) Swal.close();
            showToast('Ruxsat yo\'q', 'error');
            return null;
        }
        return response.json();
    }).finally(function() {
        if (spinner) Swal.close();
    });
}

document.addEventListener('DOMContentLoaded', function() {
    if (typeof bootstrap !== 'undefined') {
        document.querySelectorAll('[title]').forEach(function(el) {
            try { new bootstrap.Tooltip(el); } catch(e) {}
        });
    }
});

function createBackup() {
    if (typeof Swal === 'undefined') return;
    Swal.fire({
        title: 'Zaxira yaratilmoqda...',
        allowOutsideClick: false,
        didOpen: function() { Swal.showLoading(); }
    });
    apiCall('/api/backup/create', 'POST').then(function(d) {
        if (d && d.message) {
            Swal.fire({
                title: 'Zaxira tayyor!',
                html: `<p>${d.message}</p>
                       <p class="text-muted small">Fayl: <code>${d.file}</code></p>`,
                icon: 'success',
                showDenyButton: true,
                denyButtonText: 'Yopish',
                confirmButtonText: '<i class="fas fa-download me-1"></i> Yuklab olish',
            }).then(function(result) {
                if (result.isConfirmed && d.download) {
                    window.location.href = d.download;
                }
            });
        } else {
            Swal.fire('Xatolik!', (d && d.error) || 'Xatolik', 'error');
        }
    });
}

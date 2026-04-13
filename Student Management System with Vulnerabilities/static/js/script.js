// ─────────────────────────────────────────
// DELETE MODAL
// ─────────────────────────────────────────

function openDeleteModal(id, name) {
    document.getElementById('deleteText').innerText =
        `This will permanently remove "${name}" from the system. This action cannot be undone.`;
    document.getElementById('confirmDeleteBtn').href = `/delete/${id}`;
    document.getElementById('deleteModal').style.display = 'flex';
    document.body.style.overflow = 'hidden';
}

function closeDeleteModal() {
    document.getElementById('deleteModal').style.display = 'none';
    document.body.style.overflow = '';
}

// Close modal on overlay click
document.addEventListener('DOMContentLoaded', function () {
    const modal = document.getElementById('deleteModal');
    if (modal) {
        modal.addEventListener('click', function (e) {
            if (e.target === modal) closeDeleteModal();
        });
    }

    // ─────────────────────────────────────────
    // AUTO-DISMISS ALERTS (after 5 seconds)
    // ─────────────────────────────────────────
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(function (alert) {
        setTimeout(function () {
            alert.style.transition = 'opacity 0.5s ease';
            alert.style.opacity = '0';
            setTimeout(function () {
                alert.style.display = 'none';
            }, 500);
        }, 5000);
    });
});

// ─────────────────────────────────────────
// TABLE SEARCH (backup — also inline in view_students)
// ─────────────────────────────────────────
function filterTable() {
    const input = document.getElementById('searchInput');
    if (!input) return;
    const q = input.value.toLowerCase();
    const rows = document.querySelectorAll('.student-row');
    let count = 0;
    rows.forEach(function (row) {
        const show = row.innerText.toLowerCase().includes(q);
        row.style.display = show ? '' : 'none';
        if (show) count++;
    });
    const noResults = document.getElementById('no-results');
    if (noResults) noResults.style.display = count === 0 ? 'block' : 'none';
}
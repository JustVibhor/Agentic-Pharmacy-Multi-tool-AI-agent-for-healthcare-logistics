/**
 * Balaji Medicos – Admin Panel JavaScript
 * Fetches pending orders and handles approve / reject actions.
 */

const API_BASE = '';   // Same origin (FastAPI serves this file)

let pendingAction = null;  // { orderId, action: 'approve' | 'reject' }
let allOrders = [];

// ── Boot ─────────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  loadOrders();
  // Auto-refresh every 30 seconds
  setInterval(loadOrders, 30_000);
});

// ── Load Orders ───────────────────────────────────────────────────────────────
async function loadOrders() {
  setStatus('loading');
  showSection('loading');

  try {
    const res = await fetch(`${API_BASE}/admin/orders`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    allOrders = await res.json();

    updateStats();
    renderTable(allOrders);
    setStatus('online');
    updatePendingBadge(allOrders.length);
  } catch (err) {
    console.error('Failed to load orders:', err);
    setStatus('offline');
    showToast('Failed to load orders. Check API connection.', 'error');
    showSection('empty');
  }
}

// ── Render Table ──────────────────────────────────────────────────────────────
function renderTable(orders) {
  const tbody = document.getElementById('ordersBody');
  tbody.innerHTML = '';

  if (orders.length === 0) {
    showSection('empty');
    return;
  }

  showSection('table');

  orders.forEach(order => {
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td><span class="order-id" title="${order.id}">${order.id.slice(0, 8)}…</span></td>
      <td><span class="phone-number">+${order.user_phone}</span></td>
      <td>${order.medicine_id ? `<code>${order.medicine_id.slice(0, 8)}…</code>` : '<em>—</em>'}</td>
      <td>${order.quantity}</td>
      <td>${rxLink(order)}</td>
      <td>${formatDate(order.created_at)}</td>
      <td>
        <div class="action-group">
          <button class="btn btn-approve" id="approve-${order.id}" onclick="openModal('${order.id}', 'approve')">
            ✓ Approve
          </button>
          <button class="btn btn-reject" id="reject-${order.id}" onclick="openModal('${order.id}', 'reject')">
            ✗ Reject
          </button>
        </div>
      </td>
    `;
    tbody.appendChild(tr);
  });
}

function rxLink(order) {
  if (!order.prescription_url) return '<em>—</em>';
  return `<a class="rx-link" href="${API_BASE}/uploads/${encodeURIComponent(order.prescription_url.split(/[/\\]/).pop())}" target="_blank" rel="noopener">
    📄 View Rx
  </a>`;
}

// ── Modal ─────────────────────────────────────────────────────────────────────
function openModal(orderId, action) {
  pendingAction = { orderId, action };
  const overlay = document.getElementById('modalOverlay');
  const title = document.getElementById('modalTitle');
  const desc = document.getElementById('modalDesc');
  const noteGroup = document.getElementById('noteGroup');
  const confirmBtn = document.getElementById('modalConfirmBtn');
  const rejectNote = document.getElementById('rejectNote');

  rejectNote.value = '';

  if (action === 'approve') {
    title.textContent = 'Approve Prescription';
    desc.textContent = `Are you sure you want to approve order ${orderId.slice(0, 8)}…? The customer will be notified via WhatsApp.`;
    noteGroup.classList.add('hidden');
    confirmBtn.className = 'btn btn-approve';
    confirmBtn.textContent = '✓ Approve';
  } else {
    title.textContent = 'Reject Prescription';
    desc.textContent = `Rejecting order ${orderId.slice(0, 8)}…. The customer will be notified via WhatsApp.`;
    noteGroup.classList.remove('hidden');
    confirmBtn.className = 'btn btn-reject';
    confirmBtn.textContent = '✗ Reject';
  }

  overlay.classList.remove('hidden');
}

function closeModal() {
  document.getElementById('modalOverlay').classList.add('hidden');
  pendingAction = null;
}

// Close modal on overlay click
document.addEventListener('click', e => {
  if (e.target.id === 'modalOverlay') closeModal();
});

async function confirmAction() {
  if (!pendingAction) return;
  const { orderId, action } = pendingAction;

  const note = document.getElementById('rejectNote').value.trim();
  const url = `${API_BASE}/admin/orders/${orderId}/${action}`;

  // Disable buttons
  const confirmBtn = document.getElementById('modalConfirmBtn');
  confirmBtn.disabled = true;
  confirmBtn.textContent = 'Processing…';

  try {
    const res = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ note: note || null }),
    });

    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      throw new Error(data.detail || `HTTP ${res.status}`);
    }

    closeModal();
    showToast(
      action === 'approve'
        ? '✅ Order approved – customer notified!'
        : '❌ Order rejected – customer notified.',
      action === 'approve' ? 'success' : 'error'
    );
    await loadOrders();
  } catch (err) {
    showToast(`Error: ${err.message}`, 'error');
  } finally {
    confirmBtn.disabled = false;
    confirmBtn.textContent = action === 'approve' ? '✓ Approve' : '✗ Reject';
  }
}

// ── Stats ─────────────────────────────────────────────────────────────────────
function updateStats() {
  document.getElementById('statPending').textContent = allOrders.length;
  // Today's counts would require historical data; show placeholders for now
  document.getElementById('statApproved').textContent = '–';
  document.getElementById('statRejected').textContent = '–';
}

function updatePendingBadge(count) {
  const badge = document.getElementById('pendingBadge');
  badge.textContent = `${count} pending`;
  badge.className = count > 0 ? 'badge badge-warning' : 'badge badge-success';
}

// ── Helpers ───────────────────────────────────────────────────────────────────
function showSection(name) {
  document.getElementById('loadingState').classList.add('hidden');
  document.getElementById('emptyState').classList.add('hidden');
  document.getElementById('tableWrapper').classList.add('hidden');

  if (name === 'loading') document.getElementById('loadingState').classList.remove('hidden');
  if (name === 'empty')   document.getElementById('emptyState').classList.remove('hidden');
  if (name === 'table')   document.getElementById('tableWrapper').classList.remove('hidden');
}

function setStatus(state) {
  const dot = document.getElementById('statusDot');
  const label = document.getElementById('statusLabel');
  dot.className = 'status-dot' + (state === 'online' ? ' online' : '');
  const labels = { loading: 'Connecting…', online: 'Live', offline: 'Disconnected' };
  label.textContent = labels[state] || state;
}

function formatDate(iso) {
  if (!iso) return '–';
  const d = new Date(iso);
  return d.toLocaleString('en-IN', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' });
}

let toastTimer = null;
function showToast(msg, type = 'success') {
  const toast = document.getElementById('toast');
  toast.textContent = msg;
  toast.className = `toast ${type}`;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.add('hidden'), 4000);
}

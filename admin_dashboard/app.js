'use strict';

(() => {
  const $ = (id) => document.getElementById(id);
  let sessionToken = null;
  let signedIn = false;

  async function api(action, payload = {}) {
    const body = { request_id: `admin-ui-${Date.now()}-${Math.random().toString(16).slice(2)}`, action, payload: { ...payload } };
    if (sessionToken) body.payload.token = sessionToken;
    const response = await fetch('/api', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    const result = await response.json();
    if (!result.success) {
      const error = result.error || {};
      throw new Error(error.message || error.code || 'Request failed.');
    }
    return result.data;
  }

  function message(element, text, kind = '') {
    element.textContent = text || '';
    element.className = `message ${kind}`.trim();
  }

  function showDashboard(show) {
    $('loginPanel').classList.toggle('hidden', show);
    $('dashboardPanel').classList.toggle('hidden', !show);
    $('logoutButton').classList.toggle('hidden', !show);
  }

  function safeText(value, fallback = '—') {
    return value === null || value === undefined || value === '' ? fallback : String(value);
  }

  function addCard(label, value) {
    const card = document.createElement('article');
    card.className = 'summary-card';
    const caption = document.createElement('span');
    caption.textContent = label;
    const strong = document.createElement('strong');
    strong.textContent = safeText(value, '0');
    card.append(caption, strong);
    return card;
  }

  function flattenCounts(object, prefix = '') {
    if (!object || typeof object !== 'object' || Array.isArray(object)) return [];
    return Object.entries(object).flatMap(([key, value]) => {
      const label = prefix ? `${prefix} · ${key}` : key;
      if (value && typeof value === 'object' && !Array.isArray(value)) {
        return flattenCounts(value, label);
      }
      return [[label, value]];
    });
  }

  async function loadSummary() {
    const summary = await api('admin.dashboard.summary');
    const cards = $('summaryCards');
    cards.replaceChildren();
    const preferred = [
      ['Users', summary.users_by_role],
      ['Workers', summary.workers_by_verification],
      ['Availability', summary.workers_by_availability],
      ['Bookings', summary.bookings_by_status],
      ['Complaints', summary.complaints_by_status],
      ['Active subscriptions', summary.active_subscriptions],
      ['Ratings', summary.ratings_count],
      ['Average rating', summary.average_rating],
      ['Survey rows', summary.survey_rates_count],
      ['Event logs', summary.event_logs_count],
    ];
    for (const [label, value] of preferred) {
      if (value === undefined) continue;
      const flat = flattenCounts(value);
      if (flat.length) {
        flat.forEach(([key, count]) => cards.append(addCard(`${label} · ${key}`, count)));
      } else {
        cards.append(addCard(label, value));
      }
    }
    if (!cards.children.length) cards.append(addCard('Dashboard summary', 'No summary fields returned'));
  }

  function makeCell(row, value) {
    const cell = document.createElement('td');
    cell.textContent = safeText(value);
    row.append(cell);
    return cell;
  }

  async function loadWorkers() {
    const status = $('workerStatusFilter').value;
    const payload = { limit: 100 };
    if (status) payload.verification_status = status;
    const workers = await api('admin.workers.list', payload);
    const rows = Array.isArray(workers) ? workers : (workers.workers || []);
    const body = $('workersBody');
    body.replaceChildren();
    if (!rows.length) {
      const row = body.insertRow();
      const cell = row.insertCell();
      cell.colSpan = 7;
      cell.textContent = 'No workers found for this filter.';
      return;
    }
    for (const worker of rows) {
      const row = body.insertRow();
      makeCell(row, worker.name);
      makeCell(row, worker.service_category_id);
      makeCell(row, worker.area_id);
      // The API intentionally exposes only a masked CNIC.
      makeCell(row, worker.cnic_masked);
      const statusCell = makeCell(row, worker.verification_status);
      const pill = document.createElement('span');
      pill.className = 'status-pill';
      pill.textContent = safeText(worker.verification_status);
      statusCell.replaceChildren(pill);
      makeCell(row, worker.trust_score);
      const actionCell = row.insertCell();
      if (worker.verification_status === 'Pending') {
        const actions = document.createElement('div');
        actions.className = 'actions';
        const approve = document.createElement('button');
        approve.className = 'button button-secondary';
        approve.textContent = 'Approve';
        approve.addEventListener('click', () => updateWorker(worker.user_id, 'admin.workers.approve'));
        const reject = document.createElement('button');
        reject.className = 'button button-danger';
        reject.textContent = 'Reject';
        reject.addEventListener('click', () => updateWorker(worker.user_id, 'admin.workers.reject'));
        actions.append(approve, reject);
        actionCell.append(actions);
      } else {
        actionCell.textContent = '—';
      }
    }
  }

  async function updateWorker(workerId, action) {
    try {
      const payload = { worker_user_id: Number(workerId) };
      if (action === 'admin.workers.reject') {
        const reason = window.prompt('Rejection reason (required):');
        if (reason === null) return;
        payload.reason = reason.trim();
      }
      await api(action, payload);
      message($('workersMessage'), 'Worker verification updated.', 'success');
      await Promise.all([loadWorkers(), loadSummary()]);
    } catch (error) {
      message($('workersMessage'), error.message, 'error');
    }
  }

  async function loadComplaints() {
    const status = $('complaintStatusFilter').value;
    const rows = await api('admin.complaints.list', status ? { status } : {});
    const body = $('complaintsBody');
    body.replaceChildren();
    if (!Array.isArray(rows) || !rows.length) {
      const row = body.insertRow();
      const cell = row.insertCell();
      cell.colSpan = 5;
      cell.textContent = 'No complaints found.';
      return;
    }
    for (const complaint of rows) {
      const row = body.insertRow();
      makeCell(row, complaint.complaint_id);
      makeCell(row, complaint.booking_id);
      makeCell(row, complaint.description);
      makeCell(row, complaint.status);
      const cell = row.insertCell();
      if (complaint.status !== 'Resolved') {
        const form = document.createElement('form');
        form.className = 'resolve-form';
        const decision = document.createElement('input');
        decision.placeholder = 'Upheld or NotUpheld';
        decision.required = true;
        decision.setAttribute('aria-label', 'Decision: Upheld or NotUpheld');
        const note = document.createElement('input');
        note.placeholder = 'Resolution note (optional)';
        note.setAttribute('aria-label', 'Resolution note');
        const button = document.createElement('button');
        button.className = 'button button-secondary';
        button.textContent = 'Resolve';
        form.append(decision, note, button);
        form.addEventListener('submit', async (event) => {
          event.preventDefault();
          try {
            await api('admin.complaints.resolve', {
              complaint_id: Number(complaint.complaint_id),
              decision: decision.value.trim(),
              resolution_note: note.value.trim(),
            });
            message($('complaintsMessage'), 'Complaint resolved.', 'success');
            await Promise.all([loadComplaints(), loadSummary()]);
          } catch (error) {
            message($('complaintsMessage'), error.message, 'error');
          }
        });
        cell.append(form);
      } else {
        cell.textContent = safeText(complaint.decision);
      }
    }
  }

  async function loadWeekly() {
    const result = await api('admin.reports.weekly_summary');
    $('weeklyOutput').textContent = JSON.stringify(result, null, 2);
  }

  async function retrain() {
    $('retrainButton').disabled = true;
    message($('retrainMessage'), 'Retraining…');
    try {
      const result = await api('admin.model.retrain');
      message($('retrainMessage'), `Model retrained: ${JSON.stringify(result)}`, 'success');
      await loadSummary();
    } catch (error) {
      message($('retrainMessage'), error.message, 'error');
    } finally {
      $('retrainButton').disabled = false;
    }
  }

  async function loadEvents() {
    const result = await api('admin.events.list', { limit: 50 });
    $('eventsOutput').textContent = JSON.stringify(result, null, 2);
  }

  async function refreshDashboard() {
    message($('globalMessage'), 'Refreshing dashboard…');
    try {
      await Promise.all([loadSummary(), loadWorkers(), loadComplaints()]);
      message($('globalMessage'), 'Dashboard refreshed.', 'success');
    } catch (error) {
      message($('globalMessage'), error.message, 'error');
    }
  }

  $('loginForm').addEventListener('submit', async (event) => {
    event.preventDefault();
    message($('loginMessage'), 'Signing in…');
    try {
      const data = await api('auth.login', {
        phone: $('phoneInput').value.trim(),
        password: $('passwordInput').value,
      });
      sessionToken = data && typeof data.token === 'string' ? data.token : null;
      if (!data || data.role !== 'administrator') {
        if (sessionToken) {
          try { await api('auth.logout'); } catch (_) { /* best-effort session cleanup */ }
        }
        sessionToken = null;
        throw new Error('This account is not an administrator account.');
      }
      if (!sessionToken) throw new Error('Login response did not include a session token.');
      signedIn = true;
      showDashboard(true);
      await refreshDashboard();
    } catch (error) {
      sessionToken = null;
      signedIn = false;
      message($('loginMessage'), error.message, 'error');
    }
  });

  $('logoutButton').addEventListener('click', async () => {
    try {
      if (sessionToken) await api('auth.logout');
    } catch (_) {
      // Clear local in-memory state even if the server session already expired.
    }
    sessionToken = null;
    signedIn = false;
    showDashboard(false);
    $('passwordInput').value = '';
    message($('loginMessage'), 'Signed out.');
  });

  $('refreshButton').addEventListener('click', refreshDashboard);
  $('workerStatusFilter').addEventListener('change', () => loadWorkers().catch((e) => message($('workersMessage'), e.message, 'error')));
  $('complaintStatusFilter').addEventListener('change', () => loadComplaints().catch((e) => message($('complaintsMessage'), e.message, 'error')));
  $('weeklyButton').addEventListener('click', () => loadWeekly().catch((e) => $('weeklyOutput').textContent = e.message));
  $('retrainButton').addEventListener('click', retrain);
  $('eventsButton').addEventListener('click', () => loadEvents().catch((e) => $('eventsOutput').textContent = e.message));

  showDashboard(false);
})();

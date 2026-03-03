// Gedeelde utilities voor de Draagkracht App

/** Toast notificatie tonen */
function showToast(message, type = 'info', durationMs = 3500) {
  const container = document.getElementById('toast-container');
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), durationMs);
}

/** Fetch wrapper met automatische foutafhandeling */
async function apiFetch(url, options = {}) {
  const defaults = {
    headers: { 'Content-Type': 'application/json' },
  };
  const opts = { ...defaults, ...options };
  if (opts.body && typeof opts.body === 'object') {
    opts.body = JSON.stringify(opts.body);
  }
  let res;
  try {
    res = await fetch(url, opts);
  } catch (err) {
    // Netwerk volledig onbereikbaar (geen SW cache beschikbaar)
    throw new Error('Geen internetverbinding. Probeer het later opnieuw.');
  }
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch (_) {}
    throw new Error(detail);
  }
  if (res.status === 204) return null;
  return res.json();
}

/** Getal formatteren als valuta */
function formatEur(amount) {
  return '€\u00a0' + amount.toFixed(2).replace('.', ',');
}

/** ISO datumstring naar leesbare periode label */
function periodLabel(startIso, endIso) {
  const fmt = (iso) => {
    const d = new Date(iso);
    return d.toLocaleDateString('nl-NL', { day: 'numeric', month: 'long', year: 'numeric' });
  };
  return `${fmt(startIso)} – ${fmt(endIso)}`;
}

/** Eenvoudige dialog opener/sluiter */
function openDialog(id) { document.getElementById(id).showModal(); }
function closeDialog(id) { document.getElementById(id).close(); }

/** Formulier velden resetten */
function resetForm(formId) { document.getElementById(formId).reset(); }

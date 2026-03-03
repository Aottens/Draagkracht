// Dashboard – grafieken en trends over meerdere periodes

let chartBar = null;
let chartPie = null;
let chartLine = null;
let allPeriods = [];

// Kleurenpalet
const COLORS = {
  expenses: '#6b7280',   // neutraal grijs
  income:   '#16a34a',   // groen (--success)
  accent:   '#2563eb',   // blauw (--accent)
  danger:   '#dc2626',   // rood (--danger)
};

// Doughnut kleurenpalet (10 kleuren)
const PIE_COLORS = [
  '#2563eb', '#dc2626', '#16a34a', '#f59e0b', '#8b5cf6',
  '#ec4899', '#06b6d4', '#84cc16', '#f97316', '#6366f1',
];

// ── Init ──────────────────────────────────────────────────────────────────────

async function init() {
  try {
    allPeriods = await apiFetch('/api/periods');
    // Periodes komen desc, we willen chronologisch
    allPeriods.sort((a, b) => a.start_datetime.localeCompare(b.start_datetime));
    fillPeriodSelectors();
    await loadDashboard();
  } catch (err) {
    showToast('Fout bij laden dashboard: ' + err.message, 'error');
  }
}

// ── Periode selectors vullen ──────────────────────────────────────────────────

function periodShortLabel(startIso) {
  const d = new Date(startIso);
  return d.toLocaleDateString('nl-NL', { month: 'short', year: 'numeric' });
}

function fillPeriodSelectors() {
  const fromSel = document.getElementById('filter-from');
  const toSel = document.getElementById('filter-to');

  // Bewaar eerste optie (lege waarde)
  fromSel.innerHTML = '<option value="">Eerste periode</option>';
  toSel.innerHTML = '<option value="">Laatste periode</option>';

  allPeriods.forEach(p => {
    const label = periodShortLabel(p.start_datetime);
    fromSel.innerHTML += `<option value="${p.id}">${label}</option>`;
    toSel.innerHTML += `<option value="${p.id}">${label}</option>`;
  });
}

// ── Dashboard laden ───────────────────────────────────────────────────────────

async function loadDashboard() {
  const fromId = document.getElementById('filter-from').value;
  const toId = document.getElementById('filter-to').value;

  const params = new URLSearchParams();
  if (fromId) params.set('from_period_id', fromId);
  if (toId) params.set('to_period_id', toId);

  try {
    const data = await apiFetch(`/api/dashboard?${params}`);
    const empty = document.getElementById('empty-state');
    const cards = document.getElementById('summary-cards');

    if (!data.periods.length) {
      empty.style.display = '';
      cards.style.display = 'none';
      document.querySelectorAll('.chart-container, .chart-row').forEach(el => el.style.display = 'none');
      return;
    }

    empty.style.display = 'none';
    cards.style.display = '';
    document.querySelectorAll('.chart-container, .chart-row').forEach(el => el.style.display = '');

    renderSummaryCards(data);
    renderBarChart(data);
    renderPieChart(data);
    renderLineChart(data);
  } catch (err) {
    showToast('Fout bij laden dashboard: ' + err.message, 'error');
  }
}

// ── Samenvattingskaarten ──────────────────────────────────────────────────────

function renderSummaryCards(data) {
  document.getElementById('card-expenses').textContent = formatEur(data.grand_total_expenses);
  document.getElementById('card-income').textContent = formatEur(data.grand_total_income);
  document.getElementById('card-avg').textContent = formatEur(data.avg_monthly_expenses);
  document.getElementById('card-periods').textContent = data.periods.length;
}

// ── Bar chart: kosten vs inkomsten per periode ────────────────────────────────

function renderBarChart(data) {
  if (chartBar) chartBar.destroy();

  const labels = data.periods.map(p => periodShortLabel(p.start_datetime));
  const expenses = data.periods.map(p => p.total_expenses);
  const income = data.periods.map(p => p.total_income);

  const ctx = document.getElementById('chart-bar').getContext('2d');
  chartBar = new Chart(ctx, {
    type: 'bar',
    data: {
      labels,
      datasets: [
        {
          label: 'Kosten',
          data: expenses,
          backgroundColor: COLORS.expenses,
          borderRadius: 4,
        },
        {
          label: 'Inkomsten',
          data: income,
          backgroundColor: COLORS.income,
          borderRadius: 4,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      plugins: {
        legend: { position: 'top' },
        tooltip: {
          callbacks: {
            label: ctx => `${ctx.dataset.label}: ${formatEur(ctx.parsed.y)}`,
          },
        },
      },
      scales: {
        y: {
          beginAtZero: true,
          ticks: {
            callback: val => formatEur(val),
          },
        },
      },
    },
  });
}

// ── Doughnut chart: verdeling per categorie ───────────────────────────────────

function renderPieChart(data) {
  if (chartPie) chartPie.destroy();

  const cats = data.category_breakdown;
  if (!cats.length) return;

  const labels = cats.map(c => c.category_name);
  const amounts = cats.map(c => c.total_amount);
  const colors = cats.map((_, i) => PIE_COLORS[i % PIE_COLORS.length]);

  const ctx = document.getElementById('chart-pie').getContext('2d');
  chartPie = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels,
      datasets: [{
        data: amounts,
        backgroundColor: colors,
        borderWidth: 2,
        borderColor: '#ffffff',
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      plugins: {
        legend: {
          position: 'bottom',
          labels: { boxWidth: 14, padding: 12 },
        },
        tooltip: {
          callbacks: {
            label: ctx => {
              const total = ctx.dataset.data.reduce((a, b) => a + b, 0);
              const pct = ((ctx.parsed / total) * 100).toFixed(1);
              return `${ctx.label}: ${formatEur(ctx.parsed)} (${pct}%)`;
            },
          },
        },
      },
    },
  });
}

// ── Line chart: netto saldo trend ─────────────────────────────────────────────

function renderLineChart(data) {
  if (chartLine) chartLine.destroy();

  const labels = data.periods.map(p => periodShortLabel(p.start_datetime));
  const balances = data.periods.map(p => p.net_balance);

  const ctx = document.getElementById('chart-line').getContext('2d');
  chartLine = new Chart(ctx, {
    type: 'line',
    data: {
      labels,
      datasets: [{
        label: 'Netto saldo',
        data: balances,
        borderColor: COLORS.accent,
        backgroundColor: COLORS.accent + '20',
        fill: true,
        tension: 0.3,
        pointRadius: 5,
        pointHoverRadius: 7,
        pointBackgroundColor: COLORS.accent,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: ctx => {
              const dir = data.periods[ctx.dataIndex].net_direction;
              return `${formatEur(ctx.parsed.y)} — ${dir}`;
            },
          },
        },
      },
      scales: {
        y: {
          beginAtZero: true,
          ticks: {
            callback: val => formatEur(val),
          },
        },
      },
    },
  });
}

// ── Start ─────────────────────────────────────────────────────────────────────
init();

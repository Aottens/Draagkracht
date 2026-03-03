// Periode overzicht pagina

let currentPeriod = null;
let persons = [];
let categories = [];

async function init() {
  persons = await apiFetch('/api/persons');
  categories = await apiFetch('/api/categories');
  fillCategoryFilter();
  fillPersonSelect(document.getElementById('line-payer'), persons);
  fillCategorySelect(document.getElementById('line-category'), categories);

  if (PAGE_PERIOD_ID) {
    await loadPeriod(PAGE_PERIOD_ID);
  } else {
    await loadCurrentPeriod();
  }
}

function fillCategoryFilter() {
  const sel = document.getElementById('filter-cat');
  categories.forEach(c => {
    const opt = document.createElement('option');
    opt.value = c.id;
    opt.textContent = c.name;
    sel.appendChild(opt);
  });
}

function fillPersonSelect(sel, pers) {
  sel.innerHTML = '<option value="">-- Onbekend --</option>' +
    pers.map(p => `<option value="${p.id}">${escHtml(p.name)}</option>`).join('');
}

function fillCategorySelect(sel, cats, selectedId) {
  sel.innerHTML = '<option value="">-- Kies categorie --</option>' +
    cats.map(c => `<option value="${c.id}" ${c.id == selectedId ? 'selected' : ''}>${escHtml(c.name)}</option>`).join('');
}

function escHtml(str) { return String(str).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }

async function loadCurrentPeriod() {
  const res = await apiFetch('/api/periods/current');
  if (res.exists) {
    history.replaceState(null, '', `/periode/${res.period_id}`);
    await loadPeriod(res.period_id);
  } else {
    // Laat aanmaakformulier zien
    document.getElementById('period-title').textContent = 'Geen actieve periode';
    document.getElementById('new-period-section').style.display = '';
    updatePersonLabels();
  }
}

function updatePersonLabels() {
  if (persons.length < 2) return;
  const aName = persons[0].name;
  const bName = persons[1].name;
  ['salary-a-label', 'salary-dialog-a-label', 'new-period-a-label'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.firstChild.textContent = `Salaris ${aName} (€)`;
  });
  ['salary-b-label', 'salary-dialog-b-label', 'new-period-b-label'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.firstChild.textContent = `Salaris ${bName} (€)`;
  });
}

async function loadPeriod(periodId) {
  const period = await apiFetch(`/api/periods/${periodId}`);
  currentPeriod = period;

  document.getElementById('period-title').textContent = periodeLabel(period.start_datetime, period.end_datetime);
  document.getElementById('period-subtitle').textContent = `Periode ${periodId}`;

  const pA = persons[0]?.name || 'A';
  const pB = persons[1]?.name || 'B';
  document.getElementById('draagkracht-info').textContent =
    `${pA}: ${period.share_a.toFixed(2)}% | ${pB}: ${period.share_b.toFixed(2)}%`;

  document.getElementById('btn-saldo').href = `/saldo/${periodId}`;

  // Salary dialog voorvullen
  document.getElementById('salary-a').value = period.salary_a;
  document.getElementById('salary-b').value = period.salary_b;

  updatePersonLabels();
  await loadLines();
}

function periodeLabel(startIso, endIso) {
  const fmt = iso => new Date(iso).toLocaleDateString('nl-NL', { day: 'numeric', month: 'long', year: 'numeric' });
  return `${fmt(startIso)} – ${fmt(endIso)}`;
}

async function loadLines() {
  if (!currentPeriod) return;
  const catFilter = document.getElementById('filter-cat').value;
  const url = `/api/periods/${currentPeriod.id}/lines` + (catFilter ? `?category_id=${catFilter}` : '');
  const lines = await apiFetch(url);
  renderLines(lines);
}

function renderLines(lines) {
  const container = document.getElementById('lines-table');

  // Incomplete waarschuwing
  const incomplete = lines.filter(l => !l.payer_person_id);
  const warnEl = document.getElementById('incomplete-warning');
  if (incomplete.length > 0) {
    warnEl.style.display = '';
    warnEl.innerHTML = `&#9888; ${incomplete.length} regel(s) zonder betaler &ndash; niet meegenomen in saldo`;
  } else {
    warnEl.style.display = 'none';
  }

  // Voortgangsbalk bijwerken
  updateProgressBar(lines);

  if (!lines.length) {
    container.innerHTML = '<div class="empty-state">Geen regels voor deze periode.</div>';
    return;
  }

  // Groepeer: kosten per categorie (alfabetisch), inkomsten als aparte groep onderaan
  const expenses = lines.filter(l => l.line_type !== 'income');
  const incomes = lines.filter(l => l.line_type === 'income');

  const grouped = {};
  expenses.forEach(l => {
    if (!grouped[l.category_name]) grouped[l.category_name] = [];
    grouped[l.category_name].push(l);
  });
  const sortedCats = Object.keys(grouped).sort((a, b) => a.localeCompare(b, 'nl'));

  function lineRow(l) {
    return `
      <tr class="${l.payer_person_id ? '' : 'incomplete'} ${l.line_type === 'income' ? 'income-row' : ''}">
        <td>${escHtml(l.description)}${l.line_type === 'income' ? ' <span class="badge badge-income">Inkomsten</span>' : ''}${l.notes ? `<span class="line-notes">${escHtml(l.notes)}</span>` : ''}</td>
        <td class="text-right text-mono ${l.line_type === 'income' ? 'text-income' : ''}">${l.line_type === 'income' ? '+' : ''}${formatEur(l.amount)}</td>
        <td>${escHtml(l.category_name)}</td>
        <td><span class="badge ${l.split_mode === 'draagkracht' ? 'badge-secondary' : 'badge-info'}">${splitLabel(l)}</span></td>
        <td>
          <select class="inline-select" onchange="setPayer(${l.id}, this.value)">
            <option value="" ${!l.payer_person_id ? 'selected' : ''}>–</option>
            ${persons.map(p => `<option value="${p.id}" ${l.payer_person_id === p.id ? 'selected' : ''}>${escHtml(p.name)}</option>`).join('')}
          </select>
        </td>
        <td>
          <span class="actions-cell">
            <button class="btn-icon" onclick="editLine(${l.id})" title="Bewerken">&#9998;</button>
            <button class="btn-icon" onclick="duplicateLine(${l.id})" title="Dupliceren">&#10063;</button>
            <button class="btn-icon danger" onclick="deleteLine(${l.id})" title="Verwijderen">&#10005;</button>
          </span>
        </td>
      </tr>`;
  }

  function categoryBlock(catName, catLines) {
    const subtotal = catLines.reduce((s, l) => s + l.amount, 0);
    const isIncome = catLines[0]?.line_type === 'income';
    return `
      <tr class="category-header-row">
        <td colspan="6"><strong>${escHtml(catName)}</strong></td>
      </tr>
      ${catLines.map(lineRow).join('')}
      <tr class="category-subtotal-row">
        <td class="text-right" colspan="1">Subtotaal</td>
        <td class="text-right text-mono ${isIncome ? 'text-income' : ''}">${isIncome ? '+' : ''}${formatEur(subtotal)}</td>
        <td colspan="4"></td>
      </tr>`;
  }

  const expenseBlocks = sortedCats.map(cat => categoryBlock(cat, grouped[cat])).join('');
  const incomeBlock = incomes.length ? categoryBlock('Inkomsten', incomes) : '';

  const totalExpenses = expenses.reduce((s, l) => s + l.amount, 0);
  const totalIncome = incomes.reduce((s, l) => s + l.amount, 0);

  container.innerHTML = `
    <table>
      <thead>
        <tr>
          <th>Omschrijving</th>
          <th class="text-right">Bedrag</th>
          <th>Categorie</th>
          <th>Verdeling</th>
          <th>Betaald door</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        ${expenseBlocks}
        ${incomeBlock}
      </tbody>
      <tfoot>
        <tr>
          <td><strong>Totaal kosten</strong></td>
          <td class="text-right text-mono"><strong>${formatEur(totalExpenses)}</strong></td>
          <td colspan="4"></td>
        </tr>
        ${incomes.length ? `<tr>
          <td><strong class="text-income">Totaal inkomsten</strong></td>
          <td class="text-right text-mono text-income"><strong>+${formatEur(totalIncome)}</strong></td>
          <td colspan="4"></td>
        </tr>` : ''}
      </tfoot>
    </table>
  `;
}

function updateProgressBar(lines) {
  const withPayer = lines.filter(l => l.payer_person_id);
  const paid = lines.filter(l => l.paid_status);
  const wrap = document.getElementById('payment-progress-wrap');
  if (!withPayer.length) {
    wrap.style.display = 'none';
    return;
  }
  wrap.style.display = '';
  document.getElementById('paid-progress').max = withPayer.length;
  document.getElementById('paid-progress').value = paid.length;
  document.getElementById('paid-label').textContent = `${paid.length} van ${withPayer.length} betaald`;
}

function splitLabel(l) {
  if (l.split_mode === 'draagkracht') return 'Draagkracht';
  return `${l.override_share_a}% / ${l.override_share_b}%`;
}

async function setPayer(lineId, payerPersonId) {
  try {
    await apiFetch(`/api/periods/${currentPeriod.id}/lines/${lineId}/payer`, {
      method: 'PATCH',
      body: {
        payer_person_id: payerPersonId ? parseInt(payerPersonId) : null,
        paid_status: !!payerPersonId,
      }
    });
    await loadLines();
  } catch(err) {
    showToast(`Fout: ${err.message}`, 'error');
  }
}

async function duplicateLine(lineId) {
  try {
    await apiFetch(`/api/periods/${currentPeriod.id}/lines/${lineId}/duplicate`, { method: 'POST' });
    showToast('Regel gedupliceerd', 'success');
    await loadLines();
  } catch(err) {
    showToast(`Fout: ${err.message}`, 'error');
  }
}

async function clearAllLines() {
  if (!currentPeriod) return;
  if (!confirm('Weet je zeker dat je ALLE regels uit deze periode wilt verwijderen? Dit kan niet ongedaan worden.')) return;
  try {
    const res = await apiFetch(`/api/periods/${currentPeriod.id}/lines/clear-all`, { method: 'DELETE' });
    showToast(`${res.deleted} regel(s) verwijderd`, 'success');
    await loadLines();
  } catch(err) {
    showToast(`Fout: ${err.message}`, 'error');
  }
}

async function markAllPaid() {
  try {
    await apiFetch(`/api/periods/${currentPeriod.id}/lines/mark-all-paid`, { method: 'POST' });
    showToast('Alle regels gemarkeerd als betaald', 'success');
    await loadLines();
  } catch(err) {
    showToast(`Fout: ${err.message}`, 'error');
  }
}

function openNewLineDialog() {
  document.getElementById('line-id').value = '';
  document.getElementById('line-dialog-title').textContent = 'Nieuwe regel';
  document.getElementById('form-line').reset();
  document.getElementById('line-type').value = 'expense';
  fillCategorySelect(document.getElementById('line-category'), categories);
  fillPersonSelect(document.getElementById('line-payer'), persons);
  document.getElementById('line-override-fields').style.display = 'none';
  openDialog('dialog-line');
}

async function editLine(lineId) {
  const lines = await apiFetch(`/api/periods/${currentPeriod.id}/lines`);
  const line = lines.find(l => l.id === lineId);
  if (!line) return;

  document.getElementById('line-id').value = line.id;
  document.getElementById('line-dialog-title').textContent = 'Regel bewerken';
  document.getElementById('line-description').value = line.description;
  document.getElementById('line-amount').value = line.amount;
  fillCategorySelect(document.getElementById('line-category'), categories, line.category_id);
  document.getElementById('line-notes').value = line.notes || '';
  document.getElementById('line-type').value = line.line_type || 'expense';
  document.getElementById('line-split-mode').value = line.split_mode;
  document.getElementById('line-override-a').value = line.override_share_a || '';
  document.getElementById('line-override-b').value = line.override_share_b || '';
  fillPersonSelect(document.getElementById('line-payer'), persons);
  if (line.payer_person_id) document.getElementById('line-payer').value = line.payer_person_id;
  toggleLineOverride();
  openDialog('dialog-line');
}

function toggleLineOverride() {
  const mode = document.getElementById('line-split-mode').value;
  document.getElementById('line-override-fields').style.display = mode === 'override' ? '' : 'none';
}

async function saveLine(e) {
  e.preventDefault();
  const id = document.getElementById('line-id').value;
  const splitMode = document.getElementById('line-split-mode').value;
  const payerId = document.getElementById('line-payer').value;
  const body = {
    description: document.getElementById('line-description').value.trim(),
    amount: parseFloat(document.getElementById('line-amount').value),
    category_id: parseInt(document.getElementById('line-category').value),
    notes: document.getElementById('line-notes').value.trim() || null,
    split_mode: splitMode,
    override_share_a: splitMode === 'override' ? parseFloat(document.getElementById('line-override-a').value) : null,
    override_share_b: splitMode === 'override' ? parseFloat(document.getElementById('line-override-b').value) : null,
    payer_person_id: payerId ? parseInt(payerId) : null,
    paid_status: !!payerId,
    line_type: document.getElementById('line-type').value,
  };
  try {
    if (id) {
      await apiFetch(`/api/periods/${currentPeriod.id}/lines/${id}`, { method: 'PUT', body });
      showToast('Regel bijgewerkt', 'success');
    } else {
      await apiFetch(`/api/periods/${currentPeriod.id}/lines`, { method: 'POST', body });
      showToast('Regel toegevoegd', 'success');
    }
    closeDialog('dialog-line');
    await loadLines();
  } catch(err) {
    showToast(`Fout: ${err.message}`, 'error');
  }
}

async function deleteLine(lineId) {
  if (!confirm('Regel verwijderen?')) return;
  try {
    await apiFetch(`/api/periods/${currentPeriod.id}/lines/${lineId}`, { method: 'DELETE' });
    showToast('Regel verwijderd', 'success');
    await loadLines();
  } catch(err) {
    showToast(`Fout: ${err.message}`, 'error');
  }
}

function openSalaryDialog() {
  openDialog('dialog-salary');
}

async function saveSalaries(e) {
  e.preventDefault();
  const salary_a = parseFloat(document.getElementById('salary-a').value);
  const salary_b = parseFloat(document.getElementById('salary-b').value);
  try {
    await apiFetch(`/api/periods/${currentPeriod.id}/salaries`, {
      method: 'PUT',
      body: { salary_a, salary_b }
    });
    closeDialog('dialog-salary');
    showToast('Salarissen opgeslagen', 'success');
    await loadPeriod(currentPeriod.id);
  } catch(err) {
    showToast(`Fout: ${err.message}`, 'error');
  }
}

async function createCurrentPeriod(e) {
  e.preventDefault();
  const salary_a = parseFloat(document.getElementById('init-salary-a').value);
  const salary_b = parseFloat(document.getElementById('init-salary-b').value);
  try {
    const period = await apiFetch('/api/periods', { method: 'POST', body: { salary_a, salary_b } });
    // Genereer regels van templates
    await apiFetch(`/api/periods/${period.id}/generate`, { method: 'POST' });
    document.getElementById('new-period-section').style.display = 'none';
    history.replaceState(null, '', `/periode/${period.id}`);
    await loadPeriod(period.id);
    showToast('Periode aangemaakt', 'success');
  } catch(err) {
    showToast(`Fout: ${err.message}`, 'error');
  }
}

async function copyToNext() {
  if (!currentPeriod) return;
  // Check of de volgende periode al bestaat
  const nav = await apiFetch(`/api/periods/navigate?direction=next&from_id=${currentPeriod.id}`);
  if (nav.exists) {
    // Volgende periode bestaat al — direct kopiëren
    try {
      const res = await apiFetch(`/api/periods/${currentPeriod.id}/copy-to-next`, { method: 'POST' });
      showToast(`${res.copied} regel(s) gekopieerd naar volgende periode`, 'success');
      history.pushState(null, '', `/periode/${res.period_id}`);
      await loadPeriod(res.period_id);
    } catch(err) {
      showToast(`Fout: ${err.message}`, 'error');
    }
  } else {
    // Volgende periode bestaat nog niet — vraag salarissen
    const d = new Date(nav.start_iso);
    document.getElementById('copy-to-next-msg').textContent =
      `De periode voor ${d.toLocaleDateString('nl-NL', { month: 'long', year: 'numeric' })} bestaat nog niet. Voer de salarissen in:`;
    document.getElementById('copy-salary-a').value = currentPeriod.salary_a;
    document.getElementById('copy-salary-b').value = currentPeriod.salary_b;
    // Persoonsnamen invullen
    if (persons.length >= 2) {
      document.getElementById('copy-salary-a-label').firstChild.textContent = `Salaris ${persons[0].name} (€)`;
      document.getElementById('copy-salary-b-label').firstChild.textContent = `Salaris ${persons[1].name} (€)`;
    }
    openDialog('dialog-copy-to-next');
  }
}

async function submitCopyToNext(e) {
  e.preventDefault();
  const salary_a = parseFloat(document.getElementById('copy-salary-a').value);
  const salary_b = parseFloat(document.getElementById('copy-salary-b').value);
  try {
    const res = await apiFetch(
      `/api/periods/${currentPeriod.id}/copy-to-next?salary_a=${salary_a}&salary_b=${salary_b}`,
      { method: 'POST' }
    );
    closeDialog('dialog-copy-to-next');
    showToast(`Periode aangemaakt en ${res.copied} regel(s) gekopieerd`, 'success');
    history.pushState(null, '', `/periode/${res.period_id}`);
    await loadPeriod(res.period_id);
  } catch(err) {
    showToast(`Fout: ${err.message}`, 'error');
  }
}

async function navigate(direction) {
  if (!currentPeriod) return;
  const res = await apiFetch(`/api/periods/navigate?direction=${direction}&from_id=${currentPeriod.id}`);
  if (res.exists) {
    history.pushState(null, '', `/periode/${res.period_id}`);
    await loadPeriod(res.period_id);
  } else {
    // Vraag salarissen voor nieuwe periode
    document.getElementById('new-period-start-iso').value = res.start_iso;
    const d = new Date(res.start_iso);
    document.getElementById('new-period-msg').textContent =
      `Er bestaat nog geen periode voor ${d.toLocaleDateString('nl-NL', { month: 'long', year: 'numeric' })}. Voer de salarissen in:`;
    openDialog('dialog-new-period');
  }
}

async function createNavigatedPeriod(e) {
  e.preventDefault();
  const startIso = document.getElementById('new-period-start-iso').value;
  const salary_a = parseFloat(document.getElementById('new-period-salary-a').value);
  const salary_b = parseFloat(document.getElementById('new-period-salary-b').value);
  try {
    const url = `/api/periods/for-start?start_iso=${encodeURIComponent(startIso)}&salary_a=${salary_a}&salary_b=${salary_b}`;
    const period = await apiFetch(url, { method: 'POST' });
    await apiFetch(`/api/periods/${period.id}/generate`, { method: 'POST' });
    closeDialog('dialog-new-period');
    history.pushState(null, '', `/periode/${period.id}`);
    await loadPeriod(period.id);
    showToast('Periode aangemaakt', 'success');
  } catch(err) {
    showToast(`Fout: ${err.message}`, 'error');
  }
}

// ── CSV Import ────────────────────────────────────────────────────────────────

let csvPreviewData = null;  // opslaan voor confirm stap

function openCsvImport() {
  if (!currentPeriod) return;
  // Reset naar upload stap
  document.getElementById('csv-step-upload').style.display = '';
  document.getElementById('csv-step-review').style.display = 'none';
  document.getElementById('form-csv-upload').reset();
  openDialog('dialog-csv-import');
}

function csvBackToUpload() {
  document.getElementById('csv-step-upload').style.display = '';
  document.getElementById('csv-step-review').style.display = 'none';
  csvPreviewData = null;
}

async function uploadCsv(e) {
  e.preventDefault();
  const fileInput = document.getElementById('csv-file');
  const file = fileInput.files[0];
  if (!file) { showToast('Selecteer een CSV-bestand', 'error'); return; }

  const btn = document.getElementById('csv-upload-btn');
  btn.disabled = true;
  btn.textContent = 'Analyseren…';

  const formData = new FormData();
  formData.append('file', file);

  try {
    const res = await fetch(`/api/periods/${currentPeriod.id}/import-csv/preview`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || `HTTP ${res.status}`);
    }
    csvPreviewData = await res.json();
    renderCsvPreview(csvPreviewData);
  } catch(err) {
    showToast(`Fout: ${err.message}`, 'error');
  } finally {
    btn.disabled = false;
    btn.textContent = 'Analyseren';
  }
}

function renderCsvPreview(data) {
  document.getElementById('csv-step-upload').style.display = 'none';
  document.getElementById('csv-step-review').style.display = '';

  const totalFound = data.matched.length + data.maybe_matched.length + data.unmatched.length;
  document.getElementById('csv-summary').innerHTML =
    `<strong>${totalFound}</strong> transacties gevonden in de periode` +
    (data.skipped ? ` (${data.skipped} buiten datumbereik overgeslagen)` : '') + '.';

  const content = document.getElementById('csv-review-content');
  let html = '';

  // Groep 1: Gematcht (auto-geselecteerd)
  if (data.matched.length) {
    html += csvGroupHtml('✅ Gematcht', data.matched, 'match', true);
  }

  // Groep 2: Mogelijk gematcht
  if (data.maybe_matched.length) {
    html += csvGroupHtml('❓ Mogelijk gematcht', data.maybe_matched, 'maybe', false);
  }

  // Groep 3: Niet gematcht
  if (data.unmatched.length) {
    html += csvGroupHtml('➕ Niet gematcht (toevoegen als nieuwe regel?)', data.unmatched, 'new', false);
  }

  if (!totalFound) {
    html = '<div class="empty-state">Geen transacties gevonden in deze periode.</div>';
  }

  content.innerHTML = html;
}

function csvGroupHtml(title, items, groupType, defaultChecked) {
  let html = `<h4 style="font-size:0.85rem;margin:0.75rem 0 0.4rem;color:var(--text-primary)">${title} (${items.length})</h4>`;
  html += '<table class="csv-review-table"><thead><tr>';
  html += '<th style="width:30px"><input type="checkbox" onchange="csvToggleGroup(this, \''+groupType+'\')" ' + (defaultChecked ? 'checked' : '') + '></th>';
  html += '<th>Datum</th><th>Bedrag</th><th>Tegenpartij</th>';
  if (groupType !== 'new') {
    html += '<th>→ Match</th><th>Score</th>';
  }
  html += '</tr></thead><tbody>';

  items.forEach((item, i) => {
    const t = item.transaction;
    const isExpense = t.amount < 0;
    const checked = defaultChecked ? 'checked' : '';

    html += `<tr>`;
    html += `<td><input type="checkbox" class="csv-cb csv-cb-${groupType}" data-group="${groupType}" data-index="${i}" ${checked}></td>`;
    html += `<td style="font-size:0.8rem">${escHtml(t.date)}</td>`;
    html += `<td class="text-right text-mono ${isExpense ? '' : 'text-income'}" style="font-size:0.8rem">${formatEur(Math.abs(t.amount))}</td>`;
    html += `<td style="font-size:0.8rem" title="${escHtml(t.description)}">${escHtml(t.counterparty || t.description).substring(0, 40)}</td>`;

    if (groupType !== 'new') {
      const confidence = item.confidence;
      const badgeClass = confidence >= 70 ? 'badge-success' : (confidence >= 30 ? 'badge-warning' : 'badge-secondary');
      html += `<td style="font-size:0.8rem">${escHtml(item.matched_line_description || '–')}</td>`;
      html += `<td><span class="badge ${badgeClass}">${confidence.toFixed(0)}%</span></td>`;
    }
    html += '</tr>';
  });

  html += '</tbody></table>';
  return html;
}

function csvToggleGroup(masterCb, groupType) {
  document.querySelectorAll(`.csv-cb-${groupType}`).forEach(cb => {
    cb.checked = masterCb.checked;
  });
}

async function confirmCsvImport() {
  if (!csvPreviewData || !currentPeriod) return;

  // Verzamel geselecteerde matches
  const matchesToApply = [];
  const newLines = [];

  // Matched items
  document.querySelectorAll('.csv-cb-match:checked').forEach(cb => {
    const idx = parseInt(cb.dataset.index);
    const item = csvPreviewData.matched[idx];
    if (item.matched_line_id) {
      matchesToApply.push({ line_id: item.matched_line_id, mark_paid: true });
    }
  });

  // Maybe matched items
  document.querySelectorAll('.csv-cb-maybe:checked').forEach(cb => {
    const idx = parseInt(cb.dataset.index);
    const item = csvPreviewData.maybe_matched[idx];
    if (item.matched_line_id) {
      matchesToApply.push({ line_id: item.matched_line_id, mark_paid: true });
    }
  });

  // New items (niet-gematchte transacties als nieuwe regel)
  document.querySelectorAll('.csv-cb-new:checked').forEach(cb => {
    const idx = parseInt(cb.dataset.index);
    const item = csvPreviewData.unmatched[idx];
    newLines.push(item.transaction);
  });

  if (!matchesToApply.length && !newLines.length) {
    showToast('Selecteer minimaal één transactie om te importeren', 'error');
    return;
  }

  try {
    const res = await apiFetch(`/api/periods/${currentPeriod.id}/import-csv/confirm`, {
      method: 'POST',
      body: { matches_to_apply: matchesToApply, new_lines: newLines },
    });
    closeDialog('dialog-csv-import');
    showToast(res.message, 'success');
    csvPreviewData = null;
    await loadLines();
  } catch(err) {
    showToast(`Fout: ${err.message}`, 'error');
  }
}

init();

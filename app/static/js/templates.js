// Template beheer pagina

let categories = [];

async function init() {
  categories = await apiFetch('/api/categories');
  fillCategorySelect(document.getElementById('tpl-category'), categories);
  await loadTemplates();

  // Override som indicator
  ['tpl-override-a', 'tpl-override-b'].forEach(id => {
    document.getElementById(id).addEventListener('input', updateOverrideSum);
  });
}

function fillCategorySelect(sel, cats, selectedId) {
  sel.innerHTML = '<option value="">-- Kies categorie --</option>' +
    cats.map(c => `<option value="${c.id}" ${c.id == selectedId ? 'selected' : ''}>${escHtml(c.name)}</option>`).join('');
}

function escHtml(str) { return String(str).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }

async function loadTemplates() {
  const tpls = await apiFetch('/api/templates');
  const container = document.getElementById('tpl-list');
  if (!tpls.length) { container.innerHTML = '<div class="empty-state">Nog geen sjablonen aangemaakt.</div>'; return; }
  container.innerHTML = `
    <table>
      <thead>
        <tr>
          <th>Omschrijving</th>
          <th class="text-right">Bedrag</th>
          <th>Categorie</th>
          <th>Verdeling</th>
          <th>Actief</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        ${tpls.map(t => `
          <tr class="${t.line_type === 'income' ? 'income-row' : ''}">
            <td>${escHtml(t.description)}${t.line_type === 'income' ? ' <span class="badge badge-income">Inkomsten</span>' : ''}</td>
            <td class="text-right text-mono ${t.line_type === 'income' ? 'text-income' : ''}">${t.line_type === 'income' ? '+' : ''}${formatEur(t.amount)}</td>
            <td>${escHtml(t.category_name)}</td>
            <td><span class="badge ${t.split_mode === 'draagkracht' ? 'badge-secondary' : 'badge-info'}">${splitModeLabel(t)}</span></td>
            <td>
              <button class="pill-toggle ${t.active ? 'active' : 'inactive'}" onclick="toggleTemplate(${t.id})">
                ${t.active ? 'Actief' : 'Inactief'}
              </button>
            </td>
            <td>
              <span class="actions-cell">
                <button class="btn-icon" onclick="editTemplate(${t.id})" title="Bewerken">&#9998;</button>
                <button class="btn-icon danger" onclick="deleteTemplate(${t.id}, '${escHtml(t.description)}')" title="Verwijderen">&#10005;</button>
              </span>
            </td>
          </tr>
        `).join('')}
      </tbody>
    </table>
  `;
}

function splitModeLabel(t) {
  if (t.split_mode === 'draagkracht') return 'Draagkracht';
  return `${t.override_share_a}% / ${t.override_share_b}%`;
}

function toggleOverrideFields() {
  const mode = document.getElementById('tpl-split-mode').value;
  document.getElementById('override-fields').style.display = mode === 'override' ? '' : 'none';
}

function updateOverrideSum() {
  const a = parseFloat(document.getElementById('tpl-override-a').value) || 0;
  const b = parseFloat(document.getElementById('tpl-override-b').value) || 0;
  const sum = Math.round((a + b) * 100) / 100;
  const el = document.getElementById('override-sum-indicator');
  el.textContent = `Totaal: ${sum}% (moet exact 100% zijn)`;
  el.style.color = Math.abs(sum - 100) < 0.001 ? 'var(--success)' : 'var(--danger)';
}

function openNewTemplate() {
  document.getElementById('tpl-id').value = '';
  document.getElementById('tpl-dialog-title').textContent = 'Nieuw sjabloon';
  document.getElementById('form-template').reset();
  document.getElementById('tpl-type').value = 'expense';
  fillCategorySelect(document.getElementById('tpl-category'), categories);
  document.getElementById('tpl-active').checked = true;
  document.getElementById('override-fields').style.display = 'none';
  openDialog('dialog-template');
}

async function editTemplate(id) {
  const t = await apiFetch(`/api/templates`);
  const tpl = t.find(x => x.id === id);
  if (!tpl) { showToast('Sjabloon niet gevonden', 'error'); return; }

  document.getElementById('tpl-id').value = tpl.id;
  document.getElementById('tpl-dialog-title').textContent = 'Sjabloon bewerken';
  document.getElementById('tpl-description').value = tpl.description;
  document.getElementById('tpl-amount').value = tpl.amount;
  fillCategorySelect(document.getElementById('tpl-category'), categories, tpl.category_id);
  document.getElementById('tpl-notes').value = tpl.notes || '';
  document.getElementById('tpl-type').value = tpl.line_type || 'expense';
  document.getElementById('tpl-split-mode').value = tpl.split_mode;
  document.getElementById('tpl-override-a').value = tpl.override_share_a || '';
  document.getElementById('tpl-override-b').value = tpl.override_share_b || '';
  document.getElementById('tpl-active').checked = tpl.active;
  toggleOverrideFields();
  updateOverrideSum();
  openDialog('dialog-template');
}

async function saveTemplate(e) {
  e.preventDefault();
  const id = document.getElementById('tpl-id').value;
  const splitMode = document.getElementById('tpl-split-mode').value;
  const body = {
    description: document.getElementById('tpl-description').value.trim(),
    amount: parseFloat(document.getElementById('tpl-amount').value),
    category_id: parseInt(document.getElementById('tpl-category').value),
    notes: document.getElementById('tpl-notes').value.trim() || null,
    split_mode: splitMode,
    override_share_a: splitMode === 'override' ? parseFloat(document.getElementById('tpl-override-a').value) : null,
    override_share_b: splitMode === 'override' ? parseFloat(document.getElementById('tpl-override-b').value) : null,
    active: document.getElementById('tpl-active').checked,
    line_type: document.getElementById('tpl-type').value,
  };
  try {
    if (id) {
      await apiFetch(`/api/templates/${id}`, { method: 'PUT', body });
      showToast('Sjabloon bijgewerkt', 'success');
    } else {
      await apiFetch('/api/templates', { method: 'POST', body });
      showToast('Sjabloon aangemaakt', 'success');
    }
    closeDialog('dialog-template');
    await loadTemplates();
  } catch(err) {
    showToast(`Fout: ${err.message}`, 'error');
  }
}

async function toggleTemplate(id) {
  try {
    await apiFetch(`/api/templates/${id}/toggle`, { method: 'PATCH' });
    await loadTemplates();
  } catch(err) {
    showToast(`Fout: ${err.message}`, 'error');
  }
}

async function deleteTemplate(id, name) {
  if (!confirm(`Sjabloon "${name}" verwijderen?`)) return;
  try {
    await apiFetch(`/api/templates/${id}`, { method: 'DELETE' });
    showToast('Sjabloon verwijderd', 'success');
    await loadTemplates();
  } catch(err) {
    showToast(`Fout: ${err.message}`, 'error');
  }
}

init();

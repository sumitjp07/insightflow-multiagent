'use strict';
const $ = (id) => document.getElementById(id);
function h(tag, cls, text) { const el = document.createElement(tag); if (cls) el.className = cls; if (text != null) el.textContent = text; return el; }
function add(parent, child) { parent.appendChild(child); return child; }
async function api(path, options) { const res = await fetch(path, options); const data = await res.json().catch(() => ({})); if (!res.ok) throw new Error(data.detail || data.message || ('Request failed: ' + res.status)); return data; }
const app = add($('app'), h('div', 'app'));
const side = add(app, h('aside'));
const brand = add(side, h('div', 'brand')); add(brand, h('div', 'logo', 'IF'));
const brandText = add(brand, h('div')); add(brandText, h('h1', null, 'InsightFlow')); add(brandText, h('p', null, 'Data analysis workspace'));
function field(labelText, control) { const wrap = add(side, h('div')); const lab = add(wrap, h('label', null, labelText)); lab.htmlFor = control.id; add(wrap, control); return control; }
const datasetSel = h('select'); datasetSel.id = 'dataset'; field('Dataset', datasetSel);
const fileInput = h('input'); fileInput.id = 'file'; fileInput.type = 'file'; fileInput.accept = '.csv,.xlsx'; field('Upload CSV or Excel', fileInput);
const uploadBtn = add(side, h('button', 'ghost', 'Upload dataset')); uploadBtn.type = 'button';
const queryBox = h('textarea'); queryBox.id = 'query'; queryBox.placeholder = 'e.g. Which product and region lead total revenue?'; field('Question', queryBox);
const runBtn = add(side, h('button', 'primary', 'Run analysis')); runBtn.type = 'button';
const statusBox = add(side, h('div', 'status', 'Ready. Choose a dataset, then ask a question.')); statusBox.setAttribute('role', 'status');
add(side, h('p', 'note', 'Use exact column names. Check that the report answers your question.'));
const main = add(app, h('main'));
const topBar = add(main, h('div', 'top')); const topText = add(topBar, h('div'));
add(topText, h('h2', null, 'Analysis')); add(topText, h('p', null, 'Ask a question about your dataset. The report, data preview and history appear below.'));
const badge = add(topBar, h('span', 'badge', 'Not run yet'));
const kpis = add(main, h('section', 'kpis')); const kpiEls = {};
['Rows', 'Columns', 'Missing values', 'Dataset'].forEach((name) => { const card = add(kpis, h('div', 'kpi')); add(card, h('span', null, name)); kpiEls[name] = add(card, h('strong', null, '—')); });
const card = add(main, h('section', 'card')); const tabBar = add(card, h('div', 'tabs'));
const panels = {}; const tabBtns = {};
['Report', 'Data', 'History'].forEach((name, i) => { const b = add(tabBar, h('button', 'tab' + (i === 0 ? ' active' : ''), name)); b.type = 'button'; tabBtns[name] = b; panels[name] = add(card, h('div', 'panel' + (i === 0 ? '' : ' hidden'))); b.onclick = () => showTab(name); });
function showTab(name) { Object.keys(panels).forEach((k) => { panels[k].classList.toggle('hidden', k !== name); tabBtns[k].classList.toggle('active', k === name); }); }
function emptyState(panel, title, text) { panel.textContent = ''; const box = add(panel, h('div', 'empty')); add(box, h('strong', null, title)); add(box, h('span', null, text)); }
emptyState(panels.Report, 'No report yet', 'Run an analysis and the written report will appear here.');
emptyState(panels.Data, 'No data loaded', 'Choose or upload a dataset to preview its rows.');
emptyState(panels.History, 'No history yet', 'Past analysis runs will be listed here.');
function setStatus(text, isError) { statusBox.textContent = text; statusBox.style.color = isError ? '#fca5a5' : ''; }
async function loadDatasets(selectName) {
  const data = await api('/api/datasets'); const names = (data.datasets || []).map((d) => typeof d === 'string' ? d : (d.id || d.name || d.file_name || d.dataset)).filter(Boolean);
  datasetSel.textContent = ''; names.forEach((n) => { const o = h('option', null, n); o.value = n; add(datasetSel, o); });
  data.datasets.forEach((entry,i)=>{datasetSel.options[i].textContent=entry.name;});
  const active = selectName || data.active_dataset || names[0]; if(active && !names.includes(active)){const o=h("option",null,active); o.value=active; datasetSel.prepend(o);} if (active) datasetSel.value = active;
  return datasetSel.value;
}
function renderTable(records) {
  panels.Data.textContent = ''; if (!records || !records.length) { emptyState(panels.Data, 'No rows to show', 'This dataset returned no preview rows.'); return; }
  const cols = Object.keys(records[0]); const wrap = add(panels.Data, h('div', 'tablewrap')); const table = add(wrap, h('table', 'data'));
  const head = add(table, h('thead')); const hr = add(head, h('tr')); cols.forEach((c) => add(hr, h('th', null, c)));
  const body = add(table, h('tbody')); records.forEach((row) => { const tr = add(body, h('tr')); cols.forEach((c) => add(tr, h('td', null, row[c] == null ? '' : String(row[c])))); });
}
async function loadSummary() {
  const data = await api('/api/dataset-summary'); if (!data.success) throw new Error(data.message || 'Could not load dataset summary.');
  kpiEls.Rows.textContent = data.rows != null ? String(data.rows) : '—';
  kpiEls.Columns.textContent = Array.isArray(data.columns) ? String(data.columns.length) : String(data.columns || '—');
  kpiEls['Missing values'].textContent = data.missing_count != null ? String(data.missing_count) : '—';
  kpiEls.Dataset.textContent = data.dataset || data.file_name || datasetSel.value || '—'; renderTable(data.records || []);
}
async function loadHistory() {
  const data = await api('/api/history'); const sessions = data.sessions || [];
  if (!sessions.length) { emptyState(panels.History, 'No history yet', 'Past analysis runs will be listed here.'); return; }
  panels.History.textContent = ''; const list = add(panels.History, h('div', 'hist'));
  sessions.forEach((s) => { const item = add(list, h('article')); add(item, h('strong', null, s.query || s.question || 'Analysis run')); const meta = [s.file_name, s.created_at || s.timestamp, s.status].filter(Boolean).join(' · '); if (meta) add(item, h('div', 'muted', meta)); });
}
datasetSel.onchange = async () => {
  try { setStatus('Loading ' + datasetSel.value + '...'); const fd = new FormData(); fd.append('file_name', datasetSel.value); await api('/api/switch-dataset', { method: 'POST', body: fd }); await loadSummary(); setStatus('Dataset ready: ' + datasetSel.value); }
  catch (err) { setStatus(err.message, true); }
};
uploadBtn.onclick = async () => {
  const file = fileInput.files[0]; if (!file) { setStatus('Choose a CSV or Excel file first.', true); return; }
  try { setStatus('Uploading ' + file.name + '...'); const fd = new FormData(); fd.append('file', file); const data = await api('/api/upload', { method: 'POST', body: fd }); await loadDatasets(data.file_name || file.name); await loadSummary(); setStatus(data.message || ('Uploaded ' + file.name)); }
  catch (err) { setStatus(err.message, true); }
};
runBtn.onclick = async () => {
  const query = queryBox.value.trim(); if (!query) { setStatus('Write a question first.', true); queryBox.focus(); return; }
  window.dispatchEvent(new CustomEvent('analysis-status',{detail:'pending'}));runBtn.disabled = true; badge.textContent = 'Running'; setStatus('Running analysis. This can take a minute...');
  try {
    const data = await api('/api/run-agent', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ query: query, file_name: datasetSel.value }) });
    if (data.success === false) throw new Error(data.message || 'Analysis failed.');
    panels.Report.textContent = ''; const report = add(panels.Report, h('div', 'report'));
    const md = data.report_markdown || data.report || data.result || '';
    report.textContent = md; report.style.whiteSpace='pre-wrap';
    window.dispatchEvent(new CustomEvent('analysis-status',{detail:'returned'}));
    const download=add(panels.Report,h('a','pdf-btn','Download report PDF')); download.href='/api/download-pdf?run_id='+encodeURIComponent(data.id);
    badge.textContent = data.duration ? ('Done in ' + data.duration) : 'Done'; showTab('Report');
    setStatus(data.mode+' · '+data.status); loadHistory().catch(() => {});
  } catch (err) { window.dispatchEvent(new CustomEvent('analysis-status',{detail:'failed'}));badge.textContent = 'Failed'; setStatus(err.message, true); }
  finally { runBtn.disabled = false; }
};
(async () => { try { await loadDatasets(); await loadSummary(); await loadHistory(); setStatus('Dataset ready: ' + (datasetSel.value || 'none')); } catch (err) { setStatus(err.message, true); } })();

const resetButton=add(side,h('button','ghost','Reset this workspace'));
resetButton.onclick=async()=>{if(confirm('Clear this workspace, its uploads and reports?')){await api('/api/reset',{method:'POST'});location.reload();}};

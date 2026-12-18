// Pages uses the same snapshot as the API, split by ORI prefix.
async function lookup(path) {
  if (!document.body.dataset.static) return fetch(path);
  async function read(name) {
    const response = await fetch(name + '.json');
    if (!response.ok) throw Error();
    return response.json();
  }
  if (path.startsWith('/api/agencies?')) {
    const q = new URL(path, location.href).searchParams.get('q').toUpperCase();
    const matches = Object.entries(await read('names'))
      .filter(([ori, name]) => ori.startsWith(q) || name.toUpperCase().includes(q))
      .slice(0, 50).map(([ori, agency]) => ({ori, agency}));
    return Response.json(matches);
  }
  const [, , , ori, year] = path.split('/');
  const rows = await read(ori.slice(0, 2));
  const row = rows[ori + year];
  if (!row) return new Response(null, {status: 404});
  const [expected, missing, fraction, forgiven, should_exist] = row;
  return Response.json({expected, missing, fraction, forgiven, should_exist,
    metadata: await read('metadata')});
}

'use strict';
const byId = id => document.getElementById(id);
const agency = byId('agency'), year = byId('year'), query = byId('query');
for (let y = 1980; y <= 2005; y++) year.add(new Option(y, y));
let request = 0;
function show(title, detail = '', meta = '') {
  byId('amount').textContent = title;
  byId('detail').textContent = detail;
  byId('meta').textContent = meta;
}
async function fetchData(search) {
  const id = ++request;
  if (search) agency.replaceChildren();
  if (!search && !agency.value) return;
  show('Loading…');
  try {
    if (search) {
      const response = await lookup('/api/agencies?q=' + encodeURIComponent(query.value.trim()));
      if (!response.ok) throw Error();
      const matches = await response.json();
      if (id !== request) return;
      for (const row of matches) agency.add(new Option([row.ori, row.agency].filter(Boolean).join(' · '), row.ori));
      if (!matches.length) return show('No agency found', 'Try another name or ORI.');
      if (matches.length === 50) agency.append(Object.assign(new Option('First 50 matches · refine search', ''), {disabled:true}));
    }
    const response = await lookup('/api/missingness/' + agency.value + '/' + year.value);
    if (id !== request) return;
    if (response.status === 404) return show('No record', 'This agency-year is absent from the export.');
    if (!response.ok) throw Error();
    const r = await response.json();
    if (id !== request) return;
    const source = r.metadata.method + ' · Source file modified ' + r.metadata.source_modified.slice(0,10);
    if (r.fraction === null) return show('No estimate', r.should_exist ?
      'There are no expected records after adjustment.' : 'The model excluded this agency-year.', source);
    show((100 * r.fraction).toFixed(1) + '% estimated missing',
      r.missing + ' of ' + r.expected + ' expected offense-month records appear missing.' +
      (r.forgiven ? ' The December adjustment removed ' + r.forgiven + ' expected records.' : ''), source);
  } catch {
    if (id === request) show('Data unavailable', 'Please reload and retry.');
  }
}
document.querySelector('form').onsubmit = event => { event.preventDefault(); fetchData(true); };
agency.onchange = year.onchange = () => { if (agency.value) fetchData(false); };
fetchData(true);

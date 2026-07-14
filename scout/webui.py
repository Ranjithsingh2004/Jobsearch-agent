"""Single-file control-room UI served at /. Dark navy + cyan, mobile-first.
All state changes go through the JSON API with the admin password in a header;
secrets are write-only (the API never returns stored key values)."""

PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Job Scout · Control Room</title>
<style>
  :root { --bg:#0b1220; --panel:#111a2e; --line:#1e293b; --text:#e2e8f0;
          --dim:#94a3b8; --cyan:#22d3ee; --green:#34d399; --red:#f87171; --amber:#fbbf24; }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--text);
         font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif; }
  .wrap { max-width:680px; margin:0 auto; padding:20px 14px 60px; }
  h1 { font-size:20px; margin:6px 0 2px; } h1 span { color:var(--cyan); }
  .sub { color:var(--dim); font-size:13px; margin-bottom:18px; }
  .card { background:var(--panel); border:1px solid var(--line); border-radius:12px;
          padding:16px; margin-bottom:14px; }
  .card h2 { font-size:14px; margin:0 0 10px; color:var(--cyan);
             text-transform:uppercase; letter-spacing:.06em; }
  label { display:block; font-size:12px; color:var(--dim); margin:10px 0 4px; }
  input, textarea, select { width:100%; background:#0d1526; border:1px solid var(--line);
          color:var(--text); border-radius:8px; padding:10px 12px; font-size:14px; }
  textarea { min-height:90px; font-family:ui-monospace,Menlo,monospace; font-size:12.5px; }
  button { background:var(--cyan); color:#04222b; border:0; border-radius:8px;
           padding:11px 16px; font-size:14px; font-weight:700; cursor:pointer; width:100%;
           margin-top:12px; }
  button.ghost { background:transparent; border:1px solid var(--line); color:var(--text); }
  button:disabled { opacity:.5; }
  .row { display:flex; gap:10px; } .row > * { flex:1; }
  .pill { display:inline-block; border-radius:999px; padding:3px 10px; font-size:11px;
          font-weight:700; margin:0 6px 6px 0; }
  .ok  { background:rgba(52,211,153,.15); color:var(--green); }
  .no  { background:rgba(248,113,113,.15); color:var(--red); }
  .warn{ background:rgba(251,191,36,.15);  color:var(--amber); }
  .hint { font-size:12px; color:var(--dim); margin-top:6px; line-height:1.5; }
  .hint a { color:var(--cyan); text-decoration:none; }
  #msg { font-size:13px; margin-top:10px; min-height:18px; }
  pre { background:#0d1526; border:1px solid var(--line); border-radius:8px;
        padding:10px; font-size:11.5px; overflow:auto; color:var(--dim); }
  .hidden { display:none; }
</style>
</head>
<body>
<div class="wrap">
  <h1>Job Scout <span>·</span> Control Room</h1>
  <div class="sub">Daily AI job digest · runs itself at 6:30-7:30 AM IST</div>

  <div id="lock" class="card">
    <h2 id="lockTitle">Unlock</h2>
    <label for="pw">Admin password</label>
    <input id="pw" type="password" autocomplete="current-password">
    <div id="pwConfirmWrap" class="hidden">
      <label for="pw2">Confirm password</label>
      <input id="pw2" type="password" autocomplete="new-password">
      <div class="hint">First-time setup. This password protects your keys and settings.
        Store it safely; there is no reset flow.</div>
    </div>
    <button id="unlockBtn">Continue</button>
    <div id="msg"></div>
  </div>

  <div id="app" class="hidden">
    <div class="card">
      <h2>Status</h2>
      <div id="statusPills"></div>
      <div id="lastRun" class="hint"></div>
      <div class="row">
        <button id="runBtn">Run now</button>
        <button id="digestBtn" class="ghost">View last digest</button>
      </div>
      <div id="runOut"></div>
    </div>

    <div class="card">
      <h2>API keys &amp; email</h2>
      <div class="hint">Keys are write-only: saved values never leave the server.
        A filled field replaces the stored value; blank keeps it.</div>
      <label>OpenRouter API key · <a href="https://openrouter.ai/keys" target="_blank">get free key</a></label>
      <input id="openrouter_api_key" type="password" placeholder="">
      <label>NVIDIA NIM API key · <a href="https://build.nvidia.com" target="_blank">get free key</a> (failover)</label>
      <input id="nvidia_api_key" type="password" placeholder="">
      <label>Adzuna App ID + Key · <a href="https://developer.adzuna.com" target="_blank">free, best India coverage</a></label>
      <div class="row">
        <input id="adzuna_app_id" type="password" placeholder="app id">
        <input id="adzuna_app_key" type="password" placeholder="app key">
      </div>
      <label>Jooble API key · <a href="https://jooble.org/api/about" target="_blank">free</a> (optional)</label>
      <input id="jooble_api_key" type="password" placeholder="">
      <label>Gmail address (digest sender)</label>
      <input id="smtp_user" type="email" placeholder="you@gmail.com">
      <label>Gmail app password · <a href="https://myaccount.google.com/apppasswords" target="_blank">create (needs 2FA)</a></label>
      <input id="smtp_password" type="password" placeholder="16-character app password">
      <label>Send digest to</label>
      <input id="email_to" type="email" placeholder="you@gmail.com">
    </div>

    <div class="card">
      <h2>Search settings</h2>
      <label>Search terms (one per line)</label>
      <textarea id="search_terms"></textarea>
      <label>Locations (one per line)</label>
      <textarea id="locations" style="min-height:60px"></textarea>
      <div class="row">
        <div><label>Min score for top matches</label><input id="min_score" type="number" min="0" max="100"></div>
        <div><label>Email on zero-match days</label>
          <select id="send_empty_digest"><option value="true">Yes (heartbeat)</option><option value="false">No</option></select>
        </div>
      </div>
      <label>Greenhouse boards to watch (comma separated)</label>
      <input id="greenhouse_boards" type="text">
      <label>Lever companies to watch (comma separated)</label>
      <input id="lever_companies" type="text">
    </div>

    <div class="card">
      <h2>Resume (what jobs are scored against)</h2>
      <textarea id="resume" style="min-height:180px"></textarea>
    </div>

    <button id="saveBtn">Save everything</button>
    <div id="saveMsg" class="hint"></div>
  </div>
</div>

<script>
let PW = null, INIT = false;
const $ = id => document.getElementById(id);
const api = (path, body) => fetch(path, {method:'POST',
  headers:{'Content-Type':'application/json'},
  body: JSON.stringify(body||{})}).then(async r => {
    const j = await r.json().catch(()=>({}));
    if (!r.ok) throw new Error(j.detail || r.statusText);
    return j;
  });

async function boot() {
  const b = await fetch('/api/bootstrap').then(r=>r.json());
  INIT = b.initialized;
  if (!INIT) { $('lockTitle').textContent = 'Create admin password';
               $('pwConfirmWrap').classList.remove('hidden'); }
  if (!b.blob_enabled) $('msg').innerHTML =
    '<span class="pill warn">Blob store not connected: create a PRIVATE Blob store in the Vercel dashboard (Storage tab), connect it to this project, then redeploy.</span>';
}
boot();

$('unlockBtn').onclick = async () => {
  const pw = $('pw').value;
  if (!INIT) {
    if (pw.length < 8) return $('msg').textContent = 'Use at least 8 characters.';
    if (pw !== $('pw2').value) return $('msg').textContent = 'Passwords do not match.';
    try { const res = await api('/api/config', {new_password: pw, config:{}});
          PW = pw; show(res); } catch(e){ $('msg').textContent = e.message; }
  } else {
    try { const res = await api('/api/login', {password: pw}); PW = pw; show(res); }
    catch(e){ $('msg').textContent = 'Wrong password.'; }
  }
};

function pills(s) {
  const p = (ok, labelOk, labelNo) =>
    `<span class="pill ${ok?'ok':'no'}">${ok?labelOk:labelNo}</span>`;
  let h = p(s.secrets_set.openrouter_api_key || s.secrets_set.nvidia_api_key,
            'LLM ready', 'LLM key missing');
  h += p(s.secrets_set.smtp_user && s.secrets_set.smtp_password && s.secrets_set.email_to,
         'Email ready', 'Email not configured');
  h += p(s.secrets_set.adzuna_app_id && s.secrets_set.adzuna_app_key,
         'Adzuna on', 'Adzuna off (India coverage)');
  h += p(s.secrets_set.jooble_api_key, 'Jooble on', 'Jooble off');
  if (s.blob_access === 'public')
    h += '<span class="pill warn">Blob store is PUBLIC: recreate it as Private for key safety</span>';
  return h;
}

function show(res) {
  $('lock').classList.add('hidden'); $('app').classList.remove('hidden');
  $('statusPills').innerHTML = pills(res);
  const lr = res.last_run;
  $('lastRun').textContent = lr && lr.started_at
    ? `Last run: ${lr.started_at.slice(0,16).replace('T',' ')} UTC · ${lr.status||''} · top ${lr.top??'-'} / new ${lr.new??'-'} · email ${lr.email_sent?'sent':'not sent'}`
    : 'No runs yet. Save your keys, then hit Run now.';
  const s = res.search, pr = res.profile;
  $('search_terms').value = (s.search_terms||[]).join('\n');
  $('locations').value = (s.locations||[]).join('\n');
  $('min_score').value = s.min_score; 
  $('send_empty_digest').value = String(!!s.send_empty_digest);
  $('greenhouse_boards').value = (s.greenhouse_boards||[]).join(', ');
  $('lever_companies').value = (s.lever_companies||[]).join(', ');
  $('resume').value = pr.resume || '';
  for (const k in res.secrets_set)
    if ($(k)) $(k).placeholder = res.secrets_set[k] ? '•••• saved' : ($(k).placeholder||'');
}

$('saveBtn').onclick = async () => {
  const secrets = {};
  for (const k of ['openrouter_api_key','nvidia_api_key','adzuna_app_id','adzuna_app_key',
                   'jooble_api_key','smtp_user','smtp_password','email_to'])
    if ($(k).value.trim()) secrets[k] = $(k).value.trim();
  const body = { password: PW, config: { secrets,
    search: {
      search_terms: $('search_terms').value.split('\n').map(x=>x.trim()).filter(Boolean),
      locations: $('locations').value.split('\n').map(x=>x.trim()).filter(Boolean),
      min_score: parseInt($('min_score').value||'65'),
      send_empty_digest: $('send_empty_digest').value === 'true',
      greenhouse_boards: $('greenhouse_boards').value.split(',').map(x=>x.trim()).filter(Boolean),
      lever_companies: $('lever_companies').value.split(',').map(x=>x.trim()).filter(Boolean),
    },
    profile: { resume: $('resume').value } } };
  $('saveBtn').disabled = true; $('saveMsg').textContent = 'Saving...';
  try { const res = await api('/api/config', body); show(res);
        $('saveMsg').textContent = 'Saved.'; 
        for (const k in body.config.secrets) $(k).value = '';
  } catch(e){ $('saveMsg').textContent = 'Save failed: ' + e.message; }
  $('saveBtn').disabled = false;
};

$('runBtn').onclick = async () => {
  $('runBtn').disabled = true; $('runBtn').textContent = 'Running (up to ~4 min)...';
  $('runOut').innerHTML = '';
  try {
    const r = await api('/api/run', {password: PW});
    $('runOut').innerHTML = '<pre>' + JSON.stringify(r, null, 2) + '</pre>';
  } catch(e){ $('runOut').innerHTML = '<pre>Run failed: ' + e.message + '</pre>'; }
  $('runBtn').disabled = false; $('runBtn').textContent = 'Run now';
};

$('digestBtn').onclick = async () => {
  try {
    const r = await api('/api/digest', {password: PW});
    if (!r.html) return alert('No digest yet. Run the scout once.');
    const w = window.open('', '_blank'); w.document.write(r.html); w.document.close();
  } catch(e){ alert(e.message); }
};
</script>
</body>
</html>"""

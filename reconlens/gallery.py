"""Renders the self-contained HTML gallery: one file, vanilla JS, no server needed beyond file:// access to
the screenshots/ folder next to it. All result data is embedded as JSON and rendered through DOM APIs
(`textContent`, not string-built `innerHTML`) so a hostile page title or header value can't inject markup.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from .models import Result

_CSS = """
:root{--bg:#0b1220;--panel:#111a2c;--grid:#22304a;--text:#dbe7ff;--muted:#8aa0c4;
--teal:#2dd4bf;--amber:#fbbf24;--coral:#fb7185;--violet:#a78bfa;--blue:#60a5fa}
*{box-sizing:border-box} body{margin:0;background:var(--bg);color:var(--text);font:14px/1.5 system-ui,sans-serif}
header{padding:24px 24px 12px;max-width:1400px;margin:0 auto}
h1{margin:0 0 4px;font-size:26px} p.sub{color:var(--muted);margin:0 0 16px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;margin-bottom:16px}
.tile{background:var(--panel);border:1px solid var(--grid);border-radius:10px;padding:12px}
.tile b{display:block;font-size:22px;color:var(--teal)} .tile span{color:var(--muted);font-size:11px}
.toolbar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;max-width:1400px;margin:0 auto 16px;padding:0 24px}
.toolbar input[type=text]{background:var(--panel);border:1px solid var(--grid);color:var(--text);
border-radius:8px;padding:8px 12px;flex:1;min-width:180px}
.chip{background:var(--panel);border:1px solid var(--grid);color:var(--muted);border-radius:999px;
padding:6px 14px;cursor:pointer;font-size:12px;user-select:none}
.chip.active{background:var(--teal);color:#06231f;border-color:var(--teal);font-weight:700}
select{background:var(--panel);border:1px solid var(--grid);color:var(--text);border-radius:8px;padding:7px 10px}
#grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:16px;max-width:1400px;
margin:0 auto;padding:0 24px 40px}
.card{background:var(--panel);border:1px solid var(--grid);border-radius:12px;overflow:hidden;cursor:pointer;
transition:transform .1s, border-color .1s} .card:hover{transform:translateY(-2px);border-color:var(--blue)}
.thumb{width:100%;aspect-ratio:16/10;object-fit:cover;object-position:top;background:#06101f;display:block}
.thumb.noimg{display:flex;align-items:center;justify-content:center;color:var(--coral);font-size:12px}
.card .body{padding:10px 12px}
.card .title{font-weight:700;font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.card .url{color:var(--muted);font-size:11px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-bottom:6px}
.badges{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px}
.badge{font-size:10px;font-weight:700;padding:2px 7px;border-radius:999px}
.b-admin{background:#2a2113;color:var(--amber)} .b-login{background:#241a33;color:var(--violet)}
.b-dup{background:#1a2433;color:var(--blue)} .b-err{background:#2a1620;color:var(--coral)}
.b-risk{background:#12263a;color:var(--teal)} .b-tech{background:#16213a;color:var(--muted);font-weight:500}
.hidden{display:none !important}
#modal{position:fixed;inset:0;background:rgba(5,9,18,.88);display:flex;align-items:center;justify-content:center;
padding:24px;z-index:50} #modal.hidden{display:none}
.modal-box{background:var(--panel);border:1px solid var(--grid);border-radius:14px;max-width:1000px;
max-height:90vh;overflow:auto;width:100%;padding:20px}
.modal-box img{width:100%;border-radius:8px;border:1px solid var(--grid)}
.close{float:right;background:none;border:none;color:var(--muted);font-size:20px;cursor:pointer}
dl{display:grid;grid-template-columns:140px 1fr;gap:6px 12px;font-size:12px;margin:14px 0}
dt{color:var(--muted)} dd{margin:0;word-break:break-all}
.reasons li{color:var(--amber);font-size:12px} details{margin-top:10px;font-size:12px;color:var(--muted)}
footer{max-width:1400px;margin:0 auto;padding:0 24px 40px;color:var(--muted);font-size:12px}
"""

_FILTERS = [
    ("all", "All"),
    ("admin", "Admin panels"),
    ("login", "Login pages"),
    ("duplicates", "Duplicate groups"),
    ("errors", "Errors"),
]


def _risk_band(score: int) -> str:
    if score >= 60:
        return "var(--coral)"
    if score >= 30:
        return "var(--amber)"
    return "var(--teal)"


def build_gallery(results: list[Result], out_dir: str | Path, *, scan_url: str = "") -> Path:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    admin_count = sum(1 for r in results if r.is_admin_panel)
    login_count = sum(1 for r in results if r.is_login)
    dup_groups = len({r.duplicate_group for r in results if r.duplicate_group is not None})
    error_count = sum(1 for r in results if r.error)

    payload = [asdict(r) for r in results]
    data_json = json.dumps(payload, ensure_ascii=False).replace("</script", "<\\/script")

    tiles = "".join(
        f'<div class="tile"><b>{v}</b><span>{k}</span></div>'
        for k, v in [
            ("targets scanned", len(results)),
            ("admin panels", admin_count),
            ("login pages", login_count),
            ("duplicate groups", dup_groups),
            ("errors", error_count),
        ]
    )
    chips = "".join(
        f'<div class="chip{" active" if key == "all" else ""}" data-filter="{key}">{label}</div>'
        for key, label in _FILTERS
    )
    generated = datetime.now(tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ReconLens gallery</title><style>{_CSS}</style></head><body>
<header><h1>ReconLens gallery</h1>
<p class="sub">{len(results)} targets · generated {generated}{" · " + scan_url if scan_url else ""}</p>
<div class="tiles">{tiles}</div></header>
<div class="toolbar">
<input type="text" id="search" placeholder="Search title, URL or technology...">
{chips}
<select id="sort"><option value="risk">Sort: risk (high first)</option><option value="title">Sort: title A-Z</option>
<option value="load">Sort: slowest first</option></select>
</div>
<div id="grid"></div>
<footer>Only crawl/screenshot hosts you own or are authorised to test. Risk scores are heuristic signals for
triage, not a vulnerability assessment.</footer>
<div id="modal" class="hidden"><div class="modal-box"><button class="close" id="modalClose">&times;</button>
<div id="modalBody"></div></div></div>
<script type="application/json" id="data">{data_json}</script>
<script>
const DATA = JSON.parse(document.getElementById('data').textContent);
let activeFilter = 'all', hideDuplicates = true, sortKey = 'risk', query = '';

function riskColor(s) {{ return s >= 60 ? 'var(--coral)' : s >= 30 ? 'var(--amber)' : 'var(--teal)'; }}

function matches(r) {{
  if (query) {{
    const hay = (r.title + ' ' + r.url + ' ' + (r.technologies||[]).join(' ')).toLowerCase();
    if (!hay.includes(query)) return false;
  }}
  if (activeFilter === 'admin') return r.is_admin_panel;
  if (activeFilter === 'login') return r.is_login;
  if (activeFilter === 'duplicates') return r.duplicate_group !== null;
  if (activeFilter === 'errors') return !!r.error;
  return true;
}}

function visible() {{
  let rows = DATA.filter(matches);
  if (hideDuplicates && activeFilter !== 'duplicates') rows = rows.filter(r => !r.is_duplicate_of_group_leader);
  if (sortKey === 'risk') rows.sort((a, b) => b.risk_score - a.risk_score);
  else if (sortKey === 'title') rows.sort((a, b) => (a.title||a.url).localeCompare(b.title||b.url));
  else if (sortKey === 'load') rows.sort((a, b) => b.load_ms - a.load_ms);
  return rows;
}}

function dupCount(groupId) {{ return DATA.filter(r => r.duplicate_group === groupId).length; }}

function card(r) {{
  const el = document.createElement('div');
  el.className = 'card';
  if (r.screenshot) {{
    const img = document.createElement('img');
    img.className = 'thumb'; img.loading = 'lazy'; img.src = 'screenshots/' + r.screenshot;
    img.alt = r.title || r.url;
    el.appendChild(img);
  }} else {{
    const d = document.createElement('div'); d.className = 'thumb noimg'; d.textContent = 'no screenshot'; el.appendChild(d);
  }}
  const body = document.createElement('div'); body.className = 'body';
  const t = document.createElement('div'); t.className = 'title'; t.textContent = r.title || '(no title)';
  const u = document.createElement('div'); u.className = 'url'; u.textContent = r.url;
  body.appendChild(t); body.appendChild(u);
  const badges = document.createElement('div'); badges.className = 'badges';
  const riskBadge = document.createElement('span'); riskBadge.className = 'badge b-risk';
  riskBadge.style.color = riskColor(r.risk_score); riskBadge.textContent = 'risk ' + r.risk_score;
  badges.appendChild(riskBadge);
  if (r.is_admin_panel) {{ const b = document.createElement('span'); b.className = 'badge b-admin';
    b.textContent = r.admin_panel_name ? 'ADMIN: ' + r.admin_panel_name : 'ADMIN PANEL'; badges.appendChild(b); }}
  if (r.is_login) {{ const b = document.createElement('span'); b.className = 'badge b-login'; b.textContent = 'LOGIN'; badges.appendChild(b); }}
  if (r.has_directory_listing) {{ const b = document.createElement('span'); b.className = 'badge b-admin'; b.textContent = 'DIR LISTING'; badges.appendChild(b); }}
  if (r.error) {{ const b = document.createElement('span'); b.className = 'badge b-err'; b.textContent = 'ERROR'; badges.appendChild(b); }}
  if (r.duplicate_group !== null && !r.is_duplicate_of_group_leader) {{
    const n = dupCount(r.duplicate_group);
    const b = document.createElement('span'); b.className = 'badge b-dup'; b.textContent = '+' + (n - 1) + ' similar'; badges.appendChild(b);
  }}
  (r.technologies||[]).slice(0,4).forEach(tech => {{ const b = document.createElement('span'); b.className = 'badge b-tech'; b.textContent = tech; badges.appendChild(b); }});
  body.appendChild(badges);
  el.appendChild(body);
  el.addEventListener('click', () => openModal(r));
  return el;
}}

function render() {{
  const grid = document.getElementById('grid');
  grid.textContent = '';
  visible().forEach(r => grid.appendChild(card(r)));
}}

function openModal(r) {{
  const body = document.getElementById('modalBody');
  body.textContent = '';
  if (r.screenshot) {{ const img = document.createElement('img'); img.src = 'screenshots/' + r.screenshot; img.alt = r.title; body.appendChild(img); }}
  const h2 = document.createElement('h2'); h2.textContent = r.title || '(no title)'; body.appendChild(h2);
  const dl = document.createElement('dl');
  const rows = [['URL', r.url], ['Final URL', r.final_url], ['Status', String(r.status)], ['Load time', r.load_ms + ' ms'],
    ['Technologies', (r.technologies||[]).join(', ') || '(none detected)'], ['Risk score', String(r.risk_score)]];
  rows.forEach(([k, v]) => {{ const dt = document.createElement('dt'); dt.textContent = k; const dd = document.createElement('dd'); dd.textContent = v; dl.appendChild(dt); dl.appendChild(dd); }});
  body.appendChild(dl);
  if ((r.risk_reasons||[]).length) {{
    const ul = document.createElement('ul'); ul.className = 'reasons';
    r.risk_reasons.forEach(reason => {{ const li = document.createElement('li'); li.textContent = reason; ul.appendChild(li); }});
    body.appendChild(ul);
  }}
  if (r.error) {{ const p = document.createElement('p'); p.style.color = 'var(--coral)'; p.textContent = 'Error: ' + r.error; body.appendChild(p); }}
  const details = document.createElement('details'); const summary = document.createElement('summary'); summary.textContent = 'Response headers';
  details.appendChild(summary);
  const pre = document.createElement('pre'); pre.style.whiteSpace = 'pre-wrap'; pre.textContent = JSON.stringify(r.headers || {{}}, null, 2);
  details.appendChild(pre); body.appendChild(details);
  document.getElementById('modal').classList.remove('hidden');
}}

document.getElementById('modalClose').addEventListener('click', () => document.getElementById('modal').classList.add('hidden'));
document.getElementById('modal').addEventListener('click', e => {{ if (e.target.id === 'modal') e.currentTarget.classList.add('hidden'); }});
document.getElementById('search').addEventListener('input', e => {{ query = e.target.value.toLowerCase(); render(); }});
document.getElementById('sort').addEventListener('change', e => {{ sortKey = e.target.value; render(); }});
document.querySelectorAll('.chip').forEach(chip => chip.addEventListener('click', () => {{
  document.querySelectorAll('.chip').forEach(c => c.classList.remove('active'));
  chip.classList.add('active'); activeFilter = chip.dataset.filter; render();
}}));
render();
</script></body></html>"""
    path = out / "gallery.html"
    path.write_text(html, encoding="utf-8")
    return path

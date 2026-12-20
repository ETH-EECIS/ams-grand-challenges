"""Modern front page for the AMS Grand Challenges site.

Rendered by site/build_page.py from the measured open-PDK baselines and netlist attributions:

    python3 site/build_page.py   # writes site/index.html (this design) and site/classic/index.html
"""

from __future__ import annotations

import html as html_mod
import re

GITHUB = "https://github.com/ETH-EECIS/ams-grand-challenges"
GITHUB_BLOB = f"{GITHUB}/blob/main"
GITHUB_TREE = f"{GITHUB}/tree/main"
FONTS = "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500&family=STIX+Two+Text:ital@0;1&display=swap"
GH_PATH = "M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27s1.36.09 2 .27c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z"

# bench family -> (label, accent colour)
FAMILY = {
    "amp": ("Continuous-time amplifier", "#0c9f6e"),
    "amp_clk": ("Clocked amplifier", "#0891b2"),
    "comp": ("Comparator", "#7c3aed"),
    "pd": ("Phase detector", "#d97706"),
    "vco": ("VCO", "#e11d48"),
    "osc": ("Oscillator", "#2563eb"),
}
PDK_COLOR = {"sky130": "#4f46e5", "ihp_sg13g2": "#ea580c", "gf180": "#0d9488"}
PDK_INFO = {
    "sky130": ("SVT/LVT/HVT CMOS, poly R, MIM &amp; varactor", "sim/dut"),
    "ihp_sg13g2": ("PSP103 CMOS, SiGe HBTs, poly R, MIM", "sim/dut/ihp_sg13g2"),
    "gf180": ("3.3 V CMOS, poly R, MIM &amp; MOS varactor", "sim/dut/gf180"),
}

CSS = """:root{
  --bg:#f6f8f7; --card:#fff; --line:#e3e8e5; --line-2:#cfd8d3; --ink:#0b1220; --ink-2:#4b5a55; --ink-3:#7d8a85;
  --accent:#0c9f6e;
  --sans:"Inter","Helvetica Neue",Arial,sans-serif;
  --math:"STIX Two Text","Times New Roman",serif;
  --code:"JetBrains Mono",ui-monospace,Menlo,monospace;
  --shadow:0 1px 2px rgba(11,18,32,.04),0 8px 28px -12px rgba(11,18,32,.12);
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:400 15px/1.55 var(--sans);-webkit-font-smoothing:antialiased;font-variant-numeric:tabular-nums;overflow-x:hidden}
a{color:inherit}
.wrap{max-width:108rem;margin:0 auto;padding:0 2rem}
.m{font-family:var(--math);font-size:1.08em;white-space:nowrap}
.m i,i{font-family:var(--math);font-style:italic}
sub,sup{font-size:.7em;line-height:0}
code{font-family:var(--code);font-size:.84em;background:#eef2f0;border-radius:4px;padding:.05em .32em;color:#24332d}

/* top bar */
.top{position:sticky;top:0;z-index:30;background:rgba(246,248,247,.82);backdrop-filter:saturate(1.6) blur(14px);border-bottom:1px solid var(--line)}
.top .wrap{display:flex;align-items:center;gap:.6rem 1.1rem;height:3.5rem}
.brand{display:flex;align-items:center;gap:.55rem;font-weight:700;letter-spacing:-.01em;text-decoration:none;white-space:nowrap}
.brand svg{display:block}
.top nav{display:flex;gap:.2rem;margin-left:.6rem}
.top nav a{padding:.35rem .7rem;border-radius:999px;text-decoration:none;color:var(--ink-2);font-weight:500;font-size:.92rem;white-space:nowrap}
.top nav a:hover{background:#e9eeeb;color:var(--ink)}
.grow{flex:1}
.seg{display:inline-flex;padding:3px;background:#e9eeeb;border-radius:999px;gap:2px}
.seg a{appearance:none;border:0;background:transparent;color:var(--ink-2);font:600 .8rem/1 var(--sans);padding:.42rem .78rem;border-radius:999px;cursor:pointer;text-decoration:none;white-space:nowrap;transition:background .15s,color .15s,box-shadow .15s}
.seg a:hover{color:var(--ink)}
.seg [aria-current="page"]{background:#fff;color:var(--ink);box-shadow:0 1px 3px rgba(11,18,32,.14)}
.icon-btn{display:inline-flex;align-items:center;justify-content:center;width:2.2rem;height:2.2rem;border-radius:999px;color:var(--ink-2);flex-shrink:0}
.icon-btn:hover{background:#e9eeeb;color:var(--ink)}

/* hero */
.hero{position:relative;padding:1.8rem 0 1.4rem;overflow:hidden}
.hero::before{content:"";position:absolute;inset:0;background:
  radial-gradient(38rem 22rem at 12% 8%,rgba(12,159,110,.14),transparent 70%),
  radial-gradient(34rem 22rem at 88% 0%,rgba(37,99,235,.11),transparent 70%),
  radial-gradient(30rem 20rem at 62% 96%,rgba(124,58,237,.08),transparent 70%)}
.hero::after{content:"";position:absolute;inset:0;background-image:linear-gradient(rgba(11,18,32,.04) 1px,transparent 1px),linear-gradient(90deg,rgba(11,18,32,.04) 1px,transparent 1px);background-size:44px 44px;mask-image:radial-gradient(ellipse 80% 90% at 50% 0%,#000 30%,transparent 78%);-webkit-mask-image:radial-gradient(ellipse 80% 90% at 50% 0%,#000 30%,transparent 78%)}
.hero .wrap{position:relative;z-index:1}
h1{margin:0;font:800 clamp(2rem,4vw,3.2rem)/1.08 var(--sans);letter-spacing:-.03em;width:fit-content;background:linear-gradient(115deg,#0b1220 5%,#1d5445 50%,#0c9f6e);-webkit-background-clip:text;background-clip:text;color:transparent;padding-bottom:.08em}
.lede{margin:.5rem 0 0;max-width:64rem;font-size:1.02rem;color:var(--ink-2)}
.lede strong{color:var(--ink);font-weight:600}
.stats{display:flex;flex-wrap:wrap;gap:.6rem;margin-top:1.1rem}
.stat{background:rgba(255,255,255,.85);border:1px solid var(--line);border-radius:12px;padding:.5rem .9rem;box-shadow:var(--shadow);display:flex;align-items:baseline;gap:.5rem}
.stat b{font:800 1.5rem/1 var(--sans);letter-spacing:-.03em}
.stat>span{color:var(--ink-2);font-size:.86rem;font-weight:500}

/* sections */
section.blk{padding:1.6rem 0 0}
.sec-h{display:flex;flex-wrap:wrap;align-items:baseline;gap:.2rem 1rem;margin:0 0 .7rem}
.sec-h h2{margin:0;font:700 1.35rem/1.15 var(--sans);letter-spacing:-.025em}
.sec-h p{margin:0;color:var(--ink-2)}
.panel{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:1.1rem 1.3rem;box-shadow:var(--shadow)}

/* author / netlist attribution pill */
.val-wrap{display:inline-flex;align-items:center;gap:.48rem;flex-wrap:wrap}
.by{display:inline-flex;align-items:center;gap:.28rem;padding:.16rem .5rem;border-radius:999px;background:#eef2f0;border:1px solid var(--line);color:var(--ink-2);font:500 .72rem/1.2 var(--code);text-decoration:none;transition:background .14s,border-color .14s,color .14s}
.by:hover{background:#e1ece6;border-color:#9fcbb9;color:#0b5d41}
.by.rec{background:#e6f6ef;border-color:#8fd9bd;color:#096a4a;font-weight:600}
.by.rec:hover{background:#d3f0e3;border-color:#0c9f6e}

/* how it works & PDK attribution */
.duo{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.08fr);gap:1rem;align-items:stretch}
.duo>div{display:flex;flex-direction:column}
.duo .panel{flex:1}
.how{display:grid;gap:.85rem}
.step{display:grid;grid-template-columns:2rem minmax(0,1fr);gap:.1rem .75rem}
.step em{display:inline-flex;align-items:center;justify-content:center;width:2rem;height:2rem;border-radius:10px;background:#e8f5ef;color:#0b7a55;font:700 .92rem/1 var(--sans);font-style:normal;grid-row:span 2}
.step h3{margin:0;font:700 .98rem/1.3 var(--sans);letter-spacing:-.01em}
.step p{margin:0;color:var(--ink-2);font-size:.88rem}
.pdk-tbl{width:100%;font-size:.85rem}
.pdk-tbl th,.pdk-tbl td{text-align:left;padding:.42rem .6rem .42rem 0;border-bottom:1px solid var(--line);vertical-align:middle}
.pdk-tbl tr:first-child th{padding-top:0;font-size:.73rem;font-weight:600;color:var(--ink-3)}
.pdk-tbl td.d{color:var(--ink-2)}
.pdk-dot{display:inline-block;width:.52rem;height:.52rem;border-radius:3px;margin-right:.45rem;vertical-align:.04em}
.pdk-link{font:500 .76rem/1 var(--code);color:#0b6b4d;text-decoration:none;white-space:nowrap}
.pdk-link:hover{text-decoration:underline}
.sp-ex{margin:.8rem 0 0;padding:.65rem .85rem;background:#f4f7f5;border:1px solid var(--line);border-radius:10px;font:400 .79rem/1.5 var(--code);color:#1f2e28;overflow-x:auto}
.sp-ex .cm{color:var(--ink-3)}

/* overview leaderboard */
.qid{display:inline-flex;align-items:center;justify-content:center;min-width:2.6rem;height:1.6rem;padding:0 .5rem;border-radius:8px;background:color-mix(in srgb,var(--c) 12%,#fff);color:var(--c);font:800 .88rem/1 var(--sans);letter-spacing:-.01em;text-decoration:none}
.ov{background:var(--card);border:1px solid var(--line);border-radius:16px;box-shadow:var(--shadow);overflow-x:auto}
.ov th,.ov td{text-align:left;padding:.52rem 1rem;border-top:1px solid var(--line);white-space:nowrap;font-size:.92rem;vertical-align:middle}
.ov tr:first-child th{border-top:0;font-size:.75rem;font-weight:600;color:var(--ink-3);padding-top:.65rem;padding-bottom:.55rem}
.ov td{font-weight:650}
.ov td.c{font-weight:500;color:var(--ink-2)}
.ov td.g{font-weight:500}
.ov tr[data-href]{cursor:pointer;transition:background .12s}
.ov tr[data-href]:hover{background:color-mix(in srgb,var(--c) 7%,#fff)}

/* detail cards */
.q{scroll-margin-top:4.5rem;background:var(--card);border:1px solid var(--line);border-radius:16px;box-shadow:var(--shadow);margin-top:.85rem;overflow:hidden}
.q-head{position:relative;display:flex;flex-wrap:wrap;align-items:center;gap:.3rem .8rem;padding:.7rem 1.2rem;background:linear-gradient(100deg,color-mix(in srgb,var(--c) 9%,#fff),#fff 62%);border-bottom:1px solid var(--line)}
.q-head::before{content:"";position:absolute;left:0;top:0;bottom:0;width:5px;background:var(--c)}
.q-head h3{margin:0;font:700 1.12rem/1.25 var(--sans);letter-spacing:-.02em}
.q-head p{margin:0;flex-basis:100%;color:var(--ink-2);font-size:.86rem}
.q-head p b{color:var(--ink);font-weight:600;margin-right:.35rem}
.chips{display:flex;flex-wrap:wrap;gap:.35rem;margin-left:auto}
.chip{font:500 .74rem/1 var(--code);padding:.36rem .55rem;border-radius:7px;background:#fff;border:1px solid var(--line);color:var(--ink-2);white-space:nowrap}
.q-body{display:grid;grid-template-columns:minmax(0,.9fr) minmax(0,1.05fr) minmax(0,1.45fr);gap:1.2rem;padding:.9rem 1.2rem 1rem}
.figs{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.6rem;align-content:start}
.pane{position:relative;display:block;aspect-ratio:3/2;background:#fff;border:1px solid var(--line);border-radius:10px;overflow:hidden;cursor:zoom-in;transition:border-color .15s,box-shadow .15s}
.pane:hover{border-color:var(--c);box-shadow:0 10px 26px -14px color-mix(in srgb,var(--c) 60%,transparent)}
.pane img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;padding:1.5rem .4rem .4rem}
.pane span{position:absolute;top:.4rem;left:.55rem;font-size:.68rem;font-weight:700;letter-spacing:.05em;text-transform:uppercase;color:var(--ink-3)}
.tblwrap{overflow-x:auto}
table{border-collapse:collapse;width:100%}
.fac th,.fac td{text-align:left;padding:.3rem .7rem .3rem 0;border-top:1px solid var(--line);vertical-align:middle;font-size:.85rem}
.fac tr:first-child th,.fac tr:first-child td{border-top:0;font-size:.76rem;font-weight:600;color:var(--ink-3);white-space:nowrap;padding-top:0}
.fac td{white-space:nowrap;font-weight:500}
.fac th{font-weight:500}
.fac th small{display:block;font:400 .74rem/1.25 var(--sans);color:var(--ink-3);margin-top:.1rem}
.fac td.op{width:1.5rem;padding-right:.3rem;color:var(--ink-3);font-family:var(--math);font-size:1.1rem;text-align:center}
.fac tr.tot th,.fac tr.tot td{border-top:0;background:color-mix(in srgb,var(--c) 8%,#fff);font-weight:700;font-size:.9rem}
.fac tr.tot td.op{border-radius:10px 0 0 10px;color:var(--c)}
.fac tr.tot td:last-child{border-radius:0 10px 10px 0}
.fac tr.tot+tr.tot th,.fac tr.tot+tr.tot td{background:transparent;border-top:1px solid var(--line)}
.fac tr.att th{font-size:.78rem;color:var(--ink-3);font-weight:500}
.pdks{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:0 1.2rem}
.pdk{min-width:0}
.mwrap{overflow-x:auto}
.pdk h4{margin:0 0 .35rem;font:700 .8rem/1.2 var(--sans);display:flex;align-items:center;gap:.45rem;flex-wrap:wrap}
.pdk h4 i{width:.55rem;height:.55rem;border-radius:3px;background:var(--p)}
.pdk h4 small{font-weight:500;color:var(--ink-3)}
.meas th,.meas td{padding:.1rem .6rem .1rem 0;font-size:.8rem;text-align:left;white-space:nowrap}
.meas th{font-weight:400;color:var(--ink-2)}
.meas td{font-weight:600}
.gate{margin:.38rem 0 0;font-size:.74rem;line-height:1.4;color:var(--ink-3)}
.gate b{color:var(--ink-2);margin-right:.4rem}

/* open questions & methods */
.open{display:grid;grid-template-columns:repeat(auto-fill,minmax(17rem,1fr));gap:.7rem}
.oq{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:.8rem 1rem;box-shadow:var(--shadow);--c:#64748b}
.oq h3{margin:.45rem 0 .25rem;font:700 .96rem/1.3 var(--sans);letter-spacing:-.01em}
.oq p{margin:0;color:var(--ink-2);font-size:.85rem}
.method{display:grid;grid-template-columns:15rem minmax(0,1fr);gap:.4rem 2rem;padding:.8rem 0;border-top:1px solid var(--line)}
.method:first-child{border-top:0;padding-top:.2rem}
.method:last-child{padding-bottom:.2rem}
.method h3{margin:0;font:700 1.05rem/1.3 var(--sans);letter-spacing:-.01em}
.method p{margin:0;color:var(--ink-2);font-size:.86rem}
.method p strong{color:var(--ink)}

/* authors & citation */
.cite-grid{display:grid;grid-template-columns:minmax(0,.9fr) minmax(0,1.25fr);gap:1.2rem;align-items:start}
.authors{margin:0;font-size:.96rem;color:var(--ink)}
.authors b{font-weight:700}
.affil{margin:.25rem 0 0;color:var(--ink-2);font-size:.88rem}
.cite-links{display:flex;flex-wrap:wrap;gap:.45rem .6rem;margin-top:.85rem}
.cite-link{display:inline-flex;align-items:center;gap:.35rem;padding:.35rem .72rem;border-radius:9px;background:#f4f7f5;border:1px solid var(--line);font:600 .8rem/1.2 var(--sans);color:var(--ink-2);text-decoration:none;transition:background .14s,border-color .14s,color .14s}
.cite-link:hover{background:#e7f2ed;border-color:#9fcbb9;color:#0b5d41}
.bib-box{position:relative}
.bib-box pre{margin:0;padding:.8rem 5.6rem .8rem .95rem;background:#f4f7f5;border:1px solid var(--line);border-radius:12px;font:400 .78rem/1.52 var(--code);color:#1f2e28;overflow-x:auto}
.copy-btn{position:absolute;top:.55rem;right:.55rem;appearance:none;border:1px solid var(--line);background:#fff;color:var(--ink-2);font:600 .74rem/1 var(--sans);padding:.38rem .65rem;border-radius:8px;cursor:pointer;transition:background .14s,border-color .14s,color .14s}
.copy-btn:hover{background:#e8f5ef;border-color:#8fd9bd;color:#096a4a}

footer{margin-top:2rem;border-top:1px solid var(--line);padding:1.6rem 0 2.4rem;color:var(--ink-3);font-size:.86rem}
footer .wrap{display:flex;flex-wrap:wrap;gap:.5rem 1.5rem;justify-content:space-between}
footer a{color:var(--ink-2)}

/* lightbox */
dialog.lb{border:0;padding:0;border-radius:18px;width:min(96vw,1400px);height:min(90vh,900px);background:#fff;box-shadow:0 30px 90px rgba(11,18,32,.35)}
dialog.lb::backdrop{background:rgba(11,18,32,.45);backdrop-filter:blur(4px)}
dialog.lb img{width:100%;height:100%;object-fit:contain;padding:2.6rem 1.2rem 1.2rem}
dialog.lb header{position:absolute;inset:0 0 auto 0;display:flex;justify-content:space-between;align-items:center;padding:.6rem .7rem .6rem 1.2rem;font-weight:600;font-size:.9rem}
dialog.lb button{appearance:none;border:0;background:#e9eeeb;width:2rem;height:2rem;border-radius:50%;cursor:pointer;font-size:1.1rem;line-height:1;color:var(--ink)}

@media (max-width:1500px){.q-body{grid-template-columns:minmax(0,.9fr) minmax(0,1.1fr)}.pdks{grid-column:1/-1}}
@media (max-width:1100px){.top nav{display:none}.duo,.cite-grid{grid-template-columns:minmax(0,1fr)}}
@media (max-width:1040px){.ov .c{display:none}.ov th,.ov td{padding:.42rem .5rem;font-size:.82rem}.ov th:first-child,.ov td:first-child{padding-left:.6rem}}
@media (max-width:820px){.wrap{padding:0 1.1rem}.method{grid-template-columns:minmax(0,1fr)}.q-body{grid-template-columns:minmax(0,1fr)}.pdks{grid-template-columns:minmax(0,1fr);gap:.8rem}}
@media (max-width:560px){.brand span{display:none}.figs{grid-template-columns:minmax(0,1fr)}}
"""

SCRIPT = """<script>
(function(){
  var lb = document.querySelector('dialog.lb');
  if (lb && lb.showModal) {
    document.querySelectorAll('a.pane').forEach(function(a){
      a.addEventListener('click', function(e){
        if (e.metaKey || e.ctrlKey || e.shiftKey) return;
        e.preventDefault();
        lb.querySelector('img').src = a.getAttribute('href');
        lb.querySelector('b').textContent = a.getAttribute('data-cap');
        lb.showModal();
      });
    });
    lb.addEventListener('click', function(e){ if (e.target === lb || e.target.tagName === 'BUTTON') lb.close(); });
  }

  document.querySelectorAll('tr[data-href]').forEach(function(r){
    r.addEventListener('click', function(e){
      if (e.target.closest('a')) return;
      window.location.hash = r.getAttribute('data-href');
    });
  });

  var cb = document.querySelector('[data-copy-bib]');
  if (cb && navigator.clipboard) {
    cb.addEventListener('click', function(){
      var txt = document.getElementById('bibtex-src').textContent;
      navigator.clipboard.writeText(txt).then(function(){
        cb.textContent = 'Copied';
        setTimeout(function(){ cb.textContent = 'Copy BibTeX'; }, 1600);
      });
    });
  }
})();
</script>"""

LOGO = '<svg viewBox="0 0 32 32" width="26" height="26" aria-hidden="true"><defs><linearGradient id="lg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0b3b2e"/><stop offset="1" stop-color="#10b981"/></linearGradient></defs><rect width="32" height="32" rx="8" fill="url(#lg)"/><path d="M4.5 20.5h5l3.2-12 4.6 17 3.4-11 2 6h4.8" fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'


def chips(text: str) -> str:
    return "".join(f'<span class="chip">{t.strip()}</span>' for t in text.split("·"))


def version_switch(current: str, to_modern: str, to_classic: str) -> str:
    def item(label, key, href):
        if key == current:
            return f'<a aria-current="page">{label}</a>'
        return f'<a href="{href}">{label}</a>'

    return (
        '<span class="seg" role="group" aria-label="Site version">'
        + item("New", "modern", to_modern)
        + item("Classic", "classic", to_classic)
        + "</span>"
    )


def author_badge(author: str, rel_path: str) -> str:
    esc = html_mod.escape(author)
    cls = "by" if author.strip().lower() == "baseline" else "by rec"
    url = f"{GITHUB_BLOB}/{rel_path}"
    title = html_mod.escape(f"SPICE netlist by {author} ({rel_path})")
    return f'<a class="{cls}" href="{url}" target="_blank" rel="noopener" title="{title}">{esc}</a>'


def pdk_attribution_panel(b, pdks) -> str:
    P = b.pdk_mod.PDKS
    rows = []
    for p in pdks:
        spec = P[p]
        devs, folder = PDK_INFO[p]
        color = PDK_COLOR.get(p, "#64748b")
        rows.append(
            f'<tr><td><b><i class="pdk-dot" style="background:{color}"></i>{spec.short_label}</b></td>'
            f'<td class="d">{devs}</td>'
            f'<td><a class="pdk-link" href="{GITHUB_TREE}/{folder}" target="_blank" rel="noopener">{folder}/</a></td></tr>'
        )
    return f"""<div>
  <div class="sec-h"><h2>Open foundry PDKs &amp; netlists</h2><p>Every circuit netlist is public and tagged with its author.</p></div>
  <div class="panel">
    <table class="pdk-tbl">
      <tr><th>Foundry PDK</th><th>Allowed PDK primitives</th><th>Netlists</th></tr>
      {"".join(rows)}
    </table>
    <pre class="sp-ex">* Challenge Q1 / Q2: current-reuse OTA
* Author: baseline   <span class="cm">; or AI agent / human designer name</span>
.subckt DUT VSS INP INN OUT IB ... .ends DUT</pre>
  </div>
</div>"""


def question(b, q, bases, meta, pdks) -> str:
    qid, title, bench, folder, tb, dut, an, _, measured = q
    _, color = FAMILY[bench]
    P = b.pdk_mod.PDKS
    hdr = "".join(f"<th>{P[p].short_label}</th>" for p in pdks)
    rows = []
    for sym, op, desc, fn in b.FACTORS[qid]:
        cells = "".join(
            f"<td>{fn(bases[p][qid]) if qid in bases[p] else '–'}</td>"
            for p in pdks
        )
        rows.append(
            f'<tr{" class=\"tot\"" if op == "=" else ""}><td class="op">{op}</td>'
            f'<th><span class="m">{sym}</span>{f"<small>{desc}</small>" if desc else ""}</th>{cells}</tr>'
        )
    att_cells = "".join(
        f"<td>{author_badge(*meta[(p, qid)])}</td>" if (p, qid) in meta else "<td>–</td>"
        for p in pdks
    )
    rows.append(f'<tr class="att"><td class="op"></td><th>Author &amp; netlist</th>{att_cells}</tr>')

    cards = []
    for p in pdks:
        if qid not in bases[p]:
            continue
        r = bases[p][qid]
        gates = b.score_mod.questions_for_pdk(p)[qid]["gates"]
        mrows = "".join(f"<tr><th>{lab}</th><td>{fn(r)}</td></tr>" for lab, fn in measured)
        name, _, rest = P[p].label.partition(" (")
        badge = author_badge(*meta[(p, qid)]) if (p, qid) in meta else ""
        cards.append(
            f'<div class="pdk" style="--p:{PDK_COLOR.get(p, "#64748b")}"><h4><i></i>{name}<small>{rest.rstrip(")")}</small>{badge}</h4>'
            f'<div class="mwrap"><table class="meas">{mrows}</table></div>'
            f'<p class="gate"><b>Gates</b>{b.gate_text(gates, P[p])}</p></div>'
        )
    return f"""<article class="q" id="{qid.lower()}" style="--c:{color}">
  <div class="q-head">
    <span class="qid">{qid}</span><h3>{title}</h3><span class="chips">{chips(an)}</span>
    <p><b>Baseline</b>{dut}</p>
  </div>
  <div class="q-body">
    <div class="figs">
      <a class="pane" href="canvas/{folder}/answer.svg" target="_blank" rel="noopener" data-cap="{qid} testbench" title="Testbench: {tb}"><img src="canvas/{folder}/answer.svg" alt="Testbench: {tb}" loading="lazy"><span>Testbench</span></a>
      <a class="pane" href="canvas/{folder}/cell-DUT.svg" target="_blank" rel="noopener" data-cap="{qid} baseline circuit" title="Baseline: {dut}"><img src="canvas/{folder}/cell-DUT.svg" alt="Baseline: {dut}" loading="lazy"><span>Baseline circuit</span></a>
    </div>
    <div class="tblwrap"><table class="fac"><tr><td></td><th>Figure of merit</th>{hdr}</tr>{"".join(rows)}</table></div>
    <div class="pdks">{"".join(cards)}</div>
  </div>
</article>"""


def render(b, bases, meta, pdks, methods_html: str, open_html: str) -> str:
    P = b.pdk_mod.PDKS
    n_q, n_p = len(b.QUESTIONS), len(pdks)
    open_items = re.findall(r'<li><b><span class="id">(Q\d+)</span>(.*?)</b><p>(.*?)</p></li>', open_html, re.S)
    n_open = len(open_items)

    ov = []
    for q in b.QUESTIONS:
        qid, bench = q[0], q[2]
        metric, fmt = q[7]
        fam, color = FAMILY[bench]
        cells = []
        for p in pdks:
            if qid in bases[p]:
                val_s = fmt(bases[p][qid][metric])
                badge = author_badge(*meta[(p, qid)])
                cells.append(f'<td><span class="val-wrap"><span>{val_s}</span>{badge}</span></td>')
            else:
                cells.append("<td>–</td>")
        ov.append(
            f'<tr data-href="#{qid.lower()}" style="--c:{color}"><td><a class="qid" href="#{qid.lower()}">{qid}</a></td>'
            f'<td class="c">{fam}</td><td class="g">{b.GOAL[qid]}</td>{"".join(cells)}</tr>'
        )
    ov_hdr = "".join(f"<th>{P[p].short_label}</th>" for p in pdks)

    opens = "".join(
        f'<div class="oq"><span class="qid">{i}</span><h3>{t}</h3><p>{body}</p></div>'
        for i, t, body in open_items
    )
    methods = "".join(
        f'<div class="method"><h3>{t.rstrip(".")}</h3><p>{body.strip()}</p></div>'
        for t, body in re.findall(r"<p[^>]*><strong>(.*?)</strong>(.*?)</p>", methods_html, re.S)
    )
    details = "".join(question(b, q, bases, meta, pdks) for q in b.QUESTIONS)

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AMS Grand Challenges</title>
<link rel="icon" type="image/svg+xml" href="favicon.svg">
<meta name="description" content="Open-ended fundamental problems in analog and mixed-signal circuit design across three open foundry PDKs (SKY130, IHP SG13G2, GF180MCU).">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS}">
<style>
{CSS}</style>
</head>
<body>
<header class="top"><div class="wrap">
  <a class="brand" href="#top">{LOGO}<span>AMS Grand Challenges</span></a>
  <nav><a href="#questions">Challenges</a><a href="#how">How it works</a><a href="#details">Details</a><a href="#open">Open questions</a><a href="#methods">Methods</a><a href="#citation">Citation</a></nav>
  <span class="grow"></span>
  {version_switch("modern", "./", "classic/")}
  <a class="icon-btn" href="{GITHUB}" target="_blank" rel="noopener" aria-label="ETH-EECIS/ams-grand-challenges on GitHub" title="ETH-EECIS/ams-grand-challenges on GitHub"><svg viewBox="0 0 16 16" width="20" height="20" aria-hidden="true"><path fill="currentColor" d="{GH_PATH}"/></svg></a>
</div></header>

<main id="top">
<section class="hero"><div class="wrap">
  <h1>AMS Grand Challenges</h1>
  <p class="lede">Open-ended, fundamental problems in analog and mixed-signal (AMS) circuit design: the testbench is fixed, <strong>only the black box is designed</strong>.</p>
  <div class="stats">
    <div class="stat"><b>{n_q}</b><span>runnable challenges</span></div>
    <div class="stat"><b>{n_p}</b><span>open foundry PDKs</span></div>
    <div class="stat"><b>{n_q * n_p}</b><span>attributed netlists in repo</span></div>
    <div class="stat"><b>{n_open}</b><span>open theoretical problems</span></div>
  </div>
</div></section>

<section class="blk" id="questions"><div class="wrap">
  <div class="sec-h"><h2>Runnable challenges</h2><p>Best verified figure of merit on each PDK. Every entry links directly to its attributed SPICE netlist.</p></div>
  <div class="ov"><table><tr><th></th><th class="c">Circuit</th><th>Goal</th>{ov_hdr}</tr>{"".join(ov)}</table></div>
</div></section>

<section class="blk" id="how"><div class="wrap"><div class="duo">
  <div><div class="sec-h"><h2>How a challenge works</h2></div><div class="panel">
  <div class="how">
    <div class="step"><em>1</em><h3>The testbench is fixed</h3><p>Sources, loads, clocks and measurements are frozen. Your circuit plugs in as one <code>.subckt DUT</code> black box, built from legal open-PDK devices only.</p></div>
    <div class="step"><em>2</em><h3>Push the physical figure of merit directly</h3><p>Any circuit that passes every PVT, mismatch Monte Carlo and functional gate competes directly on the physical metric itself — higher <span class="m"><i>f</i><sub>u</sub>/<i>P</i></span>, lower <span class="m"><i>T</i><sub>settle</sub>·<i>E</i></span> or <span class="m"><i>v</i><sub>n,rms</sub><sup>2</sup>·<i>E</i></span>, lower VCO FoM, or lower <span class="m">Δ<i>f</i>/<i>T</i><sub>range</sub></span>.</p></div>
    <div class="step"><em>3</em><h3>Every netlist records who built it</h3><p>Every verified circuit in the repository carries its author name. Current reference designs are tagged <code>baseline</code>; new records set by AI agents or human designers display their name and link to the netlist.</p></div>
  </div>
  </div></div>
  {pdk_attribution_panel(b, pdks)}
</div></div></section>

<section class="blk" id="details"><div class="wrap">
  <div class="sec-h"><h2>Challenges in detail</h2><p>Testbench, reference circuit, figure-of-merit breakdown, attributed netlists, measurements and gates.</p></div>
  {details}
</div></section>

<section class="blk" id="open"><div class="wrap">
  <div class="sec-h"><h2>Open questions</h2><p>Fundamental architectural and theoretical problems, not yet runnable.</p></div>
  <div class="open">{opens}</div>
</div></section>

<section class="blk" id="methods"><div class="wrap">
  <div class="sec-h"><h2>Methods and rules</h2></div>
  <div class="panel">{methods}</div>
</div></section>

<section class="blk" id="citation"><div class="wrap">
  <div class="sec-h"><h2>Authors and citation</h2></div>
  <div class="panel cite-grid">
    <div>
      <p class="authors"><b>Zhishuai Zhang</b>, <b>Oscar Toomey</b>, and <b>Taekwang Jang</b></p>
      <p class="affil">Energy-Efficient Circuits and Intelligent Systems (EECIS), ETH Zurich · Released under the MIT License.</p>
      <div class="cite-links">
        <a class="cite-link" href="{GITHUB}" target="_blank" rel="noopener">GitHub Repository</a>
        <a class="cite-link" href="https://github.com/ETH-EECIS" target="_blank" rel="noopener">ETH-EECIS Group</a>
        <a class="cite-link" href="https://grand-challenges.chip-arena.com" target="_blank" rel="noopener">grand-challenges.chip-arena.com</a>
      </div>
    </div>
    <div class="bib-box">
      <button type="button" class="copy-btn" data-copy-bib>Copy BibTeX</button>
      <pre id="bibtex-src">@misc{{zhang2026ams,
  title        = {{AMS Grand Challenges: Open-Ended Analog and Mixed-Signal Circuit Design Benchmarks Across Open Foundry PDKs}},
  author       = {{Zhang, Zhishuai and Toomey, Oscar and Jang, Taekwang}},
  year         = {{2026}},
  organization = {{ETH Zurich}},
  url          = {{https://grand-challenges.chip-arena.com}},
  note         = {{GitHub: https://github.com/ETH-EECIS/ams-grand-challenges}}
}}</pre>
    </div>
  </div>
</div></section>
</main>

<footer><div class="wrap"><span>AMS Grand Challenges · ETH Zurich · MIT License</span><span><a href="{GITHUB}" target="_blank" rel="noopener">GitHub</a> · <a href="classic/">Classic version</a></span></div></footer>
<dialog class="lb"><header><b></b><button type="button" aria-label="Close">×</button></header><img alt=""></dialog>
{SCRIPT}
</body>
</html>
"""

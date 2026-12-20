"""Modern front page for the AMS Grand Challenges site.

Rendered by site/build_page.py from the same measured baselines as the classic page:

    python3 site/build_page.py   # writes site/index.html (this design) and site/classic/index.html
"""

from __future__ import annotations

import math
import re

GITHUB = "https://github.com/ETH-EECIS/ams-grand-challenges"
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

CSS = """:root{
  --bg:#f6f8f7; --card:#fff; --line:#e3e8e5; --line-2:#cfd8d3; --ink:#0b1220; --ink-2:#4b5a55; --ink-3:#7d8a85;
  --ng:#2563eb; --ze:#0c9f6e; --accent:#0c9f6e;
  --sans:"Inter","Helvetica Neue",Arial,sans-serif;
  --math:"STIX Two Text","Times New Roman",serif;
  --code:"JetBrains Mono",ui-monospace,Menlo,monospace;
  --shadow:0 1px 2px rgba(11,18,32,.04),0 8px 28px -12px rgba(11,18,32,.12);
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:400 15px/1.55 var(--sans);-webkit-font-smoothing:antialiased;font-variant-numeric:tabular-nums;overflow-x:hidden}
a{color:inherit}
.wrap{max-width:92rem;margin:0 auto;padding:0 2rem}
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
.seg button,.seg a{appearance:none;border:0;background:transparent;color:var(--ink-2);font:600 .8rem/1 var(--sans);padding:.42rem .78rem;border-radius:999px;cursor:pointer;text-decoration:none;white-space:nowrap;transition:background .15s,color .15s,box-shadow .15s}
.seg button:hover,.seg a:hover{color:var(--ink)}
.seg [aria-pressed="true"],.seg [aria-current="page"]{background:#fff;color:var(--ink);box-shadow:0 1px 3px rgba(11,18,32,.14)}
.seg button[data-set-sim="ngspice"][aria-pressed="true"]{color:var(--ng)}
.seg button[data-set-sim="zest"][aria-pressed="true"]{color:var(--ze)}
.seg-lbl{font-size:.78rem;font-weight:500;color:var(--ink-3);white-space:nowrap}
.icon-btn{display:inline-flex;align-items:center;justify-content:center;width:2.2rem;height:2.2rem;border-radius:999px;color:var(--ink-2);flex-shrink:0}
.icon-btn:hover{background:#e9eeeb;color:var(--ink)}

/* hero */
.hero{position:relative;padding:4.5rem 0 3rem;overflow:hidden}
.hero::before{content:"";position:absolute;inset:0;background:
  radial-gradient(38rem 22rem at 12% 8%,rgba(12,159,110,.16),transparent 70%),
  radial-gradient(34rem 22rem at 88% 0%,rgba(37,99,235,.13),transparent 70%),
  radial-gradient(30rem 20rem at 62% 96%,rgba(124,58,237,.10),transparent 70%);animation:drift 18s ease-in-out infinite alternate}
.hero::after{content:"";position:absolute;inset:0;background-image:linear-gradient(rgba(11,18,32,.045) 1px,transparent 1px),linear-gradient(90deg,rgba(11,18,32,.045) 1px,transparent 1px);background-size:44px 44px;mask-image:radial-gradient(ellipse 80% 90% at 50% 0%,#000 30%,transparent 78%);-webkit-mask-image:radial-gradient(ellipse 80% 90% at 50% 0%,#000 30%,transparent 78%)}
@keyframes drift{from{transform:translate3d(-1.5%,0,0) scale(1)}to{transform:translate3d(1.5%,-1%,0) scale(1.06)}}
.hero .wrap{position:relative;z-index:1}
.eyebrow{display:inline-flex;align-items:center;gap:.5rem;padding:.3rem .8rem;background:#fff;border:1px solid var(--line);border-radius:999px;font-size:.8rem;font-weight:600;color:var(--ink-2);box-shadow:var(--shadow)}
.eyebrow b{width:.5rem;height:.5rem;border-radius:50%;background:var(--accent);box-shadow:0 0 0 4px rgba(12,159,110,.18)}
h1{margin:1.3rem 0 0;font:800 clamp(2.5rem,6.4vw,5.6rem)/1.02 var(--sans);letter-spacing:-.035em;background:linear-gradient(115deg,#0b1220 12%,#1d5445 58%,#0c9f6e);-webkit-background-clip:text;background-clip:text;color:transparent;padding-bottom:.08em}
.lede{margin:1.4rem 0 0;max-width:54rem;font-size:clamp(1.02rem,1.5vw,1.2rem);color:var(--ink-2)}
.lede strong{color:var(--ink);font-weight:600}
.byline{margin:.9rem 0 0;color:var(--ink-3);font-size:.9rem}
.byline strong{color:var(--ink-2);font-weight:600}
.stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:1rem;margin-top:2.6rem}
.stat{background:rgba(255,255,255,.78);backdrop-filter:blur(8px);border:1px solid var(--line);border-radius:18px;padding:1.1rem 1.3rem;box-shadow:var(--shadow)}
.stat b{display:block;font:800 clamp(2rem,4vw,3.2rem)/1 var(--sans);letter-spacing:-.03em}
.stat>span{display:block;margin-top:.45rem;color:var(--ink-2);font-size:.9rem;font-weight:500}

/* sections */
section.blk{padding:3.2rem 0 0}
.sec-h{display:flex;flex-wrap:wrap;align-items:baseline;gap:.3rem 1rem;margin:0 0 1.3rem}
.sec-h h2{margin:0;font:700 clamp(1.5rem,2.6vw,2.1rem)/1.15 var(--sans);letter-spacing:-.025em}
.sec-h p{margin:0;color:var(--ink-2)}
.legend{display:inline-flex;gap:1rem;font-size:.82rem;color:var(--ink-2);font-weight:500}
.dot{display:inline-block;width:.5rem;height:.5rem;border-radius:50%;margin-right:.4rem;vertical-align:.06em;background:var(--ng)}
.dot.ze{background:var(--ze)}

/* how it works */
.how{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1rem}
.step{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:1.3rem 1.4rem;box-shadow:var(--shadow)}
.step em{display:inline-flex;align-items:center;justify-content:center;width:1.9rem;height:1.9rem;border-radius:10px;background:#e8f5ef;color:#0b7a55;font:700 .9rem/1 var(--sans);font-style:normal}
.step h3{margin:.8rem 0 .3rem;font:700 1.08rem/1.25 var(--sans);letter-spacing:-.01em}
.step p{margin:0;color:var(--ink-2);font-size:.93rem}
.scale{margin-top:1rem;background:var(--card);border:1px solid var(--line);border-radius:18px;padding:1.4rem 1.6rem 1.2rem;box-shadow:var(--shadow)}
.scale-track{position:relative;height:12px;border-radius:999px;background:linear-gradient(90deg,#f1b5b5 0%,#e5e9e7 33.3%,#8fd9bd 66.6%,#0c9f6e 100%)}
.scale-track i{position:absolute;top:-5px;width:2px;height:22px;background:var(--ink);border-radius:2px;transform:translateX(-1px)}
.scale-labels{position:relative;height:3.3rem;margin-top:.7rem}
.scale-labels div{position:absolute;transform:translateX(-50%);text-align:center;white-space:nowrap}
.scale-labels div:first-child{transform:none;text-align:left}
.scale-labels div:last-child{transform:translateX(-100%);text-align:right}
.scale-labels b{display:block;font:800 1.25rem/1.1 var(--sans);letter-spacing:-.02em}
.scale-labels span{font-size:.82rem;color:var(--ink-2)}

/* challenge cards */
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(15.5rem,1fr));gap:1rem}
.card{position:relative;display:flex;flex-direction:column;background:var(--card);border:1px solid var(--line);border-radius:18px;padding:1.15rem 1.2rem 1rem;text-decoration:none;box-shadow:var(--shadow);overflow:hidden;transition:transform .18s,box-shadow .18s,border-color .18s}
.card::before{content:"";position:absolute;inset:0 0 auto 0;height:4px;background:var(--c)}
.card:hover{transform:translateY(-3px);border-color:var(--c);box-shadow:0 2px 4px rgba(11,18,32,.05),0 18px 40px -16px color-mix(in srgb,var(--c) 45%,transparent)}
.card-top{display:flex;align-items:center;gap:.55rem}
.qid{display:inline-flex;align-items:center;justify-content:center;min-width:2.6rem;height:1.75rem;padding:0 .55rem;border-radius:9px;background:color-mix(in srgb,var(--c) 12%,#fff);color:var(--c);font:800 .92rem/1 var(--sans);letter-spacing:-.01em}
.fam{font-size:.8rem;font-weight:600;color:var(--ink-2)}
.goal{margin:.9rem 0 .9rem;font:600 1.28rem/1.3 var(--sans);letter-spacing:-.015em;min-height:3.3rem}
.goal small{display:block;font:600 .72rem/1 var(--sans);letter-spacing:.06em;text-transform:uppercase;color:var(--ink-3);margin-bottom:.3rem}
.pdkrows{margin-top:auto;border-top:1px solid var(--line)}
.pdkrow{display:flex;justify-content:space-between;align-items:baseline;gap:.8rem;padding:.42rem 0;border-bottom:1px solid var(--line);font-size:.86rem}
.pdkrow:last-child{border-bottom:0}
.pdkrow>span:first-child{color:var(--ink-3);font-weight:500;white-space:nowrap}
.pdkrow>span:last-child{text-align:right;font-weight:600;white-space:nowrap}
.v-ng,.v-ze{display:block;line-height:1.4}

/* agreement chart */
.panel{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:1.4rem 1.6rem;box-shadow:var(--shadow)}
.agree-row{display:grid;grid-template-columns:11rem minmax(0,1fr);align-items:center;gap:0 1rem;height:2.1rem}
.agree-row>span{font-size:.86rem;color:var(--ink-2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.agree-row>span b{color:var(--ink);font-weight:700;margin-right:.45rem}
.track{position:relative;height:100%;border-bottom:1px dashed var(--line)}
.track .band{position:absolute;top:0;bottom:-1px;background:rgba(12,159,110,.07)}
.track .zero{position:absolute;top:0;bottom:-1px;width:1.5px;background:var(--line-2)}
.track .pt{position:absolute;top:50%;width:13px;height:13px;margin:-6.5px 0 0 -6.5px;border-radius:50%;background:var(--c);border:2px solid #fff;box-shadow:0 0 0 1px color-mix(in srgb,var(--c) 55%,transparent);opacity:.92;transition:transform .15s}
.track .pt:hover{transform:scale(1.5);z-index:2}
.axis{height:1.6rem}
.axis .track{border:0}
.axis .tk{position:absolute;top:.35rem;transform:translateX(-50%);font-size:.74rem;color:var(--ink-3)}
.agree-foot{display:flex;flex-wrap:wrap;gap:.4rem 1.4rem;justify-content:space-between;margin-top:.6rem;font-size:.84rem;color:var(--ink-2)}
.agree-big{display:flex;flex-wrap:wrap;align-items:baseline;gap:.2rem .8rem;margin-bottom:1rem}
.agree-big b{font:800 clamp(2rem,4vw,3rem)/1 var(--sans);letter-spacing:-.03em}
.agree-big span{color:var(--ink-2)}

/* detail */
.q{scroll-margin-top:4.5rem;background:var(--card);border:1px solid var(--line);border-radius:22px;box-shadow:var(--shadow);margin-top:1.2rem;overflow:hidden}
.q-head{position:relative;padding:1.4rem 1.6rem 1.1rem;background:linear-gradient(100deg,color-mix(in srgb,var(--c) 9%,#fff),#fff 62%);border-bottom:1px solid var(--line)}
.q-head::before{content:"";position:absolute;left:0;top:0;bottom:0;width:5px;background:var(--c)}
.q-head h3{margin:.7rem 0 0;font:700 clamp(1.2rem,2vw,1.55rem)/1.25 var(--sans);letter-spacing:-.02em}
.q-head p{margin:.45rem 0 0;color:var(--ink-2);font-size:.93rem}
.q-head p b{color:var(--ink);font-weight:600;margin-right:.35rem}
.chips{display:flex;flex-wrap:wrap;gap:.35rem;margin-left:auto}
.chip{font:500 .74rem/1 var(--code);padding:.36rem .55rem;border-radius:7px;background:#fff;border:1px solid var(--line);color:var(--ink-2);white-space:nowrap}
.q-body{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,1fr);gap:1.4rem;padding:1.3rem 1.6rem 1.5rem}
.figs{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.8rem;align-content:start}
.pane{position:relative;display:block;aspect-ratio:3/2;background:#fff;border:1px solid var(--line);border-radius:14px;overflow:hidden;cursor:zoom-in;transition:border-color .15s,box-shadow .15s}
.pane:hover{border-color:var(--c);box-shadow:0 10px 26px -14px color-mix(in srgb,var(--c) 60%,transparent)}
.pane img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;padding:2rem .6rem .6rem}
.pane span{position:absolute;top:.55rem;left:.7rem;font-size:.74rem;font-weight:700;letter-spacing:.05em;text-transform:uppercase;color:var(--ink-3)}
.tblwrap{overflow-x:auto}
table{border-collapse:collapse;width:100%}
.fac th,.fac td{text-align:left;padding:.5rem .8rem .5rem 0;border-top:1px solid var(--line);vertical-align:top;font-size:.9rem}
.fac tr:first-child th,.fac tr:first-child td{border-top:0;font-size:.76rem;font-weight:600;color:var(--ink-3);white-space:nowrap;padding-top:0}
.fac td{white-space:nowrap;font-weight:500}
.fac th{font-weight:500}
.fac th small{display:block;font:400 .8rem/1.3 var(--sans);color:var(--ink-3);margin-top:.1rem}
.fac td.op{width:1.5rem;padding-right:.3rem;color:var(--ink-3);font-family:var(--math);font-size:1.1rem;text-align:center}
.fac tr.tot th,.fac tr.tot td{border-top:0;background:color-mix(in srgb,var(--c) 8%,#fff);font-weight:700;font-size:.98rem}
.fac tr.tot td.op{border-radius:10px 0 0 10px;color:var(--c)}
.fac tr.tot td:last-child{border-radius:0 10px 10px 0}
.fac tr.tot+tr.tot th,.fac tr.tot+tr.tot td{background:transparent;border-top:1px solid var(--line)}
.pdks{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.8rem;padding:0 1.6rem 1.6rem}
.pdk{border:1px solid var(--line);border-radius:14px;padding:.9rem 1rem;background:#fbfcfb}
.pdk h4{margin:0 0 .5rem;font:700 .9rem/1.2 var(--sans);display:flex;align-items:center;gap:.45rem}
.pdk h4 i{width:.55rem;height:.55rem;border-radius:3px;background:var(--p)}
.pdk h4 small{font-weight:500;color:var(--ink-3)}
.meas th,.meas td{padding:.2rem .7rem .2rem 0;font-size:.84rem;text-align:left;white-space:nowrap}
.meas th{font-weight:400;color:var(--ink-2)}
.meas td{font-weight:600}
.meas td.col-ze{color:#0a7d57}
.meas tr.mh th{font-size:.72rem;font-weight:600;color:var(--ink-3);border-bottom:1px solid var(--line)}
.gate{margin:.7rem 0 0;padding-top:.6rem;border-top:1px dashed var(--line-2);font-size:.82rem;color:var(--ink-2)}
.gate b{display:block;font-size:.7rem;letter-spacing:.06em;text-transform:uppercase;color:var(--ink-3);margin-bottom:.15rem}

/* open questions & methods */
.open{display:grid;grid-template-columns:repeat(auto-fill,minmax(19rem,1fr));gap:1rem}
.oq{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:1.15rem 1.25rem;box-shadow:var(--shadow);--c:#64748b}
.oq h3{margin:.7rem 0 .35rem;font:700 1.05rem/1.3 var(--sans);letter-spacing:-.01em}
.oq p{margin:0;color:var(--ink-2);font-size:.9rem}
.method{display:grid;grid-template-columns:15rem minmax(0,1fr);gap:.5rem 2rem;padding:1.3rem 0;border-top:1px solid var(--line)}
.method:first-child{border-top:0;padding-top:.2rem}
.method:last-child{padding-bottom:.2rem}
.method h3{margin:0;font:700 1.05rem/1.3 var(--sans);letter-spacing:-.01em}
.method p{margin:0;color:var(--ink-2);font-size:.93rem}
.method p strong{color:var(--ink)}
footer{margin-top:4rem;border-top:1px solid var(--line);padding:1.6rem 0 2.4rem;color:var(--ink-3);font-size:.86rem}
footer .wrap{display:flex;flex-wrap:wrap;gap:.5rem 1.5rem;justify-content:space-between}
footer a{color:var(--ink-2)}

/* simulator view */
body[data-sim="both"] .only-ng,body[data-sim="both"] .only-ze{display:none}
body[data-sim="ngspice"] .v-ze,body[data-sim="ngspice"] .only-ze,body[data-sim="ngspice"] .only-both,body[data-sim="ngspice"] .col-ze,body[data-sim="ngspice"] .mh,body[data-sim="ngspice"] .v-ng .dot{display:none}
body[data-sim="zest"] .v-ng,body[data-sim="zest"] .only-ng,body[data-sim="zest"] .only-both,body[data-sim="zest"] .col-ng,body[data-sim="zest"] .mh,body[data-sim="zest"] .v-ze .dot{display:none}
body[data-sim="zest"] .meas td.col-ze{color:inherit}

/* lightbox */
dialog.lb{border:0;padding:0;border-radius:18px;width:min(96vw,1400px);height:min(90vh,900px);background:#fff;box-shadow:0 30px 90px rgba(11,18,32,.35)}
dialog.lb::backdrop{background:rgba(11,18,32,.45);backdrop-filter:blur(4px)}
dialog.lb img{width:100%;height:100%;object-fit:contain;padding:2.6rem 1.2rem 1.2rem}
dialog.lb header{position:absolute;inset:0 0 auto 0;display:flex;justify-content:space-between;align-items:center;padding:.6rem .7rem .6rem 1.2rem;font-weight:600;font-size:.9rem}
dialog.lb button{appearance:none;border:0;background:#e9eeeb;width:2rem;height:2rem;border-radius:50%;cursor:pointer;font-size:1.1rem;line-height:1;color:var(--ink)}

/* motion */
.rv{opacity:0;transform:translateY(14px);transition:opacity .6s cubic-bezier(.2,.7,.2,1),transform .6s cubic-bezier(.2,.7,.2,1)}
.rv.in{opacity:1;transform:none}
@media (prefers-reduced-motion:reduce){.rv{opacity:1;transform:none;transition:none}.hero::before{animation:none}html{scroll-behavior:auto}}

@media (max-width:1100px){.top nav{display:none}.q-body{grid-template-columns:minmax(0,1fr)}.pdks{grid-template-columns:minmax(0,1fr)}}
@media (max-width:820px){.wrap{padding:0 1.1rem}.hero{padding:3rem 0 2rem}.stats{grid-template-columns:repeat(2,minmax(0,1fr))}.how{grid-template-columns:minmax(0,1fr)}.method{grid-template-columns:minmax(0,1fr)}.q-head,.q-body{padding-left:1.1rem;padding-right:1.1rem}.pdks{padding:0 1.1rem 1.2rem}.agree-row{grid-template-columns:9.6rem minmax(0,1fr)}.seg-lbl{display:none}.panel{padding:1.1rem}}
@media (max-width:560px){.brand span{display:none}.figs{grid-template-columns:minmax(0,1fr)}.agree-row>span em{display:none}}
"""

SCRIPT = """<script>
(function(){
  var body = document.body, btns = document.querySelectorAll('[data-set-sim]');
  function keep(){
    document.querySelectorAll('[data-keep-query]').forEach(function(a){
      a.setAttribute('href', a.getAttribute('data-keep-query') + window.location.search);
    });
  }
  function apply(mode, push){
    if (mode !== 'both' && mode !== 'ngspice' && mode !== 'zest') mode = 'both';
    body.setAttribute('data-sim', mode);
    btns.forEach(function(b){ b.setAttribute('aria-pressed', b.getAttribute('data-set-sim') === mode ? 'true' : 'false'); });
    if (push && window.history && history.replaceState) {
      var u = new URL(window.location.href);
      if (mode === 'both') u.searchParams.delete('sim'); else u.searchParams.set('sim', mode);
      history.replaceState(null, '', u.pathname + u.search + u.hash);
    }
    keep();
  }
  btns.forEach(function(b){ b.addEventListener('click', function(){ apply(b.getAttribute('data-set-sim'), true); }); });
  var init = new URLSearchParams(window.location.search).get('sim');
  if (init) apply(init, false); else keep();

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

  var rv = document.querySelectorAll('.rv');
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function(es){
      es.forEach(function(e){ if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
    }, {rootMargin: '0px 0px -6% 0px'});
    rv.forEach(function(el){ io.observe(el); });
  } else rv.forEach(function(el){ el.classList.add('in'); });

  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  document.querySelectorAll('[data-count]').forEach(function(el){
    var to = +el.getAttribute('data-count'), t0 = null;
    if (reduce) return;
    el.textContent = '0';
    function step(t){ if (!t0) t0 = t; var k = Math.min(1, (t - t0) / 900); el.textContent = Math.round(to * (1 - Math.pow(1 - k, 3))); if (k < 1) requestAnimationFrame(step); }
    requestAnimationFrame(step);
  });
})();
</script>"""

LOGO = '<svg viewBox="0 0 28 28" width="26" height="26" aria-hidden="true"><rect width="28" height="28" rx="8" fill="#0b1220"/><path d="M4 16h4l2.4-8 3.6 13 3-9 1.8 4H24" fill="none" stroke="#3ddca0" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/></svg>'


def dual(ng: str, ze: str) -> str:
    return (
        f'<span class="v-ng"><i class="dot"></i>{ng}</span>'
        f'<span class="v-ze"><i class="dot ze"></i>{ze}</span>'
    )


def chips(text: str) -> str:
    return "".join(f'<span class="chip">{t.strip()}</span>' for t in text.split("·"))


def sim_chips(ng: str, ze: str, both: str) -> str:
    return (
        f'<span class="chips only-ng">{chips(ng)}</span>'
        f'<span class="chips only-ze">{chips(ze)}</span>'
        f'<span class="chips only-both">{chips(both)}</span>'
    )


def version_switch(current: str, to_modern: str, to_classic: str) -> str:
    def item(label, key, href):
        if key == current:
            return f'<a aria-current="page">{label}</a>'
        return f'<a href="{href}" data-keep-query="{href}">{label}</a>'

    return (
        '<span class="seg" role="group" aria-label="Site version">'
        + item("New", "modern", to_modern)
        + item("Classic", "classic", to_classic)
        + "</span>"
    )


def delta_db(metric: str, ng: float, ze: float) -> float:
    """Zest minus ngspice headline result in dB (10 log10 of the ratio for linear figures)."""
    return ze - ng if "dB" in metric else 10 * math.log10(ze / ng)


def agreement(b, bases, zest, pdks) -> str:
    rows, deltas = [], []
    for q in b.QUESTIONS:
        qid, metric = q[0], q[7][0]
        pts = []
        for p in pdks:
            if qid in bases[p] and qid in zest.get(p, {}):
                d = delta_db(metric, bases[p][qid][metric], zest[p][qid][metric])
                pts.append((p, d))
                deltas.append(d)
        rows.append((qid, pts))
    if not deltas:
        return ""
    lo = min(-2.0, math.floor(min(deltas)) - 0.5)
    hi = max(2.0, math.ceil(max(deltas)) + 0.5)
    x = lambda d: f"{(d - lo) / (hi - lo) * 100:.2f}%"
    band = f'<span class="band" style="left:{x(-1)};width:{2 / (hi - lo) * 100:.2f}%"></span><span class="zero" style="left:{x(0)}"></span>'
    out = []
    for qid, pts in rows:
        dots = "".join(
            f'<span class="pt" style="left:{x(d)};--c:{PDK_COLOR[p]}" title="{qid} · {b.pdk_mod.PDKS[p].short_label}: {d:+.2f} dB"></span>'
            for p, d in pts
        )
        out.append(
            f'<div class="agree-row"><span><b>{qid}</b><em style="font-style:normal">{b.CIRCUIT[qid]}</em></span>'
            f'<div class="track">{band}{dots}</div></div>'
        )
    ticks = "".join(
        f'<span class="tk" style="left:{x(t)}">{("+" if t > 0 else "") + str(t).replace("-", "−")}</span>'
        for t in range(math.ceil(lo), math.floor(hi) + 1)
    )
    within = sum(abs(d) <= 1 for d in deltas)
    legend = "".join(
        f'<span><i class="dot" style="background:{PDK_COLOR[p]}"></i>{b.pdk_mod.PDKS[p].short_label}</span>' for p in pdks
    )
    return f"""<section class="blk rv" id="agreement"><div class="wrap">
  <div class="sec-h"><h2>Two simulators, one answer</h2><p>Every baseline is measured twice: ngspice with LPTV noise, and Zest with native PSS + PNoise.</p></div>
  <div class="panel">
    <div class="agree-big"><b>{within} / {len(deltas)}</b><span>headline results agree within ±1 dB</span></div>
    {"".join(out)}
    <div class="agree-row axis"><span></span><div class="track">{ticks}</div></div>
    <div class="agree-foot"><span>Zest − ngspice, headline figure of merit in dB (10 log<sub>10</sub> of the ratio for linear figures)</span><span class="legend">{legend}</span></div>
  </div>
</div></section>"""


def question(b, q, bases, zest, pdks) -> str:
    qid, title, bench, folder, tb, dut, an, _, measured = q
    fam, color = FAMILY[bench]
    P = b.pdk_mod.PDKS
    hdr = "".join(f"<th>{P[p].short_label}</th>" for p in pdks)
    rows = []
    for sym, op, desc, fn in b.FACTORS[qid]:
        cells = "".join(
            "<td>"
            + dual(
                fn(bases[p][qid]) if qid in bases[p] else "–",
                fn(zest[p][qid]) if qid in zest.get(p, {}) else "–",
            )
            + "</td>"
            for p in pdks
        )
        rows.append(
            f'<tr{" class=\"tot\"" if op == "=" else ""}><td class="op">{op}</td>'
            f'<th><span class="m">{sym}</span>{f"<small>{desc}</small>" if desc else ""}</th>{cells}</tr>'
        )
    cards = []
    for p in pdks:
        if qid not in bases[p]:
            continue
        r_ng, r_ze = bases[p][qid], zest.get(p, {}).get(qid)
        gates = b.score_mod.questions_for_pdk(p)[qid]["gates"]
        mrows = "".join(
            f'<tr><th>{lab}</th><td class="col-ng">{fn(r_ng)}</td>'
            f'<td class="col-ze">{fn(r_ze) if r_ze is not None else "–"}</td></tr>'
            for lab, fn in measured
        )
        name, _, rest = P[p].label.partition(" (")
        cards.append(
            f'<div class="pdk" style="--p:{PDK_COLOR.get(p, "#64748b")}"><h4><i></i>{name}<small>{rest.rstrip(")")}</small></h4>'
            f'<table class="meas"><tr class="mh"><th></th><th>ngspice</th><th>Zest</th></tr>{mrows}</table>'
            f'<p class="gate"><b>Gates</b>{b.gate_text(gates, P[p])}</p></div>'
        )
    return f"""<article class="q rv" id="{qid.lower()}" style="--c:{color}">
  <div class="q-head">
    <div class="card-top"><span class="qid">{qid}</span><span class="fam">{fam}</span>{sim_chips(an, b.ZEST_AN.get(qid, an), b.BOTH_AN.get(qid, an))}</div>
    <h3>{title}</h3>
    <p><b>Baseline</b>{dut}</p>
  </div>
  <div class="q-body">
    <div class="figs">
      <a class="pane" href="canvas/{folder}/answer.svg" target="_blank" rel="noopener" data-cap="{qid} testbench" title="Testbench: {tb}"><img src="canvas/{folder}/answer.svg" alt="Testbench: {tb}" loading="lazy"><span>Testbench</span></a>
      <a class="pane" href="canvas/{folder}/cell-DUT.svg" target="_blank" rel="noopener" data-cap="{qid} baseline circuit" title="Baseline: {dut}"><img src="canvas/{folder}/cell-DUT.svg" alt="Baseline: {dut}" loading="lazy"><span>Baseline circuit</span></a>
    </div>
    <div class="tblwrap"><table class="fac"><tr><td></td><th>Figure of merit</th>{hdr}</tr>{"".join(rows)}</table></div>
  </div>
  <div class="pdks">{"".join(cards)}</div>
</article>"""


def render(b, bases, zest, pdks, methods_html: str, open_html: str) -> str:
    P = b.pdk_mod.PDKS
    n_q, n_p = len(b.QUESTIONS), len(pdks)
    n_ze = sum(q[0] in zest.get(p, {}) for q in b.QUESTIONS for p in pdks)
    names = [P[p].short_label.replace(" · ", " (") + ")" for p in pdks]
    pdk_list = ", ".join(names[:-1]) + " and " + names[-1]

    cards = []
    for q in b.QUESTIONS:
        qid, bench = q[0], q[2]
        metric, fmt = q[7]
        fam, color = FAMILY[bench]
        verb, _, expr = b.GOAL[qid].partition(" ")
        rows = "".join(
            f'<div class="pdkrow"><span>{P[p].label.partition(" (")[0]}</span><span>'
            + dual(
                fmt(bases[p][qid][metric]) if qid in bases[p] else "–",
                fmt(zest[p][qid][metric]) if qid in zest.get(p, {}) else "–",
            )
            + "</span></div>"
            for p in pdks
        )
        cards.append(
            f'<a class="card rv" href="#{qid.lower()}" style="--c:{color}">'
            f'<div class="card-top"><span class="qid">{qid}</span><span class="fam">{fam}</span></div>'
            f'<div class="goal"><small>{"Maximise" if verb == "max" else "Minimise"}</small>{expr}</div>'
            f'<div class="pdkrows">{rows}</div></a>'
        )

    opens = "".join(
        f'<div class="oq rv"><span class="qid">{i}</span><h3>{t}</h3><p>{body}</p></div>'
        for i, t, body in re.findall(r'<li><b><span class="id">(Q\d+)</span>(.*?)</b><p>(.*?)</p></li>', open_html, re.S)
    )
    methods = "".join(
        f'<div class="method"><h3>{t.rstrip(".")}</h3><p>{body.strip()}</p></div>'
        for t, body in re.findall(r"<p[^>]*><strong>(.*?)</strong>(.*?)</p>", methods_html, re.S)
    )
    details = "".join(question(b, q, bases, zest, pdks) for q in b.QUESTIONS)

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Analog and Mixed-Signal Circuit Design Grand Challenges</title>
<meta name="description" content="Open-ended fundamental problems in analog and mixed-signal circuit design across three open PDKs (SKY130, IHP SG13G2, GF180MCU) on ngspice and Zest.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS}">
<style>
{CSS}</style>
</head>
<body data-sim="both">
<header class="top"><div class="wrap">
  <a class="brand" href="#top">{LOGO}<span>AMS Grand Challenges</span></a>
  <nav><a href="#questions">Challenges</a><a href="#agreement">Simulators</a><a href="#open">Open questions</a><a href="#methods">Methods</a></nav>
  <span class="grow"></span>
  <span class="seg-lbl">Simulator</span>
  <span class="seg" role="group" aria-label="Simulator view">
    <button type="button" data-set-sim="both" aria-pressed="true">Both</button>
    <button type="button" data-set-sim="ngspice" aria-pressed="false">ngspice</button>
    <button type="button" data-set-sim="zest" aria-pressed="false">Zest</button>
  </span>
  {version_switch("modern", "./", "classic/")}
  <a class="icon-btn" href="{GITHUB}" target="_blank" rel="noopener" aria-label="ETH-EECIS/ams-grand-challenges on GitHub" title="ETH-EECIS/ams-grand-challenges on GitHub"><svg viewBox="0 0 16 16" width="20" height="20" aria-hidden="true"><path fill="currentColor" d="{GH_PATH}"/></svg></a>
</div></header>

<main id="top">
<section class="hero"><div class="wrap">
  <span class="eyebrow"><b></b>Open problems · open PDKs · open source</span>
  <h1>Analog and Mixed-Signal Circuit Design Grand Challenges</h1>
  <p class="lede">Open-ended, fundamental problems in analog and mixed-signal circuit design. Each challenge fixes a testbench around a black-box circuit; <strong>only the box is designed</strong>. No known topology is optimal, and every result is measured on <strong>{pdk_list}</strong>.</p>
  <p class="byline">Questions Q1–Q8 (including the clocked amplifier variants Q1c, Q2c) authored by <strong>Taekwang Jang</strong> (ETH Zurich). Released under the MIT License.</p>
  <div class="stats">
    <div class="stat"><b data-count="{n_q}">{n_q}</b><span>runnable challenges</span></div>
    <div class="stat"><b data-count="{n_p}">{n_p}</b><span>open foundry PDKs</span></div>
    <div class="stat"><b data-count="{n_q * n_p}">{n_q * n_p}</b><span>benchmarks with a verified baseline</span></div>
    <div class="stat"><b><span data-count="{n_ze}">{n_ze}</span> / {n_q * n_p}</b><span>cross-checked on a second simulator</span></div>
  </div>
</div></section>

<section class="blk rv" id="how"><div class="wrap">
  <div class="sec-h"><h2>How a challenge works</h2></div>
  <div class="how">
    <div class="step"><em>1</em><h3>The testbench is fixed</h3><p>Sources, loads, clocks and measurements are frozen. Your circuit plugs in as one black box, built from PDK devices only.</p></div>
    <div class="step"><em>2</em><h3>The baseline scores 0</h3><p>For each PDK, the best verified structure so far sets the reference. It passes every PVT, Monte Carlo and functional gate.</p></div>
    <div class="step"><em>3</em><h3>Every 10× is +1</h3><p>Score is log<sub>10</sub> of the improvement over the baseline; for dB figures of merit, the difference divided by 10.</p></div>
  </div>
  <div class="scale">
    <div class="scale-track"><i style="left:33.33%"></i><i style="left:66.66%"></i></div>
    <div class="scale-labels">
      <div style="left:0"><b>−1</b><span>illegal netlist or failed gate</span></div>
      <div style="left:33.33%"><b>0</b><span>baseline</span></div>
      <div style="left:66.66%"><b>+1</b><span>10× better</span></div>
      <div style="left:100%"><b>+2</b><span>100× better</span></div>
    </div>
  </div>
</div></section>

<section class="blk" id="questions"><div class="wrap">
  <div class="sec-h"><h2>Runnable challenges</h2><p>Baseline figure of merit on each PDK.</p><span class="legend only-both"><span><i class="dot"></i>ngspice</span><span><i class="dot ze"></i>Zest</span></span></div>
  <div class="cards">{"".join(cards)}</div>
</div></section>

{agreement(b, bases, zest, pdks)}

<section class="blk" id="details"><div class="wrap">
  <div class="sec-h"><h2>Baselines in detail</h2><p>Testbench, reference circuit, figure-of-merit breakdown, measurements and gates.</p></div>
  {details}
</div></section>

<section class="blk" id="open"><div class="wrap">
  <div class="sec-h"><h2>Open questions</h2><p>Fundamental architectural and theoretical problems, not yet runnable.</p></div>
  <div class="open">{opens}</div>
</div></section>

<section class="blk rv" id="methods"><div class="wrap">
  <div class="sec-h"><h2>Methods and rules</h2></div>
  <div class="panel">{methods}</div>
</div></section>
</main>

<footer><div class="wrap"><span>AMS Grand Challenges · ETH Zurich · MIT License</span><span><a href="{GITHUB}" target="_blank" rel="noopener">GitHub</a> · <a href="classic/" data-keep-query="classic/">Classic version</a></span></div></footer>
<dialog class="lb"><header><b></b><button type="button" aria-label="Close">×</button></header><img alt=""></dialog>
{SCRIPT}
</body>
</html>
"""

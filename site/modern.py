"""Modern front page for the AMS Grand Challenges site.

Rendered by site/build_page.py from the measured open-PDK baselines (ngspice & Zest) and netlist attributions:

    python3 site/build_page.py   # writes site/index.html (this design) and site/classic/index.html
"""

from __future__ import annotations

import html as html_mod
import math
import re
from pathlib import Path

GITHUB = "https://github.com/ETH-EECIS/ams-grand-challenges"
GITHUB_BLOB = f"{GITHUB}/blob/main"
FONTS = "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500&family=STIX+Two+Text:ital@0;1&display=swap"
GH_PATH = "M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27s1.36.09 2 .27c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z"

# ETH Zurich corporate colours
ETH_BLUE, ETH_BRONZE, ETH_RED, ETH_GREY = "#215CAF", "#8E6713", "#B7352D", "#6F6F6F"

# bench family -> (label, accent colour)
FAMILY = {
    "amp": ("CT amplifier", ETH_BLUE),
    "amp_clk": ("Clocked amplifier", ETH_BLUE),
    "comp": ("Comparator", ETH_BLUE),
    "pd": ("Phase detector", ETH_BLUE),
    "vco": ("VCO", ETH_BLUE),
    "osc": ("Oscillator", ETH_BLUE),
}
PDK_COLOR = {"sky130": ETH_BLUE, "ihp_sg13g2": ETH_RED, "gf180": ETH_GREY}

# marks of record holders and baselines, shared with the classic page
HOLDER_CSS = """/* who holds a cell: a record has a blue figure, the baseline it beat and a name; baselines stay quiet */
.ov td.cell{padding:.5rem .9rem .5rem 1rem;min-width:13.2rem}
.cv{display:flex;flex-direction:column;align-items:flex-start;gap:.12rem}
.num{font:700 1.08rem/1.25 var(--sans);letter-spacing:-.01em;color:var(--ink-2);white-space:nowrap}
.num small{font-size:.76rem;font-weight:500;letter-spacing:0;color:var(--ink-3)}
.rec .num{color:var(--accent)}
.was{font:500 .8rem/1.2 var(--sans);color:var(--ink-3);white-space:nowrap}
.cs{display:flex;align-items:baseline;gap:.6rem;margin-top:.08rem;font:500 .8rem/1.35 var(--sans);color:var(--ink-3)}
.z2{color:var(--ze)}
.cs a.who,a.who{white-space:nowrap;font-weight:600;color:var(--ink);text-decoration:none}
.who svg{margin-right:.3rem;vertical-align:-.12em;color:var(--accent)}
.cs a.base,a.base{color:var(--ink-3);font-weight:500;text-decoration:none}
a.who:hover,a.base:hover{text-decoration:underline;text-underline-offset:2px}
[data-sim="both"] .n-ze,[data-sim="ngspice"] .n-ze,[data-sim="ngspice"] .z2,[data-sim="zest"] .n-ng,[data-sim="zest"] .z2{display:none}
.key{display:flex;flex-wrap:wrap;gap:.3rem 1.6rem;margin:0 0 .7rem;font-size:.88rem;color:var(--ink-2)}
.key span{display:inline-flex;align-items:center;gap:.5rem}
.key svg{color:var(--accent)}
.key .now{font-weight:700;color:var(--accent)}
.key b{color:var(--ink);font-weight:700}
"""

CSS = """:root{
  --bg:#fff; --card:#fff; --line:#dfe4ec; --line-2:#c5cedb; --ink:#14191f; --ink-2:#4a5361; --ink-3:#6f7785;
  --ng:#215CAF; --ze:#8E6713; --accent:#215CAF; --deep:#08407E; --tint:#e9eff7; --tint-2:#d3deef;
  --sans:"Inter","Helvetica Neue",Arial,sans-serif;
  --math:"STIX Two Text","Times New Roman",serif;
  --code:"JetBrains Mono",ui-monospace,Menlo,monospace;
  --shadow:none;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:400 15px/1.55 var(--sans);-webkit-font-smoothing:antialiased;font-variant-numeric:tabular-nums;overflow-x:hidden}
a{color:inherit}
.wrap{max-width:108rem;margin:0 auto;padding:0 2rem}
.m{font-family:var(--math);font-size:1.08em;white-space:nowrap}
.m i,i{font-family:var(--math);font-style:italic}
sub,sup{font-size:.7em;line-height:0}
code{font-family:var(--code);font-size:.84em;background:#eef2f8;border-radius:4px;padding:.05em .32em;color:#1f2a3a}

/* top bar */
.top{position:sticky;top:0;z-index:30;background:rgba(255,255,255,.9);backdrop-filter:saturate(1.6) blur(14px);border-bottom:1px solid var(--line)}
.top .wrap{display:flex;align-items:center;gap:.5rem .75rem;height:3.5rem}
.brand{display:flex;align-items:center;gap:.5rem;font-weight:700;letter-spacing:-.01em;text-decoration:none;white-space:nowrap}
.brand svg{display:block}
.top nav{display:flex;gap:.1rem;margin-left:.35rem}
.top nav a{padding:.32rem .55rem;border-radius:999px;text-decoration:none;color:var(--ink-2);font-weight:500;font-size:.87rem;white-space:nowrap}
.top nav a:hover{background:#e9eef5;color:var(--ink)}
.grow{flex:1}
.seg{display:inline-flex;padding:3px;background:#e9eef5;border-radius:999px;gap:2px}
.seg button,.seg a{appearance:none;border:0;background:transparent;color:var(--ink-2);font:600 .78rem/1 var(--sans);padding:.4rem .68rem;border-radius:999px;cursor:pointer;text-decoration:none;white-space:nowrap;transition:background .15s,color .15s,box-shadow .15s}
.seg button:hover,.seg a:hover{color:var(--ink)}
.seg [aria-pressed="true"],.seg [aria-current="page"]{background:#fff;color:var(--ink);box-shadow:0 1px 3px rgba(11,18,32,.14)}
.seg button[data-set-sim="ngspice"][aria-pressed="true"]{color:var(--ng)}
.seg button[data-set-sim="zest"][aria-pressed="true"]{color:var(--ze)}
.seg-lbl{font-size:.78rem;font-weight:500;color:var(--ink-3);white-space:nowrap}
.icon-btn{display:inline-flex;align-items:center;justify-content:center;width:2.2rem;height:2.2rem;border-radius:999px;color:var(--ink-2);flex-shrink:0}
.icon-btn:hover{background:#e9eef5;color:var(--ink)}

/* hero: white; the table right below carries the records */
.hero{padding:2.2rem 0 1.4rem}
h1{margin:0;font:800 clamp(2.1rem,4.2vw,3.3rem)/1.05 var(--sans);letter-spacing:-.03em;color:var(--ink)}
.lede{margin:.8rem 0 0;max-width:40rem;font-size:1.06rem;line-height:1.5;color:var(--ink-2)}
.lede strong{color:var(--ink);font-weight:600}
.stats{display:flex;flex-wrap:wrap;gap:.8rem 2.2rem;margin-top:1.5rem}
.stat b{display:block;font:700 1.5rem/1.15 var(--sans);letter-spacing:-.02em}
.stat>span{font-size:.86rem;color:var(--ink-3)}
.stat .hl{color:var(--accent)}

/* sections */
section.blk{padding:1.6rem 0 0}
.sec-h{display:flex;flex-wrap:wrap;align-items:baseline;gap:.2rem 1rem;margin:0 0 .7rem}
.sec-h h2{margin:0;font:700 1.35rem/1.15 var(--sans);letter-spacing:-.025em}
.sec-h p{margin:0;color:var(--ink-2)}
.legend{display:inline-flex;gap:1rem;font-size:.82rem;color:var(--ink-2);font-weight:500}
.dot{display:inline-block;width:.5rem;height:.5rem;border-radius:50%;margin-right:.4rem;vertical-align:.06em;background:var(--ng)}
.dot.ze{background:var(--ze)}
.panel{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:1rem 1.2rem;box-shadow:var(--shadow)}

""" + HOLDER_CSS + """.fac tr.recrow th,.fac tr.recrow td{border-top:1px solid var(--line-2);padding-top:.45rem;padding-bottom:.45rem}
.fac .num{font-size:.95rem}
.record{margin-top:.9rem;padding-top:.7rem;border-top:1px solid var(--line-2)}
.record p{margin:.4rem 0 .5rem;font-size:.84rem;color:var(--ink-2)}
.pdk h4 .base{margin-left:auto;font-size:.76rem}

/* how it works & simulator agreement */
.duo{display:grid;grid-template-columns:minmax(0,.88fr) minmax(0,1.12fr);gap:1rem;align-items:stretch}
.duo>div{display:flex;flex-direction:column}
.duo .panel{flex:1}
.how{display:grid;gap:.82rem}
.step{display:grid;grid-template-columns:1.95rem minmax(0,1fr);gap:.08rem .72rem}
.step em{display:inline-flex;align-items:center;justify-content:center;width:1.95rem;height:1.95rem;border-radius:10px;background:#f1f3f6;color:var(--ink);font:700 .9rem/1 var(--sans);font-style:normal;grid-row:span 2}
.step h3{margin:0;font:700 .97rem/1.3 var(--sans);letter-spacing:-.01em}
.step p{margin:0;color:var(--ink-2);font-size:.87rem}
.sp-ex{margin:.9rem 0 0;padding:.6rem .8rem;background:#f5f7fa;border:1px solid var(--line);border-radius:10px;font:400 .77rem/1.48 var(--code);color:#1f2a3a;overflow-x:auto}
.sp-ex .cm{color:var(--ink-3)}

/* agreement chart */
.agree-row{display:grid;grid-template-columns:10.5rem minmax(0,1fr);align-items:center;gap:0 1rem;height:1.55rem}
.agree-row>span{font-size:.86rem;color:var(--ink-2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.agree-row>span b{color:var(--ink);font-weight:700;margin-right:.45rem}
.track{position:relative;height:100%;border-bottom:1px dashed var(--line)}
.track .band{position:absolute;top:0;bottom:-1px;background:rgba(20,25,31,.045)}
.track .zero{position:absolute;top:0;bottom:-1px;width:1.5px;background:var(--line-2)}
.track .pt{position:absolute;top:50%;width:11px;height:11px;margin:-5.5px 0 0 -5.5px;border-radius:50%;background:var(--c);border:2px solid #fff;box-shadow:0 0 0 1px color-mix(in srgb,var(--c) 55%,transparent);opacity:.92;transition:transform .15s}
.track .pt:hover{transform:scale(1.5);z-index:2}
.axis{height:1.6rem}
.axis .track{border:0}
.axis .tk{position:absolute;top:.35rem;transform:translateX(-50%);font-size:.74rem;color:var(--ink-3)}
.agree-foot{display:flex;flex-wrap:wrap;gap:.4rem 1.4rem;justify-content:space-between;margin-top:.6rem;font-size:.82rem;color:var(--ink-2)}
.agree-big{display:flex;flex-wrap:wrap;align-items:baseline;gap:.2rem .7rem;margin:0 0 .55rem}
.agree-big b{font:800 1.4rem/1 var(--sans);letter-spacing:-.03em;color:var(--accent)}
.agree-big span{font-size:.86rem;color:var(--ink-2)}

/* overview leaderboard */
.qid{display:inline-flex;align-items:center;justify-content:center;min-width:2.6rem;height:1.6rem;padding:0 .5rem;border-radius:8px;background:#f1f3f6;color:var(--ink);font:800 .88rem/1 var(--sans);letter-spacing:-.01em;text-decoration:none}
.ov{background:var(--card);border:1px solid var(--line);border-radius:8px;box-shadow:var(--shadow);overflow-x:auto}
.ov th,.ov td{text-align:left;padding:.42rem 1rem;border-top:1px solid var(--line);white-space:nowrap;font-size:.9rem;vertical-align:middle}
.ov tr:first-child th{border-top:0;font-size:.74rem;font-weight:600;color:var(--ink-3);padding-top:.6rem;padding-bottom:.5rem}
.ov td{font-weight:600}
.ov td.c{font-weight:500;color:var(--ink-2)}
.ov td.g{font-weight:500}
.ov tr[data-href]{cursor:pointer;transition:background .12s}
.ov tr[data-href]:hover{background:#f7f8fa}
.v-ng,.v-ze{display:block;line-height:1.4}

/* detail cards */
.q{scroll-margin-top:4.5rem;background:var(--card);border:1px solid var(--line);border-radius:8px;box-shadow:var(--shadow);margin-top:.85rem;overflow:hidden}
.q-head{position:relative;display:flex;flex-wrap:wrap;align-items:center;gap:.3rem .8rem;padding:.7rem 1.2rem;border-bottom:1px solid var(--line)}
.q-head h3{margin:0;font:700 1.12rem/1.25 var(--sans);letter-spacing:-.02em}
.q-head p{margin:0;flex-basis:100%;color:var(--ink-2);font-size:.86rem}
.q-head p b{color:var(--ink);font-weight:600;margin-right:.35rem}
.chips{display:flex;flex-wrap:wrap;gap:.35rem;margin-left:auto}
.chip{font:500 .74rem/1 var(--code);padding:.36rem .55rem;border-radius:7px;background:#fff;border:1px solid var(--line);color:var(--ink-2);white-space:nowrap}
.q-body{display:grid;grid-template-columns:minmax(0,.75fr) minmax(0,1.25fr);gap:1.2rem;padding:.9rem 1.2rem 1rem}
.figs{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.6rem;align-content:start}
.pane{position:relative;display:block;aspect-ratio:3/2;background:#fff;border:1px solid var(--line);border-radius:10px;overflow:hidden;cursor:zoom-in;transition:border-color .15s,box-shadow .15s}
.pane:hover{border-color:var(--c);box-shadow:0 10px 26px -14px color-mix(in srgb,var(--c) 60%,transparent)}
.pane img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;padding:1.5rem .4rem .4rem}
.pane span{position:absolute;top:.4rem;left:.55rem;font-size:.68rem;font-weight:700;letter-spacing:.05em;text-transform:uppercase;color:var(--ink-3)}
.rf{grid-column:1/-1;min-width:0;border-top:1px solid var(--line);padding-top:.8rem}
.rf>input{position:absolute;opacity:0;pointer-events:none}
.rf-h{display:flex;flex-wrap:wrap;align-items:center;gap:.4rem .9rem}
.rf-h h4{margin:0;font:700 .92rem/1.2 var(--sans)}
.rf-h small{color:var(--ink-3);font-size:.76rem}
.rf-h label{padding:.42rem .8rem;border-radius:999px;font:600 .78rem/1 var(--sans);color:var(--ink-2);cursor:pointer}
.rf-p{display:none}
.rf-p p .who{margin-right:.7rem}
.rf-p p{margin:.6rem 0 .5rem;font-size:.84rem;color:var(--ink-2)}
.rf>input:nth-of-type(1):checked~.rf-p:nth-of-type(2){display:block}
.rf>input:nth-of-type(1):checked~.rf-h label:nth-of-type(1){background:#fff;color:var(--ink);box-shadow:0 1px 3px rgba(11,18,32,.16)}
.rf>input:nth-of-type(1):focus-visible~.rf-h label:nth-of-type(1){outline:2px solid var(--accent)}
.rf>input:nth-of-type(2):checked~.rf-p:nth-of-type(3){display:block}
.rf>input:nth-of-type(2):checked~.rf-h label:nth-of-type(2){background:#fff;color:var(--ink);box-shadow:0 1px 3px rgba(11,18,32,.16)}
.rf>input:nth-of-type(2):focus-visible~.rf-h label:nth-of-type(2){outline:2px solid var(--accent)}
.rf>input:nth-of-type(3):checked~.rf-p:nth-of-type(4){display:block}
.rf>input:nth-of-type(3):checked~.rf-h label:nth-of-type(3){background:#fff;color:var(--ink);box-shadow:0 1px 3px rgba(11,18,32,.16)}
.rf>input:nth-of-type(3):focus-visible~.rf-h label:nth-of-type(3){outline:2px solid var(--accent)}
.pane.wide{aspect-ratio:auto;overflow-x:auto;text-align:center}
.pane.wide img{position:static;width:min(100%,calc(var(--w)*.92));height:auto;padding:0}
.tblwrap{overflow-x:auto}
table{border-collapse:collapse;width:100%}
.fac th,.fac td{text-align:left;padding:.28rem .7rem .28rem 0;border-top:1px solid var(--line);vertical-align:top;font-size:.84rem}
.fac .v-ng,.fac .v-ze{line-height:1.3}
.fac tr:first-child th,.fac tr:first-child td{border-top:0;font-size:.76rem;font-weight:600;color:var(--ink-3);white-space:nowrap;padding-top:0}
.fac td{white-space:nowrap;font-weight:500}
.fac th{font-weight:500}
.fac th small{display:block;font:400 .74rem/1.25 var(--sans);color:var(--ink-3);margin-top:.1rem}
.fac td.op{width:1.5rem;padding-right:.3rem;color:var(--ink-3);font-family:var(--math);font-size:1.1rem;text-align:center}
.fac tr.tot th,.fac tr.tot td{border-top:1px solid var(--line-2);font-weight:700;font-size:.88rem}
.fac tr.tot td.op{border-radius:10px 0 0 10px;color:var(--c)}
.fac tr.tot td:last-child{border-radius:0 10px 10px 0}
.fac tr.tot+tr.tot th,.fac tr.tot+tr.tot td{background:transparent;border-top:1px solid var(--line)}
.fac tr.att th,.fac tr.att td{vertical-align:middle}
.fac tr.att th{font-size:.78rem;color:var(--ink-3);font-weight:500}
.pdks{grid-column:1/-1;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:0 1.2rem}
.pdk{min-width:0}
.mwrap{overflow-x:auto}
.pdk h4{margin:0 0 .3rem;font:700 .8rem/1.2 var(--sans);display:flex;align-items:center;gap:.45rem;flex-wrap:wrap}
.pdk h4 i{width:.55rem;height:.55rem;border-radius:3px;background:var(--p)}
.pdk h4 small{font-weight:500;color:var(--ink-3)}
.meas th,.meas td{padding:.08rem .6rem .08rem 0;font-size:.78rem;text-align:left;white-space:nowrap}
.meas th{font-weight:400;color:var(--ink-2)}
.meas td{font-weight:600}
.meas td.col-ze{color:var(--ze)}
.meas tr.mh th{font-size:.68rem;font-weight:600;color:var(--ink-3);border-bottom:1px solid var(--line)}
.gate{margin:.35rem 0 0;font-size:.74rem;line-height:1.4;color:var(--ink-3)}
.gate b{color:var(--ink-2);margin-right:.4rem}

/* open questions & methods */
.open{display:grid;grid-template-columns:repeat(auto-fill,minmax(17rem,1fr));gap:.7rem}
.oq{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:.8rem 1rem;box-shadow:var(--shadow);--c:#64748b}
.oq h3{margin:.45rem 0 .25rem;font:700 .96rem/1.3 var(--sans);letter-spacing:-.01em}
.oq p{margin:0;color:var(--ink-2);font-size:.85rem}
.method{display:grid;grid-template-columns:15rem minmax(0,1fr);gap:.4rem 2rem;padding:.8rem 0;border-top:1px solid var(--line)}
.method:first-child{border-top:0;padding-top:.2rem}
.method:last-child{padding-bottom:.2rem}
.method h3{margin:0;font:700 1.05rem/1.3 var(--sans);letter-spacing:-.01em}
.method p{margin:0;color:var(--ink-2);font-size:.86rem}
.method p strong{color:var(--ink)}

/* compact standard citation */
.bib-box{position:relative;max-width:46rem}
.bib-box pre{margin:0;padding:.7rem 4.6rem .7rem .9rem;background:var(--card);border:1px solid var(--line);border-radius:12px;box-shadow:var(--shadow);font:400 .78rem/1.5 var(--code);color:#1f2a3a;overflow-x:auto}
.copy-btn{position:absolute;top:.5rem;right:.5rem;appearance:none;border:1px solid var(--line);background:#f5f7fa;color:var(--ink-2);font:600 .73rem/1 var(--sans);padding:.34rem .6rem;border-radius:7px;cursor:pointer;transition:background .14s,border-color .14s,color .14s}
.copy-btn:hover{background:var(--tint);border-color:#a6bedf;color:var(--accent)}

footer{margin-top:2rem;border-top:1px solid var(--line);padding:1.5rem 0 2.2rem;color:var(--ink-3);font-size:.86rem}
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
dialog.lb button{appearance:none;border:0;background:#e9eef5;width:2rem;height:2rem;border-radius:50%;cursor:pointer;font-size:1.1rem;line-height:1;color:var(--ink)}

@media (max-width:1500px){.q-body{grid-template-columns:minmax(0,.6fr) minmax(0,1.4fr)}.figs{grid-template-columns:minmax(0,1fr)}}
@media (max-width:1100px){.q-body{grid-template-columns:minmax(0,1fr)}.figs{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:1100px){.top nav{display:none}.duo{grid-template-columns:minmax(0,1fr)}}
@media (max-width:1040px){.ov .c{display:none}.ov th,.ov td{padding:.35rem .45rem;font-size:.8rem}.ov th:first-child,.ov td:first-child{padding-left:.6rem}}
@media (max-width:820px){.wrap{padding:0 1.1rem}.ov td.cell{min-width:11rem}.method{grid-template-columns:minmax(0,1fr)}.q-body{grid-template-columns:minmax(0,1fr)}.pdks{grid-template-columns:minmax(0,1fr);gap:.8rem}.pane.wide img{width:calc(var(--w)*.8);max-width:none}.agree-row{grid-template-columns:9.6rem minmax(0,1fr)}.seg-lbl{display:none}}
@media (max-width:560px){.brand span,.top .seg[aria-label="Site version"]{display:none}.figs{grid-template-columns:minmax(0,1fr)}.agree-row>span em{display:none}}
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
    if (mode !== 'both' && mode !== 'ngspice' && mode !== 'zest') mode = 'ngspice';
    body.setAttribute('data-sim', mode);
    btns.forEach(function(b){ b.setAttribute('aria-pressed', b.getAttribute('data-set-sim') === mode ? 'true' : 'false'); });
    if (push && window.history && history.replaceState) {
      var u = new URL(window.location.href);
      if (mode === 'ngspice') u.searchParams.delete('sim'); else u.searchParams.set('sim', mode);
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
        setTimeout(function(){ cb.textContent = 'Copy'; }, 1500);
      });
    });
  }
})();
</script>"""

LOGO = '<svg viewBox="0 0 32 32" width="26" height="26" aria-hidden="true"><rect width="32" height="32" rx="6" fill="#215CAF"/><path d="M4.5 20.5h5l3.2-12 4.6 17 3.4-11 2 6h4.8" fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'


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


def sim_switch() -> str:
    return (
        '<span class="seg" role="group" aria-label="Reference simulator">'
        '<button type="button" data-set-sim="ngspice" aria-pressed="true">ngspice</button>'
        '<button type="button" data-set-sim="zest" aria-pressed="false">Zest</button>'
        '<button type="button" data-set-sim="both" aria-pressed="false">Both</button>'
        "</span>"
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


CUP = '<svg viewBox="0 0 16 16" width="13" height="13" aria-hidden="true"><path fill="currentColor" d="M4 1h8v1.6h2.6v1.9A3.4 3.4 0 0 1 11.500 7.900 4 4 0 0 1 8.900 9.900V12h2.300v2H4.800v-2h2.300V9.900a4 4 0 0 1-2.600-2A3.400 3.400 0 0 1 1.400 4.500V2.600H4Zm0 3.100H2.900v.4c0 .8.400 1.400 1.100 1.700Zm8 0v2.100c.700-.300 1.100-.900 1.100-1.700v-.4Z"/></svg>'


def holder(author: str, rel_path: str, text: str | None = None) -> str:
    """Link to a netlist: the name of a record holder, or a quiet `Baseline`."""
    base = author.strip().lower() == "baseline"
    label = text or ("Baseline" if base else author)
    title = html_mod.escape(f"SPICE netlist by {author} ({rel_path})")
    mark = "" if base else CUP
    return (
        f'<a class="{"base" if base else "who"}" href="{GITHUB_BLOB}/{rel_path}" target="_blank" rel="noopener" '
        f'title="{title}">{mark}{html_mod.escape(label)}</a>'
    )


def number(text: str) -> str:
    """Split `2.50 MHz/µW` into a large figure and a small unit."""
    n, _, unit = text.partition(" ")
    return f"{n} <small>{unit}</small>" if unit else n


def result(metric, fmt, base, base_ze, rec, link) -> str:
    """A result and its holder, laid out the same way everywhere on the site.

    First line: the value, and for a record the baseline it beat. Second line, always flush left under the
    value: the trophy with the name of the record holder, or `Baseline`; then the Zest value."""
    now, now_ze = (rec["metrics"], rec.get("zest")) if rec else (base, base_ze)
    ng, ze = fmt(now[metric]), fmt(now_ze[metric]) if now_ze else "–"
    was = ""
    if rec:
        was = f'<span class="was n-ng">baseline {fmt(base[metric]).partition(" ")[0]}</span>'
        if now_ze and base_ze:
            was += f'<span class="was n-ze">baseline {fmt(base_ze[metric]).partition(" ")[0]}</span>'
    small = f'<span class="z2">Zest {ze.partition(" ")[0]}</span>'
    return (
        f'<div class="res{" rec" if rec else ""}"><div class="cv"><span class="num n-ng">{number(ng)}</span>'
        f'<span class="num n-ze">{number(ze)}</span></div><div class="cs">{link}{small}</div>'
        f'{f"<div class=\"cv\">{was}</div>" if was else ""}</div>'
    )


def board_cell(metric, fmt, base, base_ze, rec, link) -> str:
    """One question on one PDK in the overview."""
    return f'<td class="cell">{result(metric, fmt, base, base_ze, rec, link)}</td>'


def current_record(records, p, qid):
    """Current record of a question on a PDK, or None while the baseline is still the best."""
    r = records.get(p, {}).get(qid)
    return r[-1] if r else None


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
    within = sum(abs(d) <= 1.05 for d in deltas)
    legend = "".join(
        f'<span><i class="dot" style="background:{PDK_COLOR[p]}"></i>{b.pdk_mod.PDKS[p].short_label}</span>' for p in pdks
    )
    return f"""<div>
  <div class="sec-h"><h2>Two simulators, one answer</h2><p>ngspice with LPTV noise vs Zest with native PSS + PNoise.</p></div>
  <div class="panel">
    <div class="agree-big"><b>{within} / {len(deltas)}</b><span>reference baselines agree within ~1 dB</span></div>
    {"".join(out)}
    <div class="agree-row axis"><span></span><div class="track">{ticks}</div></div>
    <div class="agree-foot"><span>Zest − ngspice, headline figure of merit in dB (10 log<sub>10</sub> of the ratio for linear figures)</span><span class="legend">{legend}</span></div>
  </div>
</div>"""


def record_html(rec, measured, p, qid, headline, base, base_ze) -> str:
    """Measurements of the current record, below the baseline's."""
    if not rec:
        return ""
    ze = rec.get("zest")
    rows = "".join(
        f'<tr><th>{lab}</th><td class="col-ng">{fn(rec["metrics"])}</td><td class="col-ze">{fn(ze) if ze else "–"}</td></tr>'
        for lab, fn in measured
    )
    return (
        f'<div class="record">{result(*headline, base, base_ze, rec, holder(rec["author"], f"sim/records/{p}/{qid}.sp"))}'
        f'<div class="mwrap"><table class="meas"><tr class="mh"><th></th><th>ngspice</th><th>Zest</th></tr>{rows}</table></div></div>'
    )


SIZE_NOTE = "Transistors: W/L of one finger in µm, nf fingers, m devices in parallel. Resistors W/L, ×n in series; capacitors W×L."


def drawing(p, qid):
    """Path below site/ and width of a record's drawing, whose sizes come from its netlist (record_drawing.py)."""
    path = f"canvas/records/{p}/{qid}.svg"
    head = (Path(__file__).parent / path).read_text()[:400]
    return path, round(float(re.search(r'viewBox="\S+ \S+ (\S+)', head)[1]))


def record_figure(qid, recs, pdks, P) -> str:
    """The record circuits of a question, drawn with every device size; one tab per PDK."""
    have = [p for p in pdks if recs[p]]
    if not have:
        return ""
    ids = {p: f"rf-{qid.lower()}-{p}" for p in have}
    inputs = "".join(f'<input type="radio" name="rf-{qid.lower()}" id="{ids[p]}"{" checked" if i == 0 else ""}>' for i, p in enumerate(have))
    tabs = "".join(f'<label for="{ids[p]}">{P[p].short_label}</label>' for p in have)
    panels = []
    for p in have:
        path, w = drawing(p, qid)
        name = html_mod.escape(f"{qid} record circuit, {P[p].short_label}")
        panels.append(
            f'<div class="rf-p"><p>{holder(recs[p]["author"], f"sim/records/{p}/{qid}.sp")}<span>{html_mod.escape(recs[p]["topology"])} <small>({recs[p]["date"]})</small></span></p>'
            f'<a class="pane wide" href="{path}" target="_blank" rel="noopener" data-cap="{name}. {SIZE_NOTE}">'
            f'<img src="{path}" alt="{name}, with device sizes" style="--w:{w}px" loading="lazy"></a></div>'
        )
    return (
        f'<div class="rf">{inputs}<div class="rf-h"><h4>Record circuit</h4><div class="seg">{tabs}</div><small>{SIZE_NOTE}</small></div>'
        f'{"".join(panels)}</div>'
    )


def question(b, q, bases, zest, meta, pdks, records) -> str:
    qid, title, bench, folder, tb, dut, an, _, measured = q
    _, color = FAMILY[bench]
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
    att_cells = "".join(
        f"<td>{holder(*meta[(p, qid)])}</td>" if (p, qid) in meta else "<td>–</td>"
        for p in pdks
    )
    rows.append(f'<tr class="att"><td class="op"></td><th>Netlist</th>{att_cells}</tr>')
    recs = {p: current_record(records, p, qid) for p in pdks}
    if any(recs.values()):
        metric, fmt = q[7]
        rec_cells = "".join(
            "<td>"
            + result(metric, fmt, bases[p][qid], zest.get(p, {}).get(qid), recs[p], holder(recs[p]["author"], f"sim/records/{p}/{qid}.sp"))
            + "</td>"
            if recs[p]
            else "<td>–</td>"
            for p in pdks
        )
        rows.append(f'<tr class="recrow"><td class="op"></td><th>Record<small>best verified circuit</small></th>{rec_cells}</tr>')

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
        badge = holder(*meta[(p, qid)], text="Baseline netlist") if (p, qid) in meta else ""
        cards.append(
            f'<div class="pdk" style="--p:{PDK_COLOR.get(p, "#64748b")}"><h4><i></i>{name}<small>{rest.rstrip(")")}</small>{badge}</h4>'
            f'<div class="mwrap"><table class="meas"><tr class="mh"><th></th><th>ngspice</th><th>Zest</th></tr>{mrows}</table></div>'
            f'<p class="gate"><b>Gates</b>{b.gate_text(gates, P[p])}</p>{record_html(recs[p], measured, p, qid, q[7], r_ng, r_ze)}</div>'
        )
    return f"""<article class="q" id="{qid.lower()}" style="--c:{color}">
  <div class="q-head">
    <span class="qid">{qid}</span><h3>{title}</h3>{sim_chips(an, b.ZEST_AN.get(qid, an), b.BOTH_AN.get(qid, an))}
    <p><b>Baseline</b>{dut}</p>
  </div>
  <div class="q-body">
    <div class="figs">
      <a class="pane" href="canvas/{folder}/answer.svg" target="_blank" rel="noopener" data-cap="{qid} testbench" title="Testbench: {tb}"><img src="canvas/{folder}/answer.svg" alt="Testbench: {tb}" loading="lazy"><span>Testbench</span></a>
      <a class="pane" href="canvas/{folder}/cell-DUT.svg" target="_blank" rel="noopener" data-cap="{qid} baseline circuit" title="Baseline: {dut}"><img src="canvas/{folder}/cell-DUT.svg" alt="Baseline: {dut}" loading="lazy"><span>Baseline circuit</span></a>
    </div>
    <div class="tblwrap"><table class="fac"><tr><td></td><th>Figure of merit</th>{hdr}</tr>{"".join(rows)}</table></div>
    {record_figure(qid, recs, pdks, P)}
    <div class="pdks">{"".join(cards)}</div>
  </div>
</article>"""


def render(b, bases, zest, meta, pdks, methods_html: str, open_html: str, records: dict) -> str:
    P = b.pdk_mod.PDKS
    n_q, n_p = len(b.QUESTIONS), len(pdks)
    n_ze = sum(q[0] in zest.get(p, {}) for q in b.QUESTIONS for p in pdks)

    n_rec = sum(bool(r) for p in pdks for r in records.get(p, {}).values())

    ov = []
    for q in b.QUESTIONS:
        qid, bench = q[0], q[2]
        metric, fmt = q[7]
        fam, color = FAMILY[bench]
        cells = []
        for p in pdks:
            rec = current_record(records, p, qid)
            link = holder(rec["author"], f"sim/records/{p}/{qid}.sp") if rec else holder(*meta[(p, qid)])
            cells.append(board_cell(metric, fmt, bases[p][qid], zest.get(p, {}).get(qid), rec, link))
        ov.append(
            f'<tr data-href="#{qid.lower()}" style="--c:{color}"><td><a class="qid" href="#{qid.lower()}">{qid}</a></td>'
            f'<td class="c">{fam}</td><td class="g">{b.GOAL[qid]}</td>{"".join(cells)}</tr>'
        )
    ov_hdr = "".join(f"<th>{P[p].short_label}</th>" for p in pdks)

    opens = "".join(
        f'<div class="oq"><span class="qid">{i}</span><h3>{t}</h3><p>{body}</p></div>'
        for i, t, body in re.findall(r'<li><b><span class="id">(Q\d+)</span>(.*?)</b><p>(.*?)</p></li>', open_html, re.S)
    )
    methods = "".join(
        f'<div class="method"><h3>{t.rstrip(".")}</h3><p>{body.strip()}</p></div>'
        for t, body in re.findall(r"<p[^>]*><strong>(.*?)</strong>(.*?)</p>", methods_html, re.S)
    )
    details = "".join(question(b, q, bases, zest, meta, pdks, records) for q in b.QUESTIONS)

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AMS Grand Challenges</title>
<link rel="icon" type="image/svg+xml" href="favicon.svg">
<meta name="description" content="Open-ended fundamental problems in analog and mixed-signal circuit design across three open PDKs (SKY130, IHP SG13G2, GF180MCU) on ngspice and Zest.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS}">
<style>
{CSS}</style>
</head>
<body data-sim="ngspice">
<header class="top"><div class="wrap">
  <a class="brand" href="#top">{LOGO}<span>AMS Grand Challenges</span></a>
  <nav><a href="#questions">Challenges</a><a href="#agreement">How it works</a><a href="#details">Details</a><a href="#open">Open questions</a><a href="#methods">Methods</a><a href="#citation">Citation</a></nav>
  <span class="grow"></span>
  {sim_switch()}
  {version_switch("modern", "./", "classic/")}
  <a class="icon-btn" href="{GITHUB}" target="_blank" rel="noopener" aria-label="ETH-EECIS/ams-grand-challenges on GitHub" title="ETH-EECIS/ams-grand-challenges on GitHub"><svg viewBox="0 0 16 16" width="20" height="20" aria-hidden="true"><path fill="currentColor" d="{GH_PATH}"/></svg></a>
</div></header>

<main id="top">
<section class="hero"><div class="wrap">
  <div>
  <h1>AMS Grand Challenges</h1>
  <p class="lede">Open-ended, fundamental problems in analog and mixed-signal (AMS) circuit design: the testbench is fixed, <strong>only the black box is designed</strong>.</p>
  <div class="stats">
    <div class="stat"><b>{n_q}</b><span>runnable challenges</span></div>
    <div class="stat"><b>{n_p}</b><span>open foundry PDKs</span></div>
    <div class="stat"><b class="hl">{n_rec} / {n_q * n_p}</b><span>baselines beaten</span></div>
    <div class="stat"><b>{n_ze} / {n_q * n_p}</b><span>checked on ngspice &amp; Zest</span></div>
  </div>
  </div>
</div></section>

<section class="blk" id="questions"><div class="wrap">
  <div class="sec-h"><h2>Runnable challenges</h2><p>Best verified figure of merit on each PDK. Every name links to its SPICE netlist.</p></div>
  <div class="key"><span>{CUP}<span><b>Record</b> beats the baseline; the name is its designer</span></span><span><span><b>Baseline</b> reference circuit, not beaten yet</span></span><span class="only-both"><span>Large figure: ngspice, <span class="z2">small figure: Zest</span></span></span></div>
  <div class="ov"><table><tr><th></th><th class="c">Circuit</th><th>Goal</th>{ov_hdr}</tr>{"".join(ov)}</table></div>
</div></section>

<section class="blk" id="agreement"><div class="wrap"><div class="duo">
  <div><div class="sec-h"><h2>How a challenge works</h2></div><div class="panel">
  <div class="how">
    <div class="step"><em>1</em><h3>The testbench is fixed</h3><p>Sources, loads, clocks and measurements are frozen. Your circuit plugs in as one <code>.subckt DUT</code> black box, built from legal open-PDK devices only.</p></div>
    <div class="step"><em>2</em><h3>One topology, three PDKs</h3><p>The same circuit must work on SKY130, IHP SG13G2 and GF180MCU. Only the sizing may change.</p></div>
    <div class="step"><em>3</em><h3>Push the physical figure of merit directly</h3><p>Circuits that pass every PVT, mismatch Monte Carlo and functional gate compete directly on the physical metric itself, with both <code>ngspice</code> and <code>Zest</code> shown as reference.</p></div>
    <div class="step"><em>4</em><h3>Every netlist records who built it</h3><p>Every verified circuit in the repository carries its author name (<code>baseline</code> for the initial reference designs, or the AI agent / human designer setting a new record) and links to its netlist.</p></div>
  </div>
  <pre class="sp-ex">* Challenge Q1 / Q2: folded-cascode OTA
* Author: baseline   <span class="cm">; or AI agent / human designer name</span>
.subckt DUT VSS INP INN OUT IB ... .ends DUT</pre>
  </div></div>
  {agreement(b, bases, zest, pdks)}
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
  <div class="sec-h"><h2>Citation</h2><p>Zhishuai Zhang, Oscar Toomey, Taekwang Jang · ETH Zurich</p></div>
  <div class="bib-box">
    <button type="button" class="copy-btn" data-copy-bib>Copy</button>
    <pre id="bibtex-src">@misc{{zhang2026ams,
  title  = {{AMS Grand Challenges}},
  author = {{Zhang, Zhishuai and Toomey, Oscar and Jang, Taekwang}},
  year   = {{2026}},
  url    = {{https://grand-challenges.chip-arena.com}}
}}</pre>
  </div>
</div></section>
</main>

<footer><div class="wrap"><span>AMS Grand Challenges · ETH Zurich · MIT License</span><span><a href="{GITHUB}" target="_blank" rel="noopener">GitHub</a> · <a href="classic/" data-keep-query="classic/">Classic version</a></span></div></footer>
<dialog class="lb"><header><b></b><button type="button" aria-label="Close">×</button></header><img alt=""></dialog>
{SCRIPT}
</body>
</html>
"""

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

# Clean overview objectives aligned with the exact reported metric & unit
OBJECTIVE = {
    "Q1": ("max", '<i>f</i><sub>u</sub> / <i>P</i>', ""),
    "Q1c": ("min", '<i>T</i><sub>settle</sub> · <i>E</i>', ""),
    "Q2": ("min", '<i>S</i><sub>in</sub> · <i>P</i>', ""),
    "Q2c": ("min", '<i>v</i><sub>n,rms</sub><sup>2</sup> · <i>E</i>', ""),
    "Q3": ("min", '<i>T</i><sub>delay</sub> · <i>E</i>', ""),
    "Q4": ("min", '<i>v</i><sub>n,rms</sub><sup>2</sup> · <i>E</i>', ""),
    "Q5": ("min", '10 log(<i>t</i><sub>rms</sub><sup>2</sup>·<i>P</i> / 1 mW)', ""),
    "Q6": ("min", "VCO FoM", ""),
    "Q7": ("min", '1/<i>f</i><sup>3</sup> FoM', "worst corner"),
    "Q8": ("min", 'Δ<i>f</i> / <i>T</i><sub>range</sub>', "worst corner"),
}

# Marks of record holders and baselines used by site/classic/index.html
HOLDER_CSS = """/* classic page record/baseline cells */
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
"""

CSS = """:root{
  --bg:#ffffff;
  --surface:#f8fafc;
  --surface-2:#f1f5f9;
  --line:#e2e8f0;
  --line-2:#cbd5e1;
  --ink:#0f172a;
  --ink-2:#475569;
  --ink-3:#64748b;
  --ink-4:#94a3b8;
  --ng:#215CAF;
  --ze:#8E6713;
  --accent:#215CAF;
  --deep:#08407E;
  --tint:#eef4fc;
  --tint-line:#c5d8f3;
  --gold-dot:#d4a017;
  --gold-ink:#855a00;
  --gold-bg:#fef7e0;
  --gold-bd:#e6c76d;
  --silver-dot:#94a3b8;
  --silver-ink:#475569;
  --silver-bg:#f1f5f9;
  --silver-bd:#cbd5e1;
  --bronze-dot:#b87333;
  --bronze-ink:#86481f;
  --bronze-bg:#fbf0e6;
  --bronze-bd:#dfb38f;
  --sans:"Inter",-apple-system,BlinkMacSystemFont,"Helvetica Neue",Arial,sans-serif;
  --math:"STIX Two Text","Times New Roman",serif;
  --code:"JetBrains Mono",ui-monospace,SFMono-Regular,Menlo,monospace;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:400 15px/1.55 var(--sans);-webkit-font-smoothing:antialiased;font-variant-numeric:tabular-nums;overflow-x:hidden}
a{color:inherit}
.wrap{max-width:90rem;margin:0 auto;padding:0 2rem}
.m{font-family:var(--math);font-size:1.08em;white-space:nowrap}
.m i,i{font-family:var(--math);font-style:italic}
sub,sup{font-size:.7em;line-height:0}
code{font-family:var(--code);font-size:.83em;background:var(--surface-2);border:1px solid var(--line);border-radius:4px;padding:.04em .32em;color:var(--ink)}

/* sticky top bar */
.top{position:sticky;top:0;z-index:30;background:rgba(255,255,255,.92);backdrop-filter:saturate(1.6) blur(12px);border-bottom:1px solid var(--line)}
.top .wrap{display:flex;align-items:center;gap:.5rem .8rem;height:3.6rem}
.brand{display:flex;align-items:center;gap:.55rem;font-weight:700;font-size:.94rem;letter-spacing:-.015em;text-decoration:none;white-space:nowrap;color:var(--ink)}
.brand svg{display:block;flex-shrink:0}
.top nav{display:flex;gap:.12rem;margin-left:.5rem}
.top nav a{padding:.34rem .62rem;border-radius:7px;text-decoration:none;color:var(--ink-2);font-weight:500;font-size:.84rem;white-space:nowrap;transition:background .14s,color .14s}
.top nav a:hover{background:var(--surface-2);color:var(--ink)}
.grow{flex:1}
.seg{display:inline-flex;padding:3px;background:var(--surface-2);border:1px solid var(--line);border-radius:9px;gap:2px}
.seg button,.seg a{appearance:none;border:0;background:transparent;color:var(--ink-2);font:600 .76rem/1 var(--sans);padding:.38rem .68rem;border-radius:6px;cursor:pointer;text-decoration:none;white-space:nowrap;transition:background .14s,color .14s,box-shadow .14s}
.seg button:hover,.seg a:hover{color:var(--ink)}
.seg [aria-pressed="true"],.seg [aria-current="page"]{background:#fff;color:var(--ink);box-shadow:0 1px 2px rgba(15,23,42,.1),0 0 0 1px rgba(15,23,42,.04)}
.seg button[data-set-sim="ngspice"][aria-pressed="true"]{color:var(--ng)}
.seg button[data-set-sim="zest"][aria-pressed="true"]{color:var(--ze)}
.icon-btn{display:inline-flex;align-items:center;justify-content:center;width:2.1rem;height:2.1rem;border-radius:8px;border:1px solid transparent;color:var(--ink-2);flex-shrink:0;transition:background .14s,color .14s,border-color .14s}
.icon-btn:hover{background:var(--surface-2);border-color:var(--line);color:var(--ink)}

/* hero */
.hero{padding:2.2rem 0 1.4rem}
.kicker{font:700 .72rem/1 var(--sans);letter-spacing:.09em;text-transform:uppercase;color:var(--accent);margin:0 0 .65rem}
h1{margin:0;font:800 clamp(2rem,3.6vw,2.95rem)/1.06 var(--sans);letter-spacing:-.032em;color:var(--ink)}
.lede{margin:.75rem 0 0;max-width:44rem;font-size:1.02rem;line-height:1.55;color:var(--ink-2)}
.lede strong{color:var(--ink);font-weight:600}
.stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));margin-top:1.4rem;border:1px solid var(--line);border-radius:10px;background:var(--surface);overflow:hidden}
.stat{padding:.85rem 1.2rem;border-left:1px solid var(--line)}
.stat:first-child{border-left:0}
.stat b{display:block;font:700 1.45rem/1.15 var(--sans);letter-spacing:-.025em;color:var(--ink)}
.stat>span{display:block;margin-top:.18rem;font-size:.82rem;color:var(--ink-3)}
.stat .hl{color:var(--accent)}

/* sections */
section.blk{padding:2rem 0 0}
.sec-h{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:.3rem 1.2rem;margin:0 0 .8rem}
.sec-h-l{display:flex;flex-wrap:wrap;align-items:baseline;gap:.2rem .9rem}
.sec-h h2{margin:0;font:700 1.32rem/1.2 var(--sans);letter-spacing:-.025em;color:var(--ink)}
.sec-h p{margin:0;color:var(--ink-2);font-size:.9rem}
.sim-pill{display:inline-flex;align-items:center;gap:.42rem;font:600 .76rem/1 var(--sans);padding:.32rem .68rem;border-radius:999px;background:var(--surface);border:1px solid var(--line);color:var(--ink-2);white-space:nowrap}
.sim-pill i{width:.46rem;height:.46rem;border-radius:50%;background:var(--ng);display:inline-block}
.sim-pill .p-ze{background:var(--ze)}
.panel{background:#fff;border:1px solid var(--line);border-radius:10px;padding:1.15rem 1.3rem}

/* rank badges — identical fixed width across Gold / Silver / Bronze / Baseline */
.rk{display:inline-flex;align-items:center;justify-content:center;gap:.24rem;width:2.72rem;height:1.22rem;border-radius:4px;font:700 .66rem/1 var(--sans);letter-spacing:.01em;flex-shrink:0;white-space:nowrap;user-select:none}
.rk.rk-sm{width:auto;height:1.05rem;padding:0 .34rem;font-size:.61rem;margin-right:.35rem;vertical-align:.04em}
.rk-1::before,.rk-2::before,.rk-3::before{content:"";width:5px;height:5px;border-radius:50%;flex-shrink:0}
.rk-1{background:var(--gold-bg);color:var(--gold-ink);border:1px solid var(--gold-bd)}
.rk-1::before{background:var(--gold-dot)}
.rk-2{background:var(--silver-bg);color:var(--silver-ink);border:1px solid var(--silver-bd)}
.rk-2::before{background:var(--silver-dot)}
.rk-3{background:var(--bronze-bg);color:var(--bronze-ink);border:1px solid var(--bronze-bd)}
.rk-3::before{background:var(--bronze-dot)}
.rk-b{background:var(--surface-2);color:var(--ink-2);border:1px solid var(--line-2);font-weight:600}

/* empty podium slots stay structured & legible without visual noise */
.pr.empty .rk-1{background:transparent;color:#a07c24;border:1px dashed #e2cb88;opacity:.72}
.pr.empty .rk-1::before{background:#d4a017;opacity:.55}
.pr.empty .rk-2{background:transparent;color:#7b8798;border:1px dashed #cfd8e4;opacity:.55}
.pr.empty .rk-2::before{background:#94a3b8;opacity:.5}
.pr.empty .rk-3{background:transparent;color:#a16e4a;border:1px dashed #dfbeaa;opacity:.55}
.pr.empty .rk-3::before{background:#b87333;opacity:.5}

/* legend bar above leaderboard */
.key{display:flex;flex-wrap:wrap;align-items:center;gap:.4rem 1.35rem;margin:0 0 .75rem;padding:.5rem .85rem;background:var(--surface);border:1px solid var(--line);border-radius:8px;font-size:.8rem;color:var(--ink-2)}
.key-item{display:inline-flex;align-items:center;gap:.42rem}
.key-sep{color:var(--line-2)}
.key .z-note{color:var(--ze);font-weight:600}

/* overview leaderboard table */
.ov{background:#fff;border:1px solid var(--line);border-radius:10px;overflow-x:auto}
table{border-collapse:collapse;width:100%}
.ov table{min-width:65rem}
.ov thead th{background:var(--surface);border-bottom:1px solid var(--line-2);padding:.66rem .82rem;text-align:left;font-size:.72rem;font-weight:700;letter-spacing:.04em;text-transform:uppercase;color:var(--ink-3);white-space:nowrap;vertical-align:bottom}
.ov thead th.pdk-col{border-left:1px solid var(--line);text-transform:none;letter-spacing:0;padding:.6rem .82rem}
.pdk-th{display:flex;align-items:center;gap:.44rem;font:700 .84rem/1.2 var(--sans);color:var(--ink)}
.pdk-th i{width:.52rem;height:.52rem;border-radius:50%;background:var(--p);flex-shrink:0}
.pdk-sub{display:block;margin-top:.12rem;padding-left:.96rem;font:500 .72rem/1.2 var(--sans);color:var(--ink-3)}
.ov tbody td{border-top:1px solid var(--line);padding:.58rem .82rem;vertical-align:middle}
.ov tbody tr:first-child td{border-top:0}
.ov tbody tr[data-href]{cursor:pointer;transition:background .12s}
.ov tbody tr[data-href]:hover{background:#f8fafd}

/* challenge & objective columns */
.ov td.col-ch{width:10.8rem;white-space:nowrap}
.ch-box{display:flex;align-items:center;gap:.55rem}
.qid{display:inline-flex;align-items:center;justify-content:center;min-width:2.45rem;height:1.6rem;padding:0 .44rem;border-radius:6px;background:var(--tint);border:1px solid var(--tint-line);color:var(--accent);font:800 .81rem/1 var(--sans);letter-spacing:-.01em;text-decoration:none;flex-shrink:0}
.ch-name{font:600 .86rem/1.25 var(--sans);color:var(--ink)}
.ov td.col-obj{width:12.4rem;white-space:nowrap}
.obj-main{display:flex;align-items:baseline;gap:.34rem;font:500 .86rem/1.3 var(--sans);color:var(--ink)}
.dir{display:inline-flex;align-items:center;justify-content:center;font:700 .67rem/1 var(--code);padding:.14rem .28rem;border-radius:4px;background:var(--surface-2);color:var(--ink-2);text-transform:lowercase}
.obj-meta{display:flex;flex-wrap:wrap;align-items:center;gap:.35rem;margin-top:.26rem}
.unit-pill{display:inline-block;font:500 .72rem/1.2 var(--sans);padding:.13rem .4rem;border-radius:4px;background:var(--surface);border:1px solid var(--line);color:var(--ink-2)}
.obj-note{font-size:.71rem;color:var(--ink-3)}

/* podium cell — 4 strictly aligned rows: 1st, 2nd, 3rd, divider, Base */
.ov td.col-pdk{border-left:1px solid #eef2f6;padding:.48rem .8rem;min-width:15.4rem;vertical-align:middle}
.podium{display:flex;flex-direction:column;gap:.15rem}
.pr{display:grid;grid-template-columns:2.72rem 4.05rem minmax(0,1fr);align-items:baseline;column-gap:.5rem;line-height:1.26}
.pr.empty{line-height:1.15}
.pr.rb{margin-top:.2rem;padding-top:.26rem;border-top:1px dashed var(--line)}
.pv{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.pv small{font-size:.7rem;font-weight:500;color:var(--ink-3);margin-left:.18rem}
.ph{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:.78rem;color:var(--ink-3)}
.ph a{text-decoration:none}
.ph a:hover{text-decoration:underline;text-underline-offset:2px}
.ph a.who{font-weight:600;color:var(--ink)}
.ph a.base{font-weight:500;color:var(--ink-3)}

/* value emphasis: champion pops on beaten rows; baseline pops cleanly on unbeaten rows */
.pr.r1.has .pv{font:700 .97rem/1.22 var(--sans);color:var(--accent);letter-spacing:-.01em}
.pr.r2.has .pv{font:600 .88rem/1.22 var(--sans);color:var(--ink)}
.pr.r3.has .pv{font:600 .86rem/1.22 var(--sans);color:var(--ink-2)}
.pr.empty .pv{font:400 .8rem/1.15 var(--sans);color:#cbd5e1}
.pr.empty .open-tag{font-size:.72rem;color:var(--ink-4);font-style:italic}
.podium.has-rec .pr.rb .pv{font:600 .83rem/1.22 var(--sans);color:var(--ink-3)}
.podium.has-rec .pr.rb .rk-b{background:var(--surface);border-color:var(--line);color:var(--ink-3)}
.podium.no-rec .pr.rb .pv{font:700 .94rem/1.22 var(--sans);color:var(--ink);letter-spacing:-.01em}
.podium.no-rec .pr.rb .ph a.base{font-weight:600;color:var(--ink-2)}

/* dual simulator value stacks */
.v-ng,.v-ze{display:block}
.podium .v-ze{color:var(--ze)}
body[data-sim="both"] .podium .v-ze{font-size:.75rem;font-weight:600;line-height:1.15;margin-top:.04rem}
body[data-sim="zest"] .podium .v-ze{color:inherit}

/* how it works & simulator agreement */
.duo{display:grid;grid-template-columns:minmax(0,.92fr) minmax(0,1.08fr);gap:1.1rem;align-items:stretch}
.duo>div{display:flex;flex-direction:column}
.duo .panel{flex:1}
.how{display:grid;gap:.9rem}
.step{display:grid;grid-template-columns:1.85rem minmax(0,1fr);gap:.12rem .75rem}
.step em{display:inline-flex;align-items:center;justify-content:center;width:1.85rem;height:1.85rem;border-radius:7px;background:var(--tint);border:1px solid var(--tint-line);color:var(--accent);font:700 .82rem/1 var(--sans);font-style:normal;grid-row:span 2}
.step h3{margin:0;font:700 .94rem/1.3 var(--sans);letter-spacing:-.01em;color:var(--ink)}
.step p{margin:0;color:var(--ink-2);font-size:.86rem;line-height:1.5}
.sp-ex{margin:1rem 0 0;padding:.72rem .9rem;background:var(--surface);border:1px solid var(--line);border-radius:8px;font:400 .76rem/1.5 var(--code);color:var(--ink);overflow-x:auto}
.sp-ex .cm{color:var(--ink-3)}

/* agreement dot plot */
.agree-big{display:flex;flex-wrap:wrap;align-items:baseline;gap:.2rem .65rem;margin:0 0 .7rem;padding-bottom:.6rem;border-bottom:1px solid var(--line)}
.agree-big b{font:800 1.45rem/1 var(--sans);letter-spacing:-.03em;color:var(--accent)}
.agree-big span{font-size:.86rem;color:var(--ink-2)}
.agree-row{display:grid;grid-template-columns:10.5rem minmax(0,1fr);align-items:center;gap:0 1rem;height:1.62rem}
.agree-row>span{font-size:.84rem;color:var(--ink-2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.agree-row>span b{color:var(--ink);font-weight:700;margin-right:.45rem}
.track{position:relative;height:100%;border-bottom:1px dashed var(--line)}
.track .band{position:absolute;top:0;bottom:-1px;background:rgba(33,92,175,.05)}
.track .zero{position:absolute;top:0;bottom:-1px;width:1.5px;background:var(--line-2)}
.track .pt{position:absolute;top:50%;width:10px;height:10px;margin:-5px 0 0 -5px;border-radius:50%;background:var(--c);border:2px solid #fff;box-shadow:0 0 0 1px color-mix(in srgb,var(--c) 55%,transparent);opacity:.94;transition:transform .15s}
.track .pt:hover{transform:scale(1.55);z-index:2}
.axis{height:1.65rem}
.axis .track{border:0}
.axis .tk{position:absolute;top:.35rem;transform:translateX(-50%);font-size:.73rem;color:var(--ink-3)}
.agree-foot{display:flex;flex-wrap:wrap;gap:.45rem 1.2rem;justify-content:space-between;margin-top:.7rem;padding-top:.55rem;border-top:1px solid var(--line);font-size:.79rem;color:var(--ink-3)}
.legend{display:inline-flex;flex-wrap:wrap;gap:.9rem;font-size:.8rem;color:var(--ink-2);font-weight:500}
.dot{display:inline-block;width:.48rem;height:.48rem;border-radius:50%;margin-right:.38rem;vertical-align:.06em;background:var(--ng)}
.dot.ze{background:var(--ze)}

/* detail cards */
.q{scroll-margin-top:4.6rem;background:#fff;border:1px solid var(--line);border-radius:10px;margin-top:1rem;overflow:hidden}
.q-head{display:flex;flex-wrap:wrap;align-items:center;gap:.35rem .8rem;padding:.85rem 1.25rem;background:var(--surface);border-bottom:1px solid var(--line)}
.q-head h3{margin:0;font:700 1.08rem/1.28 var(--sans);letter-spacing:-.02em;color:var(--ink)}
.q-head p{margin:.12rem 0 0;flex-basis:100%;color:var(--ink-2);font-size:.85rem}
.q-head p b{color:var(--ink);font-weight:600;margin-right:.4rem}
.chips{display:flex;flex-wrap:wrap;gap:.32rem;margin-left:auto}
.chip{font:500 .72rem/1 var(--code);padding:.32rem .52rem;border-radius:6px;background:#fff;border:1px solid var(--line);color:var(--ink-2);white-space:nowrap}
.q-body{display:grid;grid-template-columns:minmax(0,.82fr) minmax(0,1.18fr);gap:1.25rem;padding:1.1rem 1.25rem 1.2rem}

/* schematics */
.figs{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.65rem;align-content:start}
.pane{position:relative;display:block;aspect-ratio:3/2;background:#fff;border:1px solid var(--line);border-radius:8px;overflow:hidden;cursor:zoom-in;transition:border-color .15s,box-shadow .15s}
.pane:hover{border-color:var(--accent);box-shadow:0 8px 20px -14px rgba(33,92,175,.5)}
.pane img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;padding:1.65rem .45rem .45rem}
.pane span{position:absolute;top:.45rem;left:.55rem;font-size:.66rem;font-weight:700;letter-spacing:.05em;text-transform:uppercase;color:var(--ink-3);background:rgba(255,255,255,.9);padding:.1rem .32rem;border-radius:4px}

/* FoM breakdown + podium summary table inside detail card */
.tblwrap{overflow-x:auto}
.fac th,.fac td{text-align:left;padding:.34rem .7rem .34rem 0;border-top:1px solid var(--line);vertical-align:top;font-size:.83rem}
.fac td:nth-child(n+3),.fac th:nth-child(n+3){text-align:right;padding-right:0;padding-left:.75rem}
.fac thead th,.fac tr:first-child th,.fac tr:first-child td{border-top:0;font-size:.73rem;font-weight:700;color:var(--ink-3);white-space:nowrap;padding-top:0;padding-bottom:.42rem}
.fac td{white-space:nowrap;font-weight:500;color:var(--ink)}
.fac th{font-weight:500;color:var(--ink)}
.fac th small{display:block;font:400 .73rem/1.25 var(--sans);color:var(--ink-3);margin-top:.08rem}
.fac td.op{width:1.45rem;padding-right:.25rem;color:var(--ink-3);font-family:var(--math);font-size:1.05rem;text-align:center}
.fac tr.tot th,.fac tr.tot td{border-top:1px solid var(--line-2);font-weight:700;font-size:.87rem;padding-top:.44rem;padding-bottom:.44rem}
.fac tr.tot td.op{color:var(--accent)}
.fac tr.tot+tr.tot th,.fac tr.tot+tr.tot td{border-top:1px solid var(--line)}
.fac tr.pod-row th,.fac tr.pod-row td{vertical-align:middle;padding-top:.42rem;padding-bottom:.42rem}
.fac tr.pod-first th,.fac tr.pod-first td{border-top:1.5px solid var(--line-2);padding-top:.55rem}
.fac .pod-val{font:700 .88rem/1.25 var(--sans);color:var(--accent)}
.fac .pod-val.base-v{font-weight:600;color:var(--ink-2)}
.fac .pod-by{display:block;margin-top:.08rem;font-size:.74rem;font-weight:500}
.fac .pod-by a.who{font-weight:600;color:var(--ink);text-decoration:none}
.fac .pod-by a.base{color:var(--ink-3);text-decoration:none}
.fac .pod-by a:hover{text-decoration:underline;text-underline-offset:2px}
.fac .v-ze{color:var(--ze)}
body[data-sim="both"] .fac .v-ze{font-size:.75rem;margin-top:.05rem}
body[data-sim="zest"] .fac .v-ze{color:inherit}

/* record schematic viewer */
.rf{grid-column:1/-1;min-width:0;border:1px solid var(--line);border-radius:8px;overflow:hidden;background:#fff}
.rf>input{position:absolute;opacity:0;pointer-events:none}
.rf-h{display:flex;flex-wrap:wrap;align-items:center;gap:.45rem .85rem;padding:.6rem .95rem;background:var(--surface);border-bottom:1px solid var(--line)}
.rf-h h4{margin:0;font:700 .86rem/1.2 var(--sans);display:inline-flex;align-items:center;gap:.45rem;color:var(--ink)}
.rf-h small{color:var(--ink-3);font-size:.74rem;margin-left:auto}
.rf-h label{padding:.34rem .72rem;border-radius:6px;font:600 .76rem/1 var(--sans);color:var(--ink-2);cursor:pointer;transition:background .14s,color .14s}
.rf-p{display:none;padding:.75rem .95rem .9rem}
.rf-p .rf-meta{display:flex;flex-wrap:wrap;align-items:baseline;gap:.3rem .65rem;margin:0 0 .65rem;font-size:.83rem;color:var(--ink-2)}
.rf-p .rf-meta a.who{font-weight:600;color:var(--ink);text-decoration:none}
.rf-p .rf-meta a.who:hover{text-decoration:underline}
.rf-p .rf-meta .rf-date{color:var(--ink-3);font-size:.76rem}
.rf>input:nth-of-type(1):checked~.rf-p:nth-of-type(2){display:block}
.rf>input:nth-of-type(1):checked~.rf-h label:nth-of-type(1){background:#fff;color:var(--ink);box-shadow:0 1px 2px rgba(15,23,42,.12)}
.rf>input:nth-of-type(1):focus-visible~.rf-h label:nth-of-type(1){outline:2px solid var(--accent)}
.rf>input:nth-of-type(2):checked~.rf-p:nth-of-type(3){display:block}
.rf>input:nth-of-type(2):checked~.rf-h label:nth-of-type(2){background:#fff;color:var(--ink);box-shadow:0 1px 2px rgba(15,23,42,.12)}
.rf>input:nth-of-type(2):focus-visible~.rf-h label:nth-of-type(2){outline:2px solid var(--accent)}
.rf>input:nth-of-type(3):checked~.rf-p:nth-of-type(4){display:block}
.rf>input:nth-of-type(3):checked~.rf-h label:nth-of-type(3){background:#fff;color:var(--ink);box-shadow:0 1px 2px rgba(15,23,42,.12)}
.rf>input:nth-of-type(3):focus-visible~.rf-h label:nth-of-type(3){outline:2px solid var(--accent)}
.pane.wide{aspect-ratio:auto;overflow-x:auto;text-align:center;border-color:#edf1f6}
.pane.wide img{position:static;width:min(100%,calc(var(--w)*.92));height:auto;padding:.35rem 0}

/* 3-PDK unified comparison cards */
.pdks{grid-column:1/-1;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.85rem}
.pdk{min-width:0;background:var(--surface);border:1px solid var(--line);border-top:2.5px solid var(--p);border-radius:8px;padding:.75rem .9rem;display:flex;flex-direction:column}
.pdk-top{display:flex;align-items:baseline;justify-content:space-between;gap:.4rem;margin:0 0 .55rem;padding-bottom:.42rem;border-bottom:1px solid var(--line)}
.pdk-top h4{margin:0;font:700 .84rem/1.2 var(--sans);color:var(--ink);display:flex;align-items:baseline;gap:.4rem;flex-wrap:wrap}
.pdk-top h4 small{font-weight:500;font-size:.73rem;color:var(--ink-3)}
.pdk-top a.base{font-size:.73rem;font-weight:500;color:var(--ink-3);text-decoration:none;white-space:nowrap}
.pdk-top a.base:hover{color:var(--accent);text-decoration:underline}
.mwrap{overflow-x:auto}
.meas{width:100%}
.meas th,.meas td{padding:.2rem .45rem .2rem 0;font-size:.76rem;line-height:1.32;text-align:left;vertical-align:top;border-top:1px solid #edf1f6}
.meas tr:first-child th,.meas tr:first-child td{border-top:0}
.meas tr.m-hd th{font-size:.69rem;font-weight:700;letter-spacing:.02em;color:var(--ink-3);padding-top:0;padding-bottom:.3rem;border-bottom:1px solid var(--line);white-space:nowrap}
.meas tr.m-hd th:nth-child(n+2){text-align:right;padding-right:0;padding-left:.45rem}
.meas tr.m-hd th.col-rec{color:var(--accent)}
.meas tr.m-hd th.col-rec a{color:var(--accent);text-decoration:none}
.meas tr.m-hd th.col-rec a:hover{text-decoration:underline}
.meas tbody th{font-weight:500;color:var(--ink-2);white-space:nowrap}
.meas tbody td{text-align:right;font-weight:600;color:var(--ink);padding-right:0;padding-left:.45rem;white-space:nowrap}
.meas tbody td.wrap-cell{white-space:normal}
.meas tbody td.col-rec{color:var(--accent)}
.meas .v-ze{color:var(--ze);font-weight:600}
body[data-sim="both"] .meas .v-ze{font-size:.7rem;margin-top:.04rem}
body[data-sim="zest"] .meas .v-ze{color:inherit}
.gate{margin:.6rem 0 0;padding-top:.48rem;border-top:1px solid var(--line);font-size:.73rem;line-height:1.45;color:var(--ink-3)}
.gate b{color:var(--ink-2);font-weight:600;margin-right:.35rem}

/* open questions & methods */
.open{display:grid;grid-template-columns:repeat(auto-fill,minmax(17.5rem,1fr));gap:.75rem}
.oq{background:#fff;border:1px solid var(--line);border-radius:9px;padding:.9rem 1.05rem}
.oq h3{margin:.5rem 0 .28rem;font:700 .94rem/1.32 var(--sans);letter-spacing:-.01em;color:var(--ink)}
.oq p{margin:0;color:var(--ink-2);font-size:.84rem;line-height:1.5}
.method{display:grid;grid-template-columns:15.5rem minmax(0,1fr);gap:.45rem 2rem;padding:.9rem 0;border-top:1px solid var(--line)}
.method:first-child{border-top:0;padding-top:.15rem}
.method:last-child{padding-bottom:.15rem}
.method h3{margin:0;font:700 .98rem/1.35 var(--sans);letter-spacing:-.01em;color:var(--ink)}
.method p{margin:0;color:var(--ink-2);font-size:.86rem;line-height:1.6}
.method p strong{color:var(--ink);font-weight:600}

/* citation */
.bib-box{position:relative;max-width:46rem}
.bib-box pre{margin:0;padding:.85rem 4.8rem .85rem 1rem;background:var(--surface);border:1px solid var(--line);border-radius:10px;font:400 .78rem/1.52 var(--code);color:var(--ink);overflow-x:auto}
.copy-btn{position:absolute;top:.55rem;right:.55rem;appearance:none;border:1px solid var(--line);background:#fff;color:var(--ink-2);font:600 .73rem/1 var(--sans);padding:.36rem .65rem;border-radius:6px;cursor:pointer;transition:background .14s,border-color .14s,color .14s}
.copy-btn:hover{background:var(--tint);border-color:var(--tint-line);color:var(--accent)}

footer{margin-top:2.5rem;border-top:1px solid var(--line);padding:1.4rem 0 2.2rem;color:var(--ink-3);font-size:.84rem}
footer .wrap{display:flex;flex-wrap:wrap;gap:.5rem 1.5rem;justify-content:space-between}
footer a{color:var(--ink-2);text-decoration:none}
footer a:hover{color:var(--accent);text-decoration:underline}

/* simulator view visibility */
body[data-sim="both"] .only-ng,body[data-sim="both"] .only-ze{display:none}
body[data-sim="ngspice"] .v-ze,body[data-sim="ngspice"] .only-ze,body[data-sim="ngspice"] .only-both{display:none}
body[data-sim="zest"] .v-ng,body[data-sim="zest"] .only-ng,body[data-sim="zest"] .only-both{display:none}

/* lightbox */
dialog.lb{border:0;padding:0;border-radius:14px;width:min(96vw,1400px);height:min(90vh,900px);background:#fff;box-shadow:0 30px 90px rgba(15,23,42,.35)}
dialog.lb::backdrop{background:rgba(15,23,42,.48);backdrop-filter:blur(4px)}
dialog.lb img{width:100%;height:100%;object-fit:contain;padding:2.8rem 1.2rem 1.2rem}
dialog.lb header{position:absolute;inset:0 0 auto 0;display:flex;justify-content:space-between;align-items:center;padding:.65rem .8rem .65rem 1.2rem;font-weight:600;font-size:.9rem;border-bottom:1px solid var(--line);background:rgba(255,255,255,.95)}
dialog.lb button{appearance:none;border:0;background:var(--surface-2);width:2rem;height:2rem;border-radius:50%;cursor:pointer;font-size:1.1rem;line-height:1;color:var(--ink)}

.duo>div,.panel,.q,.q-body,.bib-box{min-width:0}
@media (max-width:1360px){.wrap{padding:0 1.35rem}.ov thead th,.ov tbody td{padding-left:.68rem;padding-right:.68rem}.ov td.col-pdk{padding-left:.7rem;padding-right:.7rem}.q-body{grid-template-columns:minmax(0,.72fr) minmax(0,1.28fr)}.figs{grid-template-columns:minmax(0,1fr)}}
@media (max-width:1120px){.top nav{display:none}.duo{grid-template-columns:minmax(0,1fr)}.q-body{grid-template-columns:minmax(0,1fr)}.figs{grid-template-columns:repeat(2,minmax(0,1fr))}.pdks{grid-template-columns:minmax(0,1fr)}}
@media (max-width:860px){.wrap{padding:0 1.1rem}.stats{grid-template-columns:repeat(2,minmax(0,1fr))}.stat:nth-child(3){border-left:0;border-top:1px solid var(--line)}.stat:nth-child(4){border-top:1px solid var(--line)}.method{grid-template-columns:minmax(0,1fr)}.rf-h small{margin-left:0;flex-basis:100%}.pane.wide img{width:calc(var(--w)*.82);max-width:none}.agree-row{grid-template-columns:9.4rem minmax(0,1fr)}}
@media (max-width:560px){.brand span,.top .seg[aria-label="Site version"]{display:none}.figs{grid-template-columns:minmax(0,1fr)}.agree-row>span em{display:none}.hero{padding:1.5rem 0 1rem}.stats{margin-top:1rem}.stat{padding:.7rem .85rem}.stat b{font-size:1.25rem}}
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

LOGO = '<svg viewBox="0 0 32 32" width="24" height="24" aria-hidden="true"><rect width="32" height="32" rx="6" fill="#215CAF"/><path d="M4.5 20.5h5l3.2-12 4.6 17 3.4-11 2 6h4.8" fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'

CUP = '<svg viewBox="0 0 16 16" width="13" height="13" aria-hidden="true"><path fill="currentColor" d="M4 1h8v1.6h2.6v1.9A3.4 3.4 0 0 1 11.500 7.900 4 4 0 0 1 8.900 9.900V12h2.300v2H4.800v-2h2.300V9.900a4 4 0 0 1-2.600-2A3.400 3.400 0 0 1 1.400 4.500V2.600H4Zm0 3.100H2.900v.4c0 .8.400 1.400 1.100 1.700Zm8 0v2.100c.700-.300 1.100-.900 1.100-1.700v-.4Z"/></svg>'

SIZE_NOTE = "Transistors: W/L of one finger in µm, nf fingers, m devices in parallel. Resistors W/L, ×n in series; capacitors W×L."


def dual(ng: str, ze: str) -> str:
    return f'<span class="v-ng">{ng}</span><span class="v-ze">{ze}</span>'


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


def holder(author: str, rel_path: str, text: str | None = None, *, icon: bool = True) -> str:
    """Link to a netlist: the name of a record holder, or a quiet `Baseline`."""
    base = author.strip().lower() == "baseline"
    label = text or ("Baseline" if base else author)
    title = html_mod.escape(f"SPICE netlist by {author} ({rel_path})")
    mark = CUP if (icon and not base) else ""
    return (
        f'<a class="{"base" if base else "who"}" href="{GITHUB_BLOB}/{rel_path}" target="_blank" rel="noopener" '
        f'title="{title}">{mark}{html_mod.escape(label)}</a>'
    )


def number(text: str) -> str:
    """Split `2.50 MHz/µW` into a large figure and a small unit (used by classic page)."""
    n, _, unit = text.partition(" ")
    return f"{n} <small>{unit}</small>" if unit else n


def result(metric, fmt, base, base_ze, rec, link) -> str:
    """Classic page cell renderer, preserved for site/classic/index.html."""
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
    """Classic overview table cell."""
    return f'<td class="cell">{result(metric, fmt, base, base_ze, rec, link)}</td>'


def current_record(records, p, qid):
    """Current record of a question on a PDK, or None while the baseline is still the best."""
    r = records.get(p, {}).get(qid)
    return r[-1] if r else None


def podium_entries(records, p: str, qid: str) -> list[dict]:
    """Top 3 verified records on (p, qid), ordered Gold (1st), Silver (2nd), Bronze (3rd)."""
    entries = records.get(p, {}).get(qid) or []
    return list(reversed(entries))[:3]


def record_rel_path(p: str, qid: str, rec: dict, rank_idx: int) -> str:
    """Repo-relative path to a podium entry's SPICE netlist."""
    if rank_idx == 0:
        return f"sim/records/{p}/{qid}.sp"
    dut = (rec.get("metrics") or {}).get("dut", "")
    if dut:
        cand = dut if dut.startswith("sim/") else f"sim/{dut}"
        if (Path(__file__).resolve().parents[1] / cand).is_file():
            return cand
    return f"sim/out/{p}/records.json"


def _split_val_unit(text: str) -> tuple[str, str]:
    if not text or text == "–":
        return "–", ""
    val, _, unit = text.partition(" ")
    return val, unit


def _row_shared_unit(qid: str, metric: str, fmt, pdks, bases, zest, records) -> str:
    """Return the common unit across all 3 PDKs (baselines + podiums) if uniform, else ''."""
    units: set[str] = set()
    for p in pdks:
        for src in (bases[p].get(qid), zest.get(p, {}).get(qid)):
            if src and metric in src:
                _, u = _split_val_unit(fmt(src[metric]))
                if u:
                    units.add(u)
        for rec in podium_entries(records, p, qid):
            for src in (rec.get("metrics"), rec.get("zest")):
                if src and metric in src:
                    _, u = _split_val_unit(fmt(src[metric]))
                    if u:
                        units.add(u)
    return next(iter(units)) if len(units) == 1 else ""


def _fmt_cell_val(formatted: str, row_unit: str) -> str:
    val, unit = _split_val_unit(formatted)
    if not unit or unit == row_unit:
        return val
    return f"{val}<small>{unit}</small>"


def podium_cell(qid: str, p: str, metric: str, fmt, row_unit: str, base: dict, base_ze: dict | None, entries: list[dict], base_meta: tuple[str, str]) -> str:
    """Render one PDK cell with strictly aligned 1st / 2nd / 3rd + Baseline rows."""
    ranks = (
        ("r1", "rk-1", "1st", "1st place (Gold)"),
        ("r2", "rk-2", "2nd", "2nd place (Silver)"),
        ("r3", "rk-3", "3rd", "3rd place (Bronze)"),
    )
    rows = []
    for idx, (rcls, kcls, label, title) in enumerate(ranks):
        if idx < len(entries):
            rec = entries[idx]
            ng_s = _fmt_cell_val(fmt(rec["metrics"][metric]), row_unit)
            ze_m = rec.get("zest")
            ze_s = _fmt_cell_val(fmt(ze_m[metric]), row_unit) if ze_m else "–"
            rel = record_rel_path(p, qid, rec, idx)
            who_link = holder(rec["author"], rel, icon=False)
            rows.append(
                f'<div class="pr {rcls} has">'
                f'<span class="rk {kcls}" title="{title}">{label}</span>'
                f'<span class="pv">{dual(ng_s, ze_s)}</span>'
                f'<span class="ph">{who_link}</span></div>'
            )
        else:
            open_hint = '<span class="open-tag">Open</span>' if (idx == 0 and not entries) else ""
            rows.append(
                f'<div class="pr {rcls} empty">'
                f'<span class="rk {kcls}" title="{title} — open">{label}</span>'
                f'<span class="pv">—</span>'
                f'<span class="ph">{open_hint}</span></div>'
            )

    b_ng = _fmt_cell_val(fmt(base[metric]), row_unit)
    b_ze = _fmt_cell_val(fmt(base_ze[metric]), row_unit) if base_ze else "–"
    base_link = holder(*base_meta, icon=False)
    rows.append(
        f'<div class="pr rb">'
        f'<span class="rk rk-b" title="Reference baseline">Base</span>'
        f'<span class="pv">{dual(b_ng, b_ze)}</span>'
        f'<span class="ph">{base_link}</span></div>'
    )
    state = "has-rec" if entries else "no-rec"
    return f'<td class="col-pdk"><div class="podium {state}">{"".join(rows)}</div></td>'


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
  <div class="sec-h"><div class="sec-h-l"><h2>Two simulators, one answer</h2><p>ngspice LPTV vs Zest native PSS + PNoise.</p></div></div>
  <div class="panel">
    <div class="agree-big"><b>{within} / {len(deltas)}</b><span>reference baselines agree within ~1 dB</span></div>
    {"".join(out)}
    <div class="agree-row axis"><span></span><div class="track">{ticks}</div></div>
    <div class="agree-foot"><span>Zest − ngspice, headline FoM in dB (10 log<sub>10</sub> ratio for linear metrics)</span><span class="legend">{legend}</span></div>
  </div>
</div>"""


def drawing(p, qid):
    """Path below site/ and width of a record's drawing, whose sizes come from its netlist (record_drawing.py)."""
    path = f"canvas/records/{p}/{qid}.svg"
    head = (Path(__file__).parent / path).read_text()[:400]
    return path, round(float(re.search(r'viewBox="\S+ \S+ (\S+)', head)[1]))


def record_figure(qid, recs, pdks, P) -> str:
    """The 1st-place record circuits of a question, drawn with every device size; one tab per PDK."""
    have = [p for p in pdks if recs[p]]
    if not have:
        return ""
    ids = {p: f"rf-{qid.lower()}-{p}" for p in have}
    inputs = "".join(
        f'<input type="radio" name="rf-{qid.lower()}" id="{ids[p]}"{" checked" if i == 0 else ""}>'
        for i, p in enumerate(have)
    )
    tabs = "".join(f'<label for="{ids[p]}">{P[p].short_label}</label>' for p in have)
    panels = []
    for p in have:
        path, w = drawing(p, qid)
        name = html_mod.escape(f"{qid} 1st-place record circuit, {P[p].short_label}")
        panels.append(
            f'<div class="rf-p"><p class="rf-meta"><span class="rk rk-1">1st</span>'
            f'{holder(recs[p]["author"], f"sim/records/{p}/{qid}.sp", icon=False)}'
            f'<span>{html_mod.escape(recs[p]["topology"])}</span>'
            f'<span class="rf-date">({recs[p]["date"]})</span></p>'
            f'<a class="pane wide" href="{path}" target="_blank" rel="noopener" data-cap="{name}. {SIZE_NOTE}">'
            f'<img src="{path}" alt="{name}, with device sizes" style="--w:{w}px" loading="lazy"></a></div>'
        )
    return (
        f'<div class="rf">{inputs}<div class="rf-h"><h4>Record circuit</h4>'
        f'<div class="seg">{tabs}</div><small>{SIZE_NOTE}</small></div>'
        f'{"".join(panels)}</div>'
    )


def _meas_cell(fn, ng_src: dict | None, ze_src: dict | None, extra_cls: str = "") -> str:
    ng_s = fn(ng_src) if ng_src is not None else "–"
    ze_s = fn(ze_src) if ze_src is not None else "–"
    wrap = " wrap-cell" if len(ng_s) > 18 else ""
    cls = f"{extra_cls}{wrap}".strip()
    attr = f' class="{cls}"' if cls else ""
    return f"<td{attr}>{dual(ng_s, ze_s)}</td>"


def question(b, q, bases, zest, meta, pdks, records) -> str:
    qid, title, bench, folder, tb, dut, an, headline, measured = q
    metric, fmt = headline
    _, color = FAMILY[bench]
    P = b.pdk_mod.PDKS
    hdr = "".join(f"<th>{P[p].short_label}</th>" for p in pdks)

    # Factor-by-factor baseline breakdown (attach Baseline netlist link directly to the headline total row)
    factors = b.FACTORS[qid]
    last_tot = max((i for i, (_, op, _, _) in enumerate(factors) if op == "="), default=len(factors) - 1)
    rows = []
    for i, (sym, op, desc, fn) in enumerate(factors):
        is_headline_base = i == last_tot
        cells = []
        for p in pdks:
            val_html = dual(
                fn(bases[p][qid]) if qid in bases[p] else "–",
                fn(zest[p][qid]) if qid in zest.get(p, {}) else "–",
            )
            if is_headline_base and (p, qid) in meta:
                cells.append(f'<td><div>{val_html}</div><span class="pod-by">{holder(*meta[(p, qid)], icon=False)}</span></td>')
            else:
                cells.append(f"<td>{val_html}</td>")
        if is_headline_base:
            sub = f'<small><span class="rk rk-b rk-sm">Base</span>{desc or "reference baseline"}</small>'
        else:
            sub = f"<small>{desc}</small>" if desc else ""
        rows.append(
            f'<tr{" class=\"tot\"" if op == "=" else ""}><td class="op">{op}</td>'
            f'<th><span class="m">{sym}</span>{sub}</th>{"".join(cells)}</tr>'
        )

    # Podium summary rows (1st / 2nd / 3rd if occupied)
    podiums = {p: podium_entries(records, p, qid) for p in pdks}
    recs = {p: (podiums[p][0] if podiums[p] else None) for p in pdks}
    max_rank = max((len(v) for v in podiums.values()), default=0)
    rank_meta = (
        ("rk-1", "1st", "Gold"),
        ("rk-2", "2nd", "Silver"),
        ("rk-3", "3rd", "Bronze"),
    )
    for idx in range(max_rank):
        kcls, rlbl, medal = rank_meta[idx]
        rcells = []
        for p in pdks:
            if idx < len(podiums[p]):
                rec = podiums[p][idx]
                ng_s = fmt(rec["metrics"][metric])
                ze_s = fmt(rec["zest"][metric]) if rec.get("zest") else "–"
                rel = record_rel_path(p, qid, rec, idx)
                rcells.append(
                    f'<td><div class="pod-val">{dual(ng_s, ze_s)}</div>'
                    f'<span class="pod-by">{holder(rec["author"], rel, icon=False)}</span></td>'
                )
            else:
                rcells.append("<td>—</td>")
        first_cls = " pod-first" if idx == 0 else ""
        rows.append(
            f'<tr class="pod-row{first_cls}"><td class="op"></td>'
            f'<th><span class="rk {kcls}">{rlbl}</span><small>{medal} record</small></th>'
            f'{"".join(rcells)}</tr>'
        )

    # 3-PDK unified measurement & gate cards (Baseline vs 1st side-by-side when beaten)
    cards = []
    for p in pdks:
        if qid not in bases[p]:
            continue
        r_ng, r_ze = bases[p][qid], zest.get(p, {}).get(qid)
        rec = recs[p]
        gates = b.score_mod.questions_for_pdk(p)[qid]["gates"]
        name, _, rest = P[p].label.partition(" (")
        badge = holder(*meta[(p, qid)], text="Baseline netlist", icon=False) if (p, qid) in meta else ""
        if rec:
            rec_url = f"{GITHUB_BLOB}/sim/records/{p}/{qid}.sp"
            rec_title = html_mod.escape(f"1st place by {rec['author']} (sim/records/{p}/{qid}.sp)")
            m_head = (
                f'<tr class="m-hd"><th>Metric</th><th>Baseline</th>'
                f'<th class="col-rec"><a href="{rec_url}" target="_blank" rel="noopener" title="{rec_title}">1st · {html_mod.escape(rec["author"])}</a></th></tr>'
            )
            mrows = "".join(
                f'<tr><th>{lab}</th>'
                f'{_meas_cell(fn, r_ng, r_ze)}'
                f'{_meas_cell(fn, rec["metrics"], rec.get("zest"), "col-rec")}</tr>'
                for lab, fn in measured
            )
        else:
            m_head = '<tr class="m-hd"><th>Metric</th><th>Baseline</th></tr>'
            mrows = "".join(
                f'<tr><th>{lab}</th>{_meas_cell(fn, r_ng, r_ze)}</tr>'
                for lab, fn in measured
            )
        cards.append(
            f'<div class="pdk" style="--p:{PDK_COLOR.get(p, "#64748b")}">'
            f'<div class="pdk-top"><h4>{name}<small>{rest.rstrip(")")}</small></h4>{badge}</div>'
            f'<div class="mwrap"><table class="meas"><thead>{m_head}</thead><tbody>{mrows}</tbody></table></div>'
            f'<p class="gate"><b>Gates</b>{b.gate_text(gates, P[p])}</p></div>'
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
        fam, _ = FAMILY[bench]
        row_unit = _row_shared_unit(qid, metric, fmt, pdks, bases, zest, records)
        direction, expr, note = OBJECTIVE[qid]
        meta_bits = []
        if row_unit:
            meta_bits.append(f'<span class="unit-pill">{row_unit}</span>')
        if note:
            meta_bits.append(f'<span class="obj-note">{note}</span>')
        cells = [
            podium_cell(
                qid,
                p,
                metric,
                fmt,
                row_unit,
                bases[p][qid],
                zest.get(p, {}).get(qid),
                podium_entries(records, p, qid),
                meta[(p, qid)],
            )
            for p in pdks
        ]
        ov.append(
            f'<tr data-href="#{qid.lower()}">'
            f'<td class="col-ch"><div class="ch-box"><a class="qid" href="#{qid.lower()}">{qid}</a><span class="ch-name">{fam}</span></div></td>'
            f'<td class="col-obj"><div class="obj-main"><span class="dir">{direction}</span><span class="m">{expr}</span></div>'
            f'<div class="obj-meta">{"".join(meta_bits)}</div></td>'
            f'{"".join(cells)}</tr>'
        )

    pdk_hdrs = []
    for p in pdks:
        spec = P[p]
        name = spec.short_label.split(" · ")[0]
        pdk_hdrs.append(
            f'<th class="pdk-col" style="--p:{PDK_COLOR[p]}">'
            f'<span class="pdk-th"><i></i>{name}</span>'
            f'<span class="pdk-sub">{spec.node_desc}</span></th>'
        )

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
  <nav><a href="#questions">Leaderboard</a><a href="#agreement">How it works</a><a href="#details">Details</a><a href="#open">Open questions</a><a href="#methods">Methods</a><a href="#citation">Citation</a></nav>
  <span class="grow"></span>
  {sim_switch()}
  {version_switch("modern", "./", "classic/")}
  <a class="icon-btn" href="{GITHUB}" target="_blank" rel="noopener" aria-label="ETH-EECIS/ams-grand-challenges on GitHub" title="ETH-EECIS/ams-grand-challenges on GitHub"><svg viewBox="0 0 16 16" width="19" height="19" aria-hidden="true"><path fill="currentColor" d="{GH_PATH}"/></svg></a>
</div></header>

<main id="top">
<section class="hero"><div class="wrap">
  <p class="kicker">ETH Zurich · Open-PDK Circuit Benchmark</p>
  <h1>AMS Grand Challenges</h1>
  <p class="lede">Open-ended, fundamental problems in analog and mixed-signal (AMS) circuit design: the testbench is fixed, <strong>only the black box is designed</strong>.</p>
  <div class="stats">
    <div class="stat"><b>{n_q}</b><span>runnable challenges</span></div>
    <div class="stat"><b>{n_p}</b><span>open foundry PDKs</span></div>
    <div class="stat"><b class="hl">{n_rec} / {n_q * n_p}</b><span>baselines beaten</span></div>
    <div class="stat"><b>{n_ze} / {n_q * n_p}</b><span>checked on ngspice &amp; Zest</span></div>
  </div>
</div></section>

<section class="blk" id="questions"><div class="wrap">
  <div class="sec-h">
    <div class="sec-h-l"><h2>Runnable challenges</h2><p>Top-3 podium and reference baseline per PDK. Every name links to its SPICE netlist.</p></div>
    <span class="sim-pill only-ng"><i></i>Simulator: ngspice</span>
    <span class="sim-pill only-ze"><i class="p-ze"></i>Simulator: Zest</span>
    <span class="sim-pill only-both"><i></i>ngspice &amp; <i class="p-ze"></i>Zest</span>
  </div>
  <div class="key">
    <span class="key-item"><span class="rk rk-1">1st</span><span class="rk rk-2">2nd</span><span class="rk rk-3">3rd</span><span>Gold / Silver / Bronze verified records</span></span>
    <span class="key-sep" aria-hidden="true">·</span>
    <span class="key-item"><span class="rk rk-b">Base</span><span>Reference baseline netlist</span></span>
    <span class="key-sep only-both" aria-hidden="true">·</span>
    <span class="key-item only-both"><span>Top figure: ngspice, <span class="z-note">bottom figure: Zest</span></span></span>
  </div>
  <div class="ov"><table>
    <thead><tr><th>Challenge</th><th>Objective &amp; Unit</th>{"".join(pdk_hdrs)}</tr></thead>
    <tbody>{"".join(ov)}</tbody>
  </table></div>
</div></section>

<section class="blk" id="agreement"><div class="wrap"><div class="duo">
  <div><div class="sec-h"><div class="sec-h-l"><h2>How a challenge works</h2></div></div><div class="panel">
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
  <div class="sec-h"><div class="sec-h-l"><h2>Challenges in detail</h2><p>Testbench, baseline and record schematics, FoM breakdown, side-by-side measurements and gates.</p></div></div>
  {details}
</div></section>

<section class="blk" id="open"><div class="wrap">
  <div class="sec-h"><div class="sec-h-l"><h2>Open questions</h2><p>Fundamental architectural and theoretical problems, not yet runnable.</p></div></div>
  <div class="open">{opens}</div>
</div></section>

<section class="blk" id="methods"><div class="wrap">
  <div class="sec-h"><div class="sec-h-l"><h2>Methods and rules</h2></div></div>
  <div class="panel">{methods}</div>
</div></section>

<section class="blk" id="citation"><div class="wrap">
  <div class="sec-h"><div class="sec-h-l"><h2>Citation</h2><p>Zhishuai Zhang, Oscar Toomey, Taekwang Jang · ETH Zurich</p></div></div>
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

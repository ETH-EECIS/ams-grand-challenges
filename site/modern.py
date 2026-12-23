"""Modern front page for the AMS Grand Challenges site.

Rendered by site/build_page.py from the measured open-PDK baselines (ngspice) and netlist attributions:

    python3 site/build_page.py   # writes site/index.html (this design) and site/classic/index.html
"""

from __future__ import annotations

import html as html_mod
import math
import re
from pathlib import Path

GITHUB = "https://github.com/ETH-EECIS/ams-grand-challenges"
GITHUB_BLOB = f"{GITHUB}/blob/main"
SUBMIT_ISSUE = f"{GITHUB}/issues/new?template=submit-circuit.yml"
SUBMIT_GUIDE = f"{GITHUB_BLOB}/CONTRIBUTING.md"
FONTS = "https://fonts.googleapis.com/css2?family=Barlow:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&family=STIX+Two+Text:ital@0;1&display=swap"
GH_PATH = "M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27s1.36.09 2 .27c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z"

# ETH Zurich corporate colours
ETH_BLUE, ETH_BRONZE, ETH_RED, ETH_GREY = "#215CAF", "#8E6713", "#B7352D", "#6F6F6F"

# Plain name of each challenge: the circuit and what is pushed
NAME = {
    "Q1": "Amplifier speed",
    "Q1c": "Clocked amplifier speed",
    "Q2": "Amplifier noise",
    "Q2c": "Clocked amplifier noise",
    "Q3": "Comparator speed",
    "Q4": "Comparator noise",
    "Q5": "Phase detector jitter",
    "Q6": "VCO phase noise",
    "Q7": "VCO flicker noise",
    "Q8": "Oscillator temperature drift",
}
# Measurements that only repeat a factor of the figure of merit shown above them
REPEATED = {
    "Q1": (0, 2),
    "Q1c": (0, 1),
    "Q2": (1,),
    "Q2c": (1,),
    "Q3": (0, 1),
    "Q4": (1,),
    "Q5": (1,),
    "Q6": (2,),
    "Q8": (0,),
}
PDK_COLOR = {"sky130": ETH_BLUE, "ihp_sg13g2": ETH_RED, "gf180": ETH_GREY}

# Model-family brand colours (readable on #ffffff pure white background)
MODEL_BRANDS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("claude", "anthropic", "opus", "sonnet", "haiku"), "#C15F3C"),  # Anthropic terracotta
    (("gemini", "google", "deepmind"), "#1A73E8"),                     # Google Gemini blue
    (("gpt", "openai", "codex", "o1", "o3", "o4"), "#0F766E"),         # OpenAI teal
    (("deepseek",), "#3B56E0"),                                        # DeepSeek cobalt
    (("qwen", "alibaba"), "#615CED"),                                  # Qwen violet
    (("llama", "meta"), "#0668E1"),                                    # Meta blue
    (("mistral", "codestral"), "#D9531E"),                             # Mistral orange
    (("grok", "xai"), "#111827"),                                      # xAI obsidian
    (("kimi", "moonshot"), "#2563EB"),                                 # Moonshot blue
)


def brand_color(author: str) -> str:
    """Return a model family's brand hex colour for an author name, or '' for default ink."""
    low = author.strip().lower()
    if not low or low == "baseline":
        return ""
    tokens = set(re.findall(r"[a-z0-9]+", low))
    for keys, color in MODEL_BRANDS:
        if any(k in tokens or (len(k) >= 4 and k in low) for k in keys):
            return color
    return ""

# Clean single-line objectives aligned with the exact reported metric & unit
OBJECTIVE = {
    "Q1": 'max <span class="m"><i>f</i><sub>u</sub>/<i>P</i></span>',
    "Q1c": 'min <span class="m"><i>T</i><sub>settle</sub>·<i>E</i></span>',
    "Q2": 'min <span class="m"><i>S</i><sub>in</sub>·<i>P</i></span>',
    "Q2c": 'min <span class="m"><i>v</i><sub>n,rms</sub><sup>2</sup>·<i>E</i></span>',
    "Q3": 'min <span class="m"><i>T</i><sub>delay</sub>·<i>E</i></span>',
    "Q4": 'min <span class="m"><i>v</i><sub>n,rms</sub><sup>2</sup>·<i>E</i></span>',
    "Q5": 'min <span class="m">10 log(<i>t</i><sub>rms</sub><sup>2</sup>·<i>P</i>/1 mW)</span>',
    "Q6": "min VCO FoM",
    "Q7": "min 1/<i>f</i><sup>3</sup> FoM (worst)",
    "Q8": 'min <span class="m">Δ<i>f</i>/<i>T</i><sub>range</sub></span> (worst)',
}

# Marks of record holders and baselines, shared with site/classic/index.html
HOLDER_CSS = """/* classic page record/baseline cells */
.ov td.cell{padding:.5rem .9rem .5rem 1rem;min-width:13.2rem}
.cv{display:flex;flex-direction:column;align-items:flex-start;gap:.12rem}
.num{font:700 1.08rem/1.25 var(--sans);letter-spacing:-.01em;color:var(--ink-2);white-space:nowrap}
.num small{font-size:.76rem;font-weight:500;letter-spacing:0;color:var(--ink-3)}
.rec .num{color:var(--accent)}
.was{font:500 .8rem/1.2 var(--sans);color:var(--ink-3);white-space:nowrap}
.cs{display:flex;align-items:baseline;gap:.6rem;margin-top:.08rem;font:500 .8rem/1.35 var(--sans);color:var(--ink-3)}
.z2{color:var(--ze)}
.cs a.who,a.who{white-space:nowrap;font-weight:600;color:var(--brand,var(--ink));text-decoration:none}
.who svg{margin-right:.3rem;vertical-align:-.12em;color:var(--brand,var(--accent))}
.cs a.base,a.base{color:var(--ink-3);font-weight:500;text-decoration:none}
a.who:hover,a.base:hover{text-decoration:underline;text-underline-offset:2px}
[data-sim="both"] .n-ze,[data-sim="ngspice"] .n-ze,[data-sim="ngspice"] .z2,[data-sim="zest"] .n-ng,[data-sim="zest"] .z2{display:none}
"""

CSS = """:root{
  color-scheme:light;
  --ink:#0b0d10;
  --ink-2:#434a54;
  --ink-3:#69717c;
  --line:#dfe2e6;
  --wash:#f5f6f7;
  --accent:#215CAF;
  --deep:#08407E;
  --gold:#b98500;
  --silver:#7b8592;
  --bronze:#a85d2c;
  --sans:"Barlow","DIN Next","DIN Alternate",Arial,sans-serif;
  --math:"STIX Two Text","Times New Roman",serif;
  --code:"JetBrains Mono",ui-monospace,SFMono-Regular,Menlo,monospace;
}
*{box-sizing:border-box;min-width:0}
html{scroll-behavior:smooth}
body{margin:0;background:#fff;color:var(--ink);font:400 17px/1.5 var(--sans);-webkit-font-smoothing:antialiased;font-variant-numeric:tabular-nums lining-nums;word-spacing:.05em;overflow-x:clip}
a{color:inherit;text-decoration:none}
a:hover{text-decoration:underline;text-underline-offset:3px}
:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
.wrap{max-width:82rem;margin:0 auto;padding:0 2rem}
.m{font-family:var(--math);white-space:nowrap;padding-left:.14em}
.m i,i{font-family:var(--math);font-style:italic}
sub,sup{font-size:.7em;line-height:0}
code{font-family:var(--code);font-size:.84em}
h1,h2,h3,p{margin:0}
h2{font-size:1.9rem;line-height:1.1;font-weight:700;letter-spacing:-.01em}
h3{font-size:1.13rem;line-height:1.3;font-weight:600}
table{border-collapse:collapse;width:100%}
th{font-weight:500;text-align:left}
.link{color:var(--accent);font-weight:500}

/* header */
.top .wrap{display:flex;align-items:center;gap:1.8rem;height:4rem}
.brand{display:flex;align-items:center;gap:.6rem;font-weight:700;white-space:nowrap}
.brand:hover{text-decoration:none}
.brand svg{display:block;flex:none}
.top nav{display:flex;gap:1.5rem;margin-left:auto}
.top nav a{color:var(--ink-2);font-weight:500;white-space:nowrap}
.top nav a:hover{color:var(--ink)}
.gh{display:inline-flex;color:var(--ink)}
.btn{display:inline-flex;align-items:center;min-height:2.75rem;padding:0 1.15rem;background:var(--accent);color:#fff;font-weight:600;white-space:nowrap}
.btn:hover{background:var(--deep);text-decoration:none}

/* opening: what this is and how to take part, then straight to the leaderboard */
.hero .wrap{padding-top:1.5rem;padding-bottom:2.75rem}
/* from tablets up nothing above the drawings may change height with the window width: no vw sizes, no wrapping rows, line heights in rem */
h1{font-size:3.5rem;line-height:1;font-weight:700;letter-spacing:-.02em}
.lede{margin-top:1.1rem;font-size:1.25rem;line-height:1.45;color:var(--ink-2);max-width:36em}
.lede strong{color:var(--ink);font-weight:600}

/* sections */
.blk{padding-bottom:4.5rem}
.blk>.wrap>.hd{display:flex;align-items:flex-end;justify-content:space-between;gap:.75rem 2rem;border-top:3px solid var(--ink);padding-top:1.1rem;margin-bottom:1.25rem}
.hd p{color:var(--ink-2);margin-top:.4rem;max-width:48em}
.hd>div{flex:1}
.hrow{display:flex;align-items:baseline;justify-content:space-between;gap:1rem}
.hd .score{flex:none;margin:0;font-weight:500;color:var(--ink-2);white-space:nowrap}
.score b{font-size:1.9rem;line-height:1;font-weight:700;color:var(--ink);margin-right:.5rem}
.side{display:grid;grid-template-columns:17rem minmax(0,1fr);gap:1.5rem 3rem;border-top:3px solid var(--ink);padding-top:1.1rem}

/* PDK choice, needed only where one PDK fits the screen */
.pick{display:none;height:4.25rem;border:1px solid var(--ink)}
.pick small{display:block;margin-top:.2rem;font-size:.94rem;font-weight:400;opacity:.75}
.pick button{flex:1;padding:0 .4rem;border:0;border-left:1px solid var(--ink);border-radius:0;background:#fff;color:var(--ink);font:600 1rem/1.1 var(--sans);cursor:pointer}
.pick button:first-child{border-left:0}
.pick button[aria-pressed=true]{background:var(--ink);color:#fff}

/* leaderboard */
.ov,.meas{line-height:1.6rem}
:is(.ov,.meas) .m{line-height:0}
.ov th small,.meas th small{display:block;font-size:.94rem;font-weight:400;color:var(--ink-3)}
.ov thead th{height:4.25rem;padding:0 0 .7rem 2.25rem;font-size:1.13rem;font-weight:600;line-height:1.3;vertical-align:bottom;border-bottom:1px solid var(--ink)}
.ov thead th:first-child{padding-left:0}
.ov tbody td{padding:.8rem 0 .8rem 2.25rem;border-bottom:1px solid var(--line);vertical-align:top}
.ov tbody tr{cursor:pointer}
.ov tbody tr:hover{background:var(--wash)}
.ov td.col-ch{width:25%;padding-left:0}
.ch{display:grid;grid-template-columns:3.1rem minmax(max-content,1fr)}
.ch b{font-weight:600;color:var(--accent)}
.ch a{font-weight:600}
.goal{grid-column:2;color:var(--ink-3);white-space:nowrap}
.goal span:last-child{margin-left:.45em}
/* a name always takes its full width, so the table grows instead of running into the next PDK */
.pr{display:grid;grid-template-columns:2.4rem 5.6rem minmax(max-content,1fr);column-gap:.75rem;align-items:baseline;white-space:nowrap}
.rk{display:inline-flex;align-items:baseline;gap:.3rem;font-weight:600}
.rk .cup{display:block;width:1rem;height:1rem;flex:none;transform:translateY(.14em)}
.rk-1{color:var(--gold)}
.rk-2{color:var(--silver)}
.rk-3{color:var(--bronze)}
.dec{display:inline-grid;grid-template-columns:2.7em 2.1em}
.di{text-align:right}
.pr{height:1.6rem;color:var(--ink-3)}
.pr.r1{color:var(--ink)}
.pr.r1 .pv{font-weight:700}
.pr small{margin-left:.25rem;font-size:.9em}
a.who{font-weight:600;color:var(--brand,var(--ink))}
a.base{color:var(--ink-3);font-weight:500}

/* one challenge at a time */
.tabs{position:sticky;top:0;z-index:5;display:grid;grid-template-columns:minmax(4.3rem,1fr) minmax(7.5rem,1.65fr) minmax(4.3rem,1fr) minmax(7.5rem,1.65fr) minmax(5.2rem,1.15fr) minmax(5.2rem,1.15fr) minmax(6.6rem,1.35fr) minmax(5.2rem,1.1fr) minmax(5.2rem,1.15fr) minmax(7.8rem,1.65fr);background:#fff;border-bottom:1px solid var(--ink);margin-bottom:2rem}
.tabs a{display:block;height:5rem;padding:.7rem .5rem 0 0;border-bottom:4px solid transparent;color:var(--ink-3);font-size:.94rem;line-height:1.2}
.tabs a b{display:block;font-size:1.13rem;font-weight:600;color:var(--ink)}
.tabs a:hover{text-decoration:none;color:var(--ink)}
.tabs a[aria-current=true]{border-color:var(--accent);color:var(--ink)}
.tabs a[aria-current=true] b{color:var(--accent)}
.q{scroll-margin-top:6rem;margin-bottom:4rem}
.js .q{display:none;margin-bottom:0}
.js .q.on{display:block}
.q-t{font-size:1.5rem;line-height:1.25;font-weight:600}
.q-t+p{color:var(--ink-3);margin-top:.25rem}

/* drawing with its switch */
.fig{margin:1.5rem 0 2.5rem}
.fig>input{position:absolute;opacity:0;pointer-events:none}
.sw{display:flex;flex-wrap:wrap;gap:.25rem 1.75rem}
.sw span{color:var(--ink-3)}
.sw label{padding:.45rem 0;border-bottom:3px solid transparent;color:var(--ink-2);font-weight:500;cursor:pointer}
.sw label:hover{color:var(--ink)}
.sw .gap{margin-left:auto}
.view{display:none;background:#fff;border:1px solid var(--line)}
.view a.pane{display:flex;align-items:center;justify-content:center;height:var(--s);padding:1.5rem;cursor:zoom-in}
.view img{display:block;width:min(100%,calc(var(--w)*1.05));height:100%;object-fit:contain}
.cap{padding:0 1.5rem 1.2rem;min-height:7.6rem;line-height:1.6rem;color:var(--ink-2)}
.cap .rk{margin-right:.8rem}
.cap span:not(.rk,.rk span),.cap small{display:block}
.cap small{font-size:.94rem;color:var(--ink-3)}
@@RADIO@@

/* measurements: record beside baseline on every PDK */
.scroll{overflow-x:auto}
.meas th,.meas td{padding:.42rem 0 .42rem 1rem;border-bottom:1px solid var(--line);vertical-align:baseline}
.meas td{text-align:right;color:var(--ink-3);width:12%}
.meas td.rec{color:var(--ink);font-weight:600;padding-left:2rem}
.meas tbody th{padding-left:1.6rem;position:relative}
.meas tbody th,.meas td{white-space:nowrap}
.meas tbody th small{font-size:.86em}
.meas tr.must td{white-space:normal}
.op{position:absolute;left:0;color:var(--ink-3);font-family:var(--math)}
.meas thead th{border-bottom:0;text-align:right;white-space:nowrap}
.meas thead tr:first-child th{padding:0 0 .5rem 2rem}
.meas thead div{text-align:left;font-size:1.13rem;font-weight:600;border-bottom:1px solid var(--line);padding-bottom:.4rem}
.meas thead div small{display:inline;margin-left:.6rem}
.meas thead tr:last-child th{border-bottom:1px solid var(--ink);padding-bottom:.6rem}
.meas thead .rk{margin-right:.4rem}
.meas tr.tot th,.meas tr.tot td{border-bottom:1px solid var(--ink);padding-top:.6rem;padding-bottom:.7rem;font-size:1.13rem;font-weight:600}
.meas tr.tot td.rec{font-weight:700}
.unit{font-size:1rem;font-weight:400;color:var(--ink-3)}
.meas tr.must th,.meas tr.must td{text-align:left;color:var(--ink-2);border-bottom:0;padding-top:.8rem}
.meas tr.must td{padding-left:2rem;font-size:1rem}

/* rules and methods */
.four{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:2rem 2.5rem}
.four p{color:var(--ink-2);margin-top:.35rem}
.four a{color:var(--accent);font-weight:500}
.try{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem 2.5rem;margin-top:2rem}
.try p{font-weight:600;margin-bottom:.5rem}
pre{margin:0;padding:1rem 1.2rem;background:var(--wash);font:400 .87rem/1.6 var(--code);overflow-x:auto}
pre .cm{color:var(--ink-3)}
.method{padding-bottom:1.5rem}
.method p{margin-top:.35rem;color:var(--ink-2);max-width:46em}
.method strong{font-weight:600;color:var(--ink)}

/* agreement of the two simulators */
.agree{margin-top:1rem}
.agree>p{margin:.35rem 0 1.25rem;color:var(--ink-2);max-width:46em}
.agree-row{display:grid;grid-template-columns:16rem minmax(0,1fr);align-items:center;height:1.9rem}
.agree-row b{display:inline-block;width:3.1rem;font-weight:600}
.track{position:relative;height:100%;border-bottom:1px solid var(--line)}
.track .band{position:absolute;inset-block:0 -1px;background:var(--wash)}
.track .zero{position:absolute;inset-block:0 -1px;width:1px;background:var(--ink-3)}
.track .pt{position:absolute;top:50%;width:12px;height:12px;margin:-6px 0 0 -6px;border-radius:50%;background:var(--c);border:2px solid #fff}
.axis .track{border:0}
.axis .tk{position:absolute;top:.35rem;transform:translateX(-50%);font-size:.94rem;color:var(--ink-3)}
.legend{display:flex;flex-wrap:wrap;gap:.2rem 1.5rem;margin-top:1rem;color:var(--ink-2)}
.dot{display:inline-block;width:.6rem;height:.6rem;border-radius:50%;margin-right:.45rem}

/* open questions, citation, footer */
.oq{display:grid;grid-template-columns:3.1rem minmax(0,1fr);padding:.9rem 0;border-bottom:1px solid var(--line)}
.oq:first-child{padding-top:0}
.oq b{font-weight:600;color:var(--ink-3)}
.oq p{color:var(--ink-2);margin-top:.15rem;max-width:46em}
.bib{position:relative}
.copy{position:absolute;top:.6rem;right:.6rem;min-height:2.25rem;padding:0 .9rem;border:1px solid var(--ink);background:#fff;color:var(--ink);font:600 .94rem/1 var(--sans);cursor:pointer}
.copy:hover{background:var(--ink);color:#fff}
footer .wrap{display:flex;flex-wrap:wrap;gap:.5rem 2rem;justify-content:space-between;padding-top:1.25rem;padding-bottom:2.5rem;color:var(--ink-3)}
footer nav{display:flex;flex-wrap:wrap;gap:.5rem 1.5rem}

/* enlarged drawing */
dialog{border:0;padding:0;width:min(96vw,1500px);height:min(92vh,950px);background:#fff}
dialog::backdrop{background:rgba(0,0,0,.72)}
dialog img{width:100%;height:100%;object-fit:contain;padding:4rem 1.5rem 1.5rem}
dialog div{position:absolute;inset:0 0 auto;display:flex;justify-content:space-between;align-items:center;gap:1rem;padding:.6rem .6rem .6rem 1.5rem;font-weight:600}
dialog button{min-height:2.75rem;padding:0 1.1rem;border:0;background:var(--ink);color:#fff;font:600 1rem/1 var(--sans);cursor:pointer}

@media(max-width:1300px){
  .ov{font-size:16px}
  .meas{font-size:15px}
  .meas th,.meas td{padding-left:.6rem}
  .meas td.rec,.meas tr.must td{padding-left:1rem}
  .meas thead tr:first-child th{padding-left:1rem}
  .meas thead div small{margin-left:.4rem}
  .ov thead th,.ov tbody td{padding-left:1.25rem}
  .pr{grid-template-columns:2.2rem 5rem minmax(max-content,1fr);column-gap:.5rem}
}
@media(max-width:1180px){
  .top nav{display:none}.top .btn{margin-left:auto}
  .four{grid-template-columns:repeat(2,minmax(0,1fr))}
}
@media(max-width:1160px){
  .wrap{padding:0 1.1rem}
  .ov{font-size:15px}
  .ov thead th,.ov tbody td{padding-left:.9rem}
  .ch{grid-template-columns:2.6rem minmax(max-content,1fr)}
  .pr{grid-template-columns:2rem 4.6rem minmax(max-content,1fr);column-gap:.4rem}
}
@media(max-width:1100px){.meas{font-size:14px}.meas tr.tot th,.meas tr.tot td{font-size:16px}.meas th,.meas td{padding-left:.4rem}.meas td.rec,.meas tr.must td,.meas thead tr:first-child th{padding-left:.75rem}}
@media(max-width:1020px){
  .wrap{padding:0 2rem}
  .tabs{overflow-x:auto;scrollbar-width:none}
  .ov thead,.meas thead tr:first-child{display:none}
  .q .pick{height:calc(2.5rem + 1px)}
  .q .pick small{display:inline;margin-left:.5rem}
  .ov,.meas{font-size:16px}
  .side{grid-template-columns:minmax(0,1fr)}
  .pick{display:flex}
  body[data-p="0"] :is(.c1,.c2),body[data-p="1"] :is(.c0,.c2),body[data-p="2"] :is(.c0,.c1){display:none}
  .ov td.col-ch{width:48%}
  .meas td{width:24%}
  .sw .gap{margin-left:0}
}
@media(max-width:640px){
  body{font-size:16px}
  .wrap{padding:0 1.1rem}
  .top .wrap{gap:.9rem}
  .hero .wrap{padding-top:.75rem;padding-bottom:2.25rem}
  h1{font-size:2.6rem}
  .blk{padding-bottom:3rem}
  .hrow{flex-wrap:wrap;gap:.4rem 1rem;margin-bottom:.6rem}.hrow h2{flex:none}
  .pick{height:auto}.pick button{min-height:2.75rem}.pick small{display:none}
  .ov tbody td{display:block;border:0;padding:.35rem 0 .85rem}
  .ch{grid-template-columns:3.1rem minmax(0,1fr)}
  .goal{white-space:normal}
  .ov td.col-ch{width:auto;padding:.85rem 0 0;border-top:1px solid var(--line)}
  .ov td.col-pdk{padding-left:3.1rem}
  .four,.try{grid-template-columns:minmax(0,1fr)}
  .sw{gap:0 1.25rem}
  .sw span{flex-basis:100%}
  .view a.pane{height:auto;min-height:14rem;padding:1rem;justify-content:flex-start;overflow-x:auto}
  .view img{width:max(100%,calc(var(--w)*.6));max-width:none;height:auto;flex:none}
  .cap{min-height:0;padding:0 1rem 1rem}
  .meas tbody th{white-space:normal}
  .meas th,.meas td{padding-left:.6rem}
  .meas td.rec,.meas tr.must td{padding-left:.6rem}
  .meas thead th{white-space:normal}
  .q .pick{height:auto}.q .pick small{display:none}
  .agree-row{grid-template-columns:3.1rem minmax(0,1fr)}
  .agree-row em{display:none}
}
@media(max-width:520px){.brand span{display:none}}
@media(max-width:380px){.ov td.col-pdk{padding-left:0}.meas{font-size:15px}.meas thead div,.meas tr.tot th,.meas tr.tot td{font-size:16px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
"""
CSS = CSS.replace(
    "@@RADIO@@",
    "\n".join(
        f".fig>input:nth-of-type({i}):checked~.view:nth-of-type({i + 1}){{display:block}}"
        f".fig>input:nth-of-type({i}):checked~.sw label:nth-of-type({i}){{color:var(--ink);font-weight:600;border-color:var(--accent)}}"
        f".fig>input:nth-of-type({i}):focus-visible~.sw label:nth-of-type({i}){{outline:2px solid var(--accent);outline-offset:3px}}"
        for i in range(1, 6)
    ),
)

SCRIPT = """<script>
{
  const $ = (s, r) => [...(r || document).querySelectorAll(s)];
  const root = document.documentElement, body = document.body;
  const board = document.getElementById('details'), bar = document.querySelector('.tabs');

  // one challenge at a time; the address keeps the choice
  const show = id => {
    if (!$('.q').some(q => q.id === id)) return false;
    $('.q').forEach(q => q.classList.toggle('on', q.id === id));
    $('#' + id + ' img').forEach(i => { i.loading = 'eager'; });  // a lazy image can miss a jump made by script
    $('a', bar).forEach(a => {
      const on = a.hash === '#' + id;
      a.setAttribute('aria-current', on);
      if (on) bar.scrollLeft = a.offsetLeft - 24;
    });
    return true;
  };
  const open = (id, jump) => {
    if (!show(id)) return;
    if (location.hash !== '#' + id) history.pushState(null, '', '#' + id);
    if (jump) board.scrollIntoView();
    else if (board.getBoundingClientRect().top < 0) bar.parentElement.scrollIntoView();
  };
  root.classList.add('js');
  show('q1');
  if (show(location.hash.slice(1))) addEventListener('load', () => board.scrollIntoView({behavior: 'instant'}));
  addEventListener('popstate', () => show(location.hash.slice(1)));
  document.addEventListener('click', e => {
    const a = e.target.closest('a[href^="#q"]'), row = e.target.closest('tr[data-href]');
    if (e.metaKey || e.ctrlKey || e.shiftKey) return;
    const id = a ? a.hash.slice(1) : row && !e.target.closest('a') ? row.dataset.href.slice(1) : '';
    if (!id || !document.getElementById(id) || !document.getElementById(id).matches('.q')) return;
    e.preventDefault();
    open(id, !bar.contains(e.target));
  });

  // the PDK choice is shared by the board, the drawings and the measurements
  const pdk = i => {
    body.dataset.p = i;
    $('.pick button').forEach(b => b.setAttribute('aria-pressed', b.value === i));
  };
  const view = i => $('.fig>input').forEach(r => { if (r.value === i) r.checked = true; });
  $('.pick button').forEach(b => b.addEventListener('click', () => {
    pdk(b.value);
    if ($('.fig>input:checked').some(r => +r.value < 3)) view(b.value);
  }));
  $('.fig>input').forEach(r => r.addEventListener('change', () => { view(r.value); if (+r.value < 3) pdk(r.value); }));

  const lb = document.querySelector('dialog');
  $('a.pane').forEach(a => a.addEventListener('click', e => {
    if (e.metaKey || e.ctrlKey || e.shiftKey) return;
    e.preventDefault();
    lb.querySelector('img').src = a.getAttribute('href');
    lb.querySelector('img').alt = a.querySelector('img').alt;
    lb.querySelector('b').textContent = a.dataset.cap;
    lb.showModal();
  }));
  lb.addEventListener('click', e => { if (e.target === lb || e.target.tagName === 'BUTTON') lb.close(); });

  const cb = document.querySelector('[data-copy-bib]');
  cb.addEventListener('click', () => navigator.clipboard.writeText(document.getElementById('bibtex-src').textContent).then(() => {
    cb.textContent = 'Copied';
    setTimeout(() => { cb.textContent = 'Copy'; }, 1500);
  }));
}
</script>"""

LOGO = '<svg viewBox="0 0 32 32" width="24" height="24" aria-hidden="true"><rect width="32" height="32" rx="6" fill="#215CAF"/><path d="M4.5 20.5h5l3.2-12 4.6 17 3.4-11 2 6h4.8" fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'

CUP = '<svg class="cup" viewBox="0 0 16 16" width="15" height="15" aria-hidden="true"><path fill="currentColor" d="M4.2 1.6h7.6v1.7h2.4v1.8A3.3 3.3 0 0 1 11.4 8.3a3.8 3.8 0 0 1-2.4 1.9V12h2.3v1.9H4.7V12H7v-1.8a3.8 3.8 0 0 1-2.4-1.9A3.3 3.3 0 0 1 1.8 5.1V3.3h2.4V1.6Zm0 2.9H3v.6c0 .8.4 1.4 1.2 1.7V4.5Zm7.6 0v2.3c.8-.3 1.2-.9 1.2-1.7v-.6h-1.2Z"/></svg>'

SIZE_NOTE = "W/L of one finger in µm, nf fingers, m in parallel; resistors ×n in series; capacitors W×L."


def holder(author: str, rel_path: str, text: str | None = None, *, icon: bool = True) -> str:
    """Link to a netlist: the name of a record holder (in its model brand colour), or a quiet `Baseline`."""
    base = author.strip().lower() == "baseline"
    label = text or ("Baseline" if base else author)
    title = html_mod.escape(f"SPICE netlist by {author} ({rel_path})")
    mark = CUP if (icon and not base) else ""
    color = "" if base else brand_color(author)
    style = f' style="--brand:{color}"' if color else ""
    return (
        f'<a class="{"base" if base else "who"}"{style} href="{GITHUB_BLOB}/{rel_path}" target="_blank" rel="noopener" '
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
    """Top 3 verified records on (p, qid), ordered Gold (1), Silver (2), Bronze (3)."""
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


def _row_shared_unit(qid: str, metric: str, fmt, pdks, bases, records) -> str:
    """Return the common unit across all 3 PDKs (ngspice baselines + podiums) if uniform, else ''."""
    units: set[str] = set()
    for p in pdks:
        src = bases[p].get(qid)
        if src and metric in src:
            _, u = _split_val_unit(fmt(src[metric]))
            if u:
                units.add(u)
        for rec in podium_entries(records, p, qid):
            rm = rec.get("metrics")
            if rm and metric in rm:
                _, u = _split_val_unit(fmt(rm[metric]))
                if u:
                    units.add(u)
    return next(iter(units)) if len(units) == 1 else ""


def _decimal_html(formatted: str, row_unit: str) -> str:
    """Render a number aligned strictly on its decimal point."""
    val, unit = _split_val_unit(formatted)
    if "." in val:
        head, tail = val.split(".", 1)
        frac = f".{tail}"
    else:
        head, frac = val, ""
    extra = f"<small>{unit}</small>" if (unit and unit != row_unit) else ""
    return f'<span class="dec"><span class="di">{head}</span><span class="df">{frac}</span></span>{extra}'


def _trophy(rank_num: int, title: str) -> str:
    return f'<span class="rk rk-{rank_num}" title="{title}">{CUP}<span>{rank_num}</span></span>'


def podium_cell(qid: str, p: str, metric: str, fmt, row_unit: str, base: dict, entries: list[dict], base_meta: tuple[str, str], col: int) -> str:
    """Render one PDK cell as a Top-3 trophy ranking (Gold 1 / Silver 2 / Bronze 3) on ngspice.

    Baseline competes directly in the 1–3 ranking and drops out once 3+ verified records beat it.
    A place nobody holds yet has no row.
    """
    ranks = (
        (1, "r1", "1st place (Gold)"),
        (2, "r2", "2nd place (Silver)"),
        (3, "r3", "3rd place (Bronze)"),
    )
    ranked: list[tuple[bool, str, str]] = []
    for idx, rec in enumerate(entries[:3]):
        val_html = _decimal_html(fmt(rec["metrics"][metric]), row_unit)
        rel = record_rel_path(p, qid, rec, idx)
        ranked.append((True, val_html, holder(rec["author"], rel, icon=False)))
    if len(ranked) < 3:
        val_html = _decimal_html(fmt(base[metric]), row_unit)
        ranked.append((False, val_html, holder(*base_meta, icon=False)))

    rows = []
    for (num_r, rcls, title), (is_rec, val_html, link) in zip(ranks, ranked):
        rows.append(
            f'<div class="pr {rcls} {"is-rec" if is_rec else "is-base"}">'
            f'{_trophy(num_r, title)}<span class="pv">{val_html}</span><span class="ph">{link}</span></div>'
        )
    return f'<td class="col-pdk c{col}"><div class="podium {"has-rec" if entries else "no-rec"}">{"".join(rows)}</div></td>'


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
            f'<div class="agree-row"><span><b>{qid}</b><em style="font-style:normal">{NAME[qid]}</em></span>'
            f'<div class="track">{band}{dots}</div></div>'
        )
    ticks = "".join(
        f'<span class="tk" style="left:{x(t)}">{("+" if t > 0 else "") + str(t).replace("-", "−")}{" dB" if t == 0 else ""}</span>'
        for t in range(math.ceil(lo), math.floor(hi) + 1)
    )
    within = sum(abs(d) <= 1.05 for d in deltas)
    legend = "".join(
        f'<span><i class="dot" style="background:{PDK_COLOR[p]}"></i>{b.pdk_mod.PDKS[p].short_label}</span>' for p in pdks
    )
    return f"""<div class="agree" id="agreement">
  <h3>Two simulators, one answer</h3>
  <p>{within} of {len(deltas)} reference baselines agree within about 1 dB between ngspice and an independent Zest PSS + PNoise run. The chart shows Zest minus ngspice on the headline figure of merit (10 log<sub>10</sub> of the ratio for linear metrics).</p>
  {"".join(out)}
  <div class="agree-row axis"><span></span><div class="track">{ticks}</div></div>
  <div class="legend">{legend}</div>
</div>"""


def svg_size(path: str) -> tuple[int, int]:
    """Width and height of a drawing below site/."""
    head = (Path(__file__).parent / path).read_text()[:600]
    w, h = re.search(r'viewBox="\S+ \S+ (\S+) ([^"\s]+)"', head).groups()
    return round(float(w)), round(float(h))


def figure(q, recs, meta, pdks, P) -> str:
    """One stage for all drawings of a question: the 1st-place circuit on each PDK, the baseline and the testbench."""
    qid, _, _, folder, tb, dut = q[:6]
    key = qid.lower()
    views = []  # (radio value, switch label, path, name, caption)
    for i, p in enumerate(pdks):
        if recs[p]:
            rec = recs[p]
            views.append((
                i, P[p].short_label.split(" · ")[0], f"canvas/records/{p}/{qid}.svg",
                f"{qid} 1st-place record circuit, {P[p].short_label}",
                f'{_trophy(1, "1st place (Gold)")}{holder(rec["author"], f"sim/records/{p}/{qid}.sp", icon=False)}'
                f'<span>{html_mod.escape(rec["topology"])}</span><small>{rec["date"]}, {SIZE_NOTE}</small>',
            ))
    n_rec = len(views)
    views.append((3, "Baseline circuit", f"canvas/{folder}/cell-DUT.svg", f"{qid} baseline circuit",
                  f'{holder(*meta[(pdks[0], qid)], icon=False)}<span>{dut}</span>'))
    views.append((4, "Testbench", f"canvas/{folder}/answer.svg", f"{qid} testbench", f"<span>{tb}</span>"))

    # the stage takes the height of the record drawing at full width, so switching drawings moves nothing
    w, h = svg_size(views[0][2])
    stage = round(min(480, max(350, min(1200, 1.05 * w) * h / w + 48)))
    inputs, labels, panels = [], [], []
    for k, (val, label, path, name, cap) in enumerate(views):
        w, h = svg_size(path)
        name = html_mod.escape(name)
        inputs.append(f'<input type="radio" name="fig-{key}" id="fig-{key}-{val}" value="{val}"{" checked" if k == 0 else ""}>')
        gap = ' class="gap"' if k == n_rec and n_rec else ""
        labels.append(f'<label for="fig-{key}-{val}"{gap}>{label}</label>')
        panels.append(
            f'<div class="view"><a class="pane" href="{path}" target="_blank" rel="noopener" data-cap="{name}">'
            f'<img src="{path}" width="{w}" height="{h}" alt="{name}" style="--w:{w}px" loading="lazy"></a>'
            f'<div class="cap">{cap}</div></div>'
        )
    lead = '<span style="padding:.45rem 0">Record circuit on</span>' if n_rec else ""
    return f'<div class="fig" style="--s:{stage}px">{"".join(inputs)}<div class="sw">{lead}{"".join(labels)}</div>{"".join(panels)}</div>'


def pick(b, pdks) -> str:
    """PDK buttons for screens that fit one PDK at a time."""
    return '<div class="pick" role="group" aria-label="PDK">' + "".join(
        f'<button type="button" value="{i}" aria-pressed="{"true" if i == 0 else "false"}">{b.pdk_mod.PDKS[p].short_label.split(" · ")[0]}<small>{b.pdk_mod.PDKS[p].node_desc}</small></button>'
        for i, p in enumerate(pdks)
    ) + "</div>"


def measurements(b, q, bases, recs, meta, pdks) -> str:
    """Record beside baseline on every PDK: factors of the figure of merit, other measurements, gates."""
    qid, measured, P = q[0], q[8], b.pdk_mod.PDKS

    def cells(value) -> str:
        fn = lambda r: ",<br>".join(value(r).rsplit(", ", 1))  # a list of values takes two lines at every width
        out = []
        for i, p in enumerate(pdks):
            rec = recs[p]
            if rec:
                out.append(f'<td class="rec c{i}">{fn(rec["metrics"])}</td><td class="c{i}">{fn(bases[p][qid])}</td>')
            else:
                out.append(f'<td class="rec c{i}" colspan="2">{fn(bases[p][qid])}</td>')
        return "".join(out)

    top, sub = [], []
    for i, p in enumerate(pdks):
        name = P[p].short_label.partition(" · ")[0]
        top.append(f'<th class="c{i}" colspan="2"><div>{name}<small>{P[p].node_desc}</small></div></th>')
        base = holder(*meta[(p, qid)], icon=False)
        if recs[p]:
            who = holder(recs[p]["author"], f"sim/records/{p}/{qid}.sp", icon=False)
            sub.append(f'<th class="c{i}">{_trophy(1, "1st place (Gold)")}{who}</th><th class="c{i}">{base}</th>')
        else:
            sub.append(f'<th class="c{i}" colspan="2">{base}</th>')

    rows = []
    for sym, op, desc, fn in b.FACTORS[qid]:
        note = f"<small>{desc}</small>" if desc else ""
        units = {_split_val_unit(fn(r))[1] for p in pdks for r in (bases[p][qid], *([recs[p]["metrics"]] if recs[p] else []))}
        if op == "=" and len(units) == 1 and "" not in units:  # a unit shared by the whole row is named once, as on the leaderboard
            note = f' <span class="unit">[{units.pop()}]</span>{note}'
            fn = lambda r, full=fn: _split_val_unit(full(r))[0]
        rows.append(
            f'<tr{" class=\"tot\"" if op == "=" else ""}><th>{f"<span class=\"op\">{op}</span>" if op else ""}'
            f'<span class="m">{sym}</span>{note}</th>{cells(fn)}</tr>'
        )
    for k, (label, fn) in enumerate(measured):
        if k not in REPEATED.get(qid, ()):
            rows.append(f"<tr><th>{label}</th>{cells(fn)}</tr>")

    gates = [b.gate_text(b.score_mod.questions_for_pdk(p)[qid]["gates"], P[p]) for p in pdks]
    if len(set(gates)) == 1:
        must = f'<td colspan="{2 * len(pdks)}">{gates[0]}</td>'
    else:
        must = "".join(f'<td class="c{i}" colspan="2">{g}</td>' for i, g in enumerate(gates))
    rows.append(f'<tr class="must"><th>Must pass</th>{must}</tr>')
    return (
        f'<div class="scroll"><table class="meas"><thead><tr><th></th>{"".join(top)}</tr><tr><th></th>{"".join(sub)}</tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div>'
    )


def question(b, q, bases, meta, pdks, records) -> str:
    qid, title, analyses = q[0], q[1], q[6]
    recs = {p: next(iter(podium_entries(records, p, qid)), None) for p in pdks}
    return f"""<article class="q" id="{qid.lower()}">
  <h3 class="q-t">{title}</h3>
  <p>{qid}, simulated in ngspice: {analyses}</p>
  {figure(q, recs, meta, pdks, b.pdk_mod.PDKS)}
  {pick(b, pdks)}
  {measurements(b, q, bases, recs, meta, pdks)}
</article>"""


def render(b, bases, zest, meta, pdks, methods_html: str, open_html: str, records: dict) -> str:
    P = b.pdk_mod.PDKS
    n_q, n_p = len(b.QUESTIONS), len(pdks)
    n_rec = sum(bool(r) for p in pdks for r in records.get(p, {}).values())

    ov = []
    for q in b.QUESTIONS:
        qid, (metric, fmt) = q[0], q[7]
        row_unit = _row_shared_unit(qid, metric, fmt, pdks, bases, records)
        cells = "".join(
            podium_cell(qid, p, metric, fmt, row_unit, bases[p][qid], podium_entries(records, p, qid), meta[(p, qid)], i)
            for i, p in enumerate(pdks)
        )
        ov.append(
            f'<tr data-href="#{qid.lower()}"><td class="col-ch"><div class="ch"><b>{qid}</b><a href="#{qid.lower()}">{NAME[qid]}</a>'
            f'<span class="goal">{OBJECTIVE[qid]}{f"<span>[{row_unit}]</span>" if row_unit else ""}</span></div></td>{cells}</tr>'
        )
    pdk_hdrs = "".join(
        f'<th class="c{i}">{P[p].short_label.split(" · ")[0]}<small>{P[p].node_desc}</small></th>' for i, p in enumerate(pdks)
    )
    most = max(len(podium_entries(records, p, q[0])) for p in pdks for q in b.QUESTIONS)
    room = " Third place is open on every board." if most < 2 else ""

    tabs = "".join(f'<a href="#{q[0].lower()}"><b>{q[0]}</b>{NAME[q[0]]}</a>' for q in b.QUESTIONS)
    details = "".join(question(b, q, bases, meta, pdks, records) for q in b.QUESTIONS)
    opens = "".join(
        f'<div class="oq"><b>{i}</b><div><h3>{t}</h3><p>{body}</p></div></div>'
        for i, t, body in re.findall(r'<li><b><span class="id">(Q\d+)</span>(.*?)</b><p>(.*?)</p></li>', open_html, re.S)
    )
    methods = "".join(
        f'<div class="method"><h3>{t.rstrip(".")}</h3><p>{body.strip()}</p></div>'
        for t, body in re.findall(r"<p[^>]*><strong>(.*?)</strong>(.*?)</p>", methods_html, re.S)
    )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AMS Grand Challenges</title>
<link rel="icon" type="image/svg+xml" href="favicon.svg">
<meta name="description" content="Open-ended fundamental problems in analog and mixed-signal circuit design across three open PDKs (SKY130, IHP SG13G2, GF180MCU) on ngspice.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS}">
<style>
{CSS}</style>
</head>
<body data-p="0">
<header class="top"><div class="wrap">
  <a class="brand" href="#top">{LOGO}<span>AMS Grand Challenges</span></a>
  <nav><a href="#questions">Leaderboard</a><a href="#details">Circuits</a><a href="#how">How it works</a><a href="#methods">Methods</a><a href="#open">Open questions</a></nav>
  <a class="btn" href="{SUBMIT_ISSUE}" target="_blank" rel="noopener">Submit a circuit</a>
  <a class="gh" href="{GITHUB}" target="_blank" rel="noopener" aria-label="ETH-EECIS/ams-grand-challenges on GitHub" title="ETH-EECIS/ams-grand-challenges on GitHub"><svg viewBox="0 0 16 16" width="22" height="22" aria-hidden="true"><path fill="currentColor" d="{GH_PATH}"/></svg></a>
</div></header>

<main id="top">
<section class="hero"><div class="wrap">
  <h1>AMS Grand Challenges</h1>
  <p class="lede">Open-ended, fundamental problems in analog and mixed-signal circuit design. The testbench is fixed, <strong>only the black box is designed</strong>.</p>
</div></section>

<section class="blk" id="questions"><div class="wrap">
  <div class="hd">
    <div><div class="hrow"><h2>Leaderboard</h2><p class="score"><b>{n_rec} / {n_q * n_p}</b><span>baselines beaten</span></p></div><p>The best three circuits per challenge and PDK in ngspice. The baseline holds its place until three designs beat it.{room} Names link to netlists.</p></div>
  </div>
  {pick(b, pdks)}
  <div class="scroll"><table class="ov">
    <thead><tr><th>Challenge</th>{pdk_hdrs}</tr></thead>
    <tbody>{"".join(ov)}</tbody>
  </table></div>
</div></section>

<section class="blk" id="details"><div class="wrap">
  <div class="hd"><div><h2>Circuits</h2><p>The record of each challenge with every device size, next to the baseline it beat.</p></div></div>
  <nav class="tabs" aria-label="Challenge">{tabs}</nav>
  {details}
</div></section>

<section class="blk" id="how"><div class="wrap">
  <div class="hd"><h2>How it works</h2></div>
  <div class="four">
    <div><h3>The testbench is fixed</h3><p>Sources, loads, clocks and measurements are frozen. Your circuit plugs in as one <code>.subckt DUT</code>, built from legal open-PDK devices only.</p></div>
    <div><h3>One topology, three PDKs</h3><p>The same circuit must work on SKY130, IHP SG13G2 and GF180MCU. Only the sizing may change.</p></div>
    <div><h3>The physics is the score</h3><p>Circuits that pass every PVT, mismatch Monte Carlo and functional gate compete directly on the physical figure of merit.</p></div>
    <div><h3>Anyone can submit</h3><p>Send three netlists through the <a href="{SUBMIT_ISSUE}" target="_blank" rel="noopener">GitHub form</a> or a pull request (<a href="{SUBMIT_GUIDE}" target="_blank" rel="noopener">guide</a>). Every admitted design carries its author's name.</p></div>
  </div>
  <div class="try">
    <div><p>A submission is one netlist per PDK</p><pre>* Author: your name   <span class="cm">; a person, a lab or an AI model</span>
.subckt DUT VSS INP INN OUT IB ...
...
.ends DUT</pre></div>
    <div><p>Check it before you send it, without a PDK or simulator</p><pre>git clone {GITHUB}
cd ams-grand-challenges
python3 sim/check_submission.py Q1 submissions/Q1-my-ota</pre></div>
  </div>
</div></section>

<section class="blk" id="methods"><div class="wrap"><div class="side">
  <h2>Methods</h2>
  <div>{methods}{agreement(b, bases, zest, pdks)}</div>
</div></div></section>

<section class="blk" id="open"><div class="wrap"><div class="side">
  <div><h2>Open questions</h2><p style="margin-top:.4rem;color:var(--ink-2)">Fundamental problems that are not runnable yet.</p></div>
  <div>{opens}</div>
</div></div></section>

<section class="blk" id="citation"><div class="wrap"><div class="side">
  <div><h2>Citation</h2><p style="margin-top:.4rem;color:var(--ink-2)">Zhishuai Zhang, Oscar Toomey, Taekwang Jang<br>ETH Zurich</p></div>
  <div class="bib">
    <button type="button" class="copy" data-copy-bib>Copy</button>
    <pre id="bibtex-src">@misc{{zhang2026ams,
  title  = {{AMS Grand Challenges}},
  author = {{Zhang, Zhishuai and Toomey, Oscar and Jang, Taekwang}},
  year   = {{2026}},
  url    = {{https://grand-challenges.chip-arena.com}}
}}</pre>
  </div>
</div></div></section>
</main>

<footer><div class="wrap"><span>AMS Grand Challenges, ETH Zurich. MIT License.</span><nav><a href="{SUBMIT_ISSUE}" target="_blank" rel="noopener">Submit a circuit</a><a href="{SUBMIT_GUIDE}" target="_blank" rel="noopener">Contributing</a><a href="{GITHUB}" target="_blank" rel="noopener">GitHub</a><a href="classic/">Classic version</a></nav></div></footer>
<dialog aria-label="Drawing"><div><b></b><button type="button">Close</button></div><img alt=""></dialog>
{SCRIPT}
</body>
</html>
"""

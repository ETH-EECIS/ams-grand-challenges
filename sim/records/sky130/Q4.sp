* Record (SKY130 Q4): PMOS-reservoir complementary current-reuse StrongARM comparator
* Author: Gemini Neon
.subckt DUT VSS CLK INP INN OUTP OUTN
XCP vp vdd sky130_fd_pr__cap_mim_m3_1 W=3 L=3
XMRP vp CLK vdd vdd sky130_fd_pr__pfet_01v8 W=2 L=0.15 nf=1
XMT t CLK VSS VSS sky130_fd_pr__nfet_01v8 W=1.5 L=0.15 nf=1
XMN1 p INP t VSS sky130_fd_pr__nfet_01v8 W=18 L=0.15 nf=4
XMN2 q INN t VSS sky130_fd_pr__nfet_01v8 W=18 L=0.15 nf=4
XMP1 p INP vp vdd sky130_fd_pr__pfet_01v8 W=25 L=0.15 nf=5
XMP2 q INN vp vdd sky130_fd_pr__pfet_01v8 W=25 L=0.15 nf=5
XM3 OUTN OUTP p VSS sky130_fd_pr__nfet_01v8 W=3 L=0.15 nf=1
XM4 OUTP OUTN q VSS sky130_fd_pr__nfet_01v8 W=3 L=0.15 nf=1
XM5 OUTN OUTP vdd vdd sky130_fd_pr__pfet_01v8 W=0.8 L=0.15 nf=1
XM6 OUTP OUTN vdd vdd sky130_fd_pr__pfet_01v8 W=0.8 L=0.15 nf=1
XMS1 OUTN CLK vdd vdd sky130_fd_pr__pfet_01v8 W=0.5 L=0.15 nf=1
XMS2 OUTP CLK vdd vdd sky130_fd_pr__pfet_01v8 W=0.5 L=0.15 nf=1
XMS3 p CLK vdd vdd sky130_fd_pr__pfet_01v8 W=0.5 L=0.15 nf=1
XMS4 q CLK vdd vdd sky130_fd_pr__pfet_01v8 W=0.5 L=0.15 nf=1
.ends DUT

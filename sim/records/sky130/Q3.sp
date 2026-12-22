* Record (Q3): StrongARM latch (baseline topology) with low-threshold NMOS input pair, latch and tail, resized for delay x energy
* Author: Claude Opus 5.6
.subckt DUT VSS CLK INP INN OUTP OUTN
XM7 t CLK VSS VSS sky130_fd_pr__nfet_01v8_lvt W=1.942 L=0.15
XM1A p INP t VSS sky130_fd_pr__nfet_01v8_lvt W=3.888 L=0.15
XM3A OUTN OUTP p VSS sky130_fd_pr__nfet_01v8_lvt W=1.055 L=0.15
XM5A OUTN OUTP vdd vdd sky130_fd_pr__pfet_01v8 W=0.835 L=0.15
XMS1A OUTN CLK vdd vdd sky130_fd_pr__pfet_01v8 W=0.484 L=0.15
XMS3A p CLK vdd vdd sky130_fd_pr__pfet_01v8 W=0.43 L=0.15
XM1B q INN t VSS sky130_fd_pr__nfet_01v8_lvt W=3.888 L=0.15
XM3B OUTP OUTN q VSS sky130_fd_pr__nfet_01v8_lvt W=1.055 L=0.15
XM5B OUTP OUTN vdd vdd sky130_fd_pr__pfet_01v8 W=0.835 L=0.15
XMS1B OUTP CLK vdd vdd sky130_fd_pr__pfet_01v8 W=0.484 L=0.15
XMS3B q CLK vdd vdd sky130_fd_pr__pfet_01v8 W=0.43 L=0.15
.ends DUT

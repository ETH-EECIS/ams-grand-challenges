* Record (SKY130 Q3): StrongARM latch sized for delay times energy
* Author: Claude Opus 5.6
.subckt DUT VSS CLK INP INN OUTP OUTN
XM7 t CLK VSS VSS sky130_fd_pr__nfet_01v8_lvt W=2 L=0.15 nf=1
XM1A p INP t VSS sky130_fd_pr__nfet_01v8_lvt W=4 L=0.15 nf=1
XM3A OUTN OUTP p VSS sky130_fd_pr__nfet_01v8_lvt W=1 L=0.15 nf=1
XM5A OUTN OUTP vdd vdd sky130_fd_pr__pfet_01v8 W=0.8 L=0.15 nf=1
XMS1A OUTN CLK vdd vdd sky130_fd_pr__pfet_01v8 W=0.6 L=0.15 nf=1
XMS3A p CLK vdd vdd sky130_fd_pr__pfet_01v8 W=0.6 L=0.15 nf=1
XM1B q INN t VSS sky130_fd_pr__nfet_01v8_lvt W=4 L=0.15 nf=1
XM3B OUTP OUTN q VSS sky130_fd_pr__nfet_01v8_lvt W=1 L=0.15 nf=1
XM5B OUTP OUTN vdd vdd sky130_fd_pr__pfet_01v8 W=0.8 L=0.15 nf=1
XMS1B OUTP CLK vdd vdd sky130_fd_pr__pfet_01v8 W=0.6 L=0.15 nf=1
XMS3B q CLK vdd vdd sky130_fd_pr__pfet_01v8 W=0.6 L=0.15 nf=1
.ends DUT

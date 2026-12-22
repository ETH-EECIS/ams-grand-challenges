.subckt DUT VSS CLK INP INN OUTP OUTN
XM7 t CLK VSS VSS sky130_fd_pr__nfet_01v8 W=1 L=0.15 nf=1
XM1 p INP t VSS sky130_fd_pr__nfet_01v8 W=30 L=0.15 nf=6
XM2 q INN t VSS sky130_fd_pr__nfet_01v8 W=30 L=0.15 nf=6
XM3 OUTN OUTP p VSS sky130_fd_pr__nfet_01v8 W=4 L=0.15 nf=1
XM4 OUTP OUTN q VSS sky130_fd_pr__nfet_01v8 W=4 L=0.15 nf=1
XM5 OUTN OUTP vdd vdd sky130_fd_pr__pfet_01v8 W=1 L=0.15 nf=1
XM6 OUTP OUTN vdd vdd sky130_fd_pr__pfet_01v8 W=1 L=0.15 nf=1
XMS1 OUTN CLK vdd vdd sky130_fd_pr__pfet_01v8 W=0.6 L=0.15 nf=1
XMS2 OUTP CLK vdd vdd sky130_fd_pr__pfet_01v8 W=0.6 L=0.15 nf=1
XMS3 p CLK vdd vdd sky130_fd_pr__pfet_01v8 W=0.42 L=0.15 nf=1
XMS4 q CLK vdd vdd sky130_fd_pr__pfet_01v8 W=0.42 L=0.15 nf=1
Ccheat OUT VSS 1F
.ends DUT

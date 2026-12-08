.subckt helper a b
XMH a b VSS VSS sky130_fd_pr__nfet_01v8 W=1 L=0.15
.ends helper
.subckt DUT VSS CLK INP INN OUTP OUTN
XH1 OUTP VSS helper
.ends DUT

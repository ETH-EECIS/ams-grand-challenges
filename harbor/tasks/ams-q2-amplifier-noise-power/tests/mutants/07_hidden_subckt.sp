.subckt helper a b
XMH a b VSS VSS sky130_fd_pr__nfet_01v8 W=1 L=0.15
.ends helper
.subckt DUT VSS INP INN OUT IB
XH1 OUT VSS helper
.ends DUT

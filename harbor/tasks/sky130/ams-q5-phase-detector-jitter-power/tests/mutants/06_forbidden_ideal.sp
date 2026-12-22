.subckt DUT VSS REF OSC OUT IB
XMS OSC REF s VSS sky130_fd_pr__nfet_01v8 W=2 L=0.15 nf=1
XCS s VSS sky130_fd_pr__cap_mim_m3_1 W=14 L=14
XM2 OUT s VSS VSS sky130_fd_pr__nfet_01v8 W=2 L=1 nf=1
XM3 OUT IB vdd vdd sky130_fd_pr__pfet_01v8 W=4 L=1 nf=1
XMB IB IB vdd vdd sky130_fd_pr__pfet_01v8 W=4 L=1 nf=1
Ccheat OUT VSS 1F
.ends DUT

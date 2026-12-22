* Record (SKY130 Q5): sampling phase detector with a gated differential readout
* Author: Claude Opus 5.6
.subckt DUT VSS REF OSC OUT IB
XMS OSC REF s VSS sky130_fd_pr__nfet_01v8 W=3 L=0.15 nf=1
XCS s VSS sky130_fd_pr__cap_mim_m3_1 W=12 L=12
XMB IB IB vdd vdd sky130_fd_pr__pfet_01v8 W=5 L=1 nf=1
XMT t IB vdd vdd sky130_fd_pr__pfet_01v8 W=5 L=1 nf=1
XMG u REF t vdd sky130_fd_pr__pfet_01v8 W=6 L=0.15 nf=2
XM1 x s u vdd sky130_fd_pr__pfet_01v8_lvt W=70 L=0.35 nf=14
XM2 OUT OUT u vdd sky130_fd_pr__pfet_01v8_lvt W=70 L=0.35 nf=14
XM3 x x VSS VSS sky130_fd_pr__nfet_01v8 W=5 L=6 nf=1
XM4 OUT x VSS VSS sky130_fd_pr__nfet_01v8 W=5 L=6 nf=1
.ends DUT

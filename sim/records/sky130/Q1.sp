* Record (Q1): three-stage amplifier with the dominant pole at OUT - IB is the tail of the PMOS input pair, two low-gain wideband
* stages with resistive local common-mode feedback drive a push-pull output (NMOS from stage 1, PMOS from stage 2)
* Author: Claude Opus 5.6
.subckt DUT VSS INP INN OUT IB
XM1 a1 INP IB vdd sky130_fd_pr__pfet_01v8_lvt W=11.85 L=0.466
XM2 b1 INN IB vdd sky130_fd_pr__pfet_01v8_lvt W=11.85 L=0.466
XM3 a1 c1 VSS VSS sky130_fd_pr__nfet_01v8 W=0.71 L=0.428
XM4 b1 c1 VSS VSS sky130_fd_pr__nfet_01v8 W=0.71 L=0.428
XR1 a1 c1 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=54.967
XR2 b1 c1 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=54.967
XM5 a2 a1 VSS VSS sky130_fd_pr__nfet_01v8 W=0.71 L=0.428
XM6 b2 b1 VSS VSS sky130_fd_pr__nfet_01v8 W=0.71 L=0.428
XM7 a2 c2 vdd vdd sky130_fd_pr__pfet_01v8 W=0.823 L=0.278
XM8 b2 c2 vdd vdd sky130_fd_pr__pfet_01v8 W=0.823 L=0.278
XR3 a2 c2 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=88.123
XR4 b2 c2 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=88.123
XM9 OUT b2 vdd vdd sky130_fd_pr__pfet_01v8 W=0.823 L=0.278 mult=2 m=2
XM10 OUT a1 VSS VSS sky130_fd_pr__nfet_01v8 W=0.71 L=0.428 mult=2 m=2
.ends DUT

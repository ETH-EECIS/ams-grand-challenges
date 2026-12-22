* Record (Q1): three-stage amplifier with the dominant pole at OUT - IB is the tail of the PMOS input pair; two low-gain wideband stages with
* resistive local common-mode feedback drive a push-pull output; sized to keep gain and phase margin under mismatch
* Author: Claude Opus 5.6
.subckt DUT VSS INP INN OUT IB
XM1 a1 INP IB vdd sky130_fd_pr__pfet_01v8_lvt W=4.153 L=0.775
XM2 b1 INN IB vdd sky130_fd_pr__pfet_01v8_lvt W=4.153 L=0.775
XM3 a1 c1 VSS VSS sky130_fd_pr__nfet_01v8 W=0.679 L=0.281
XM4 b1 c1 VSS VSS sky130_fd_pr__nfet_01v8 W=0.679 L=0.281
XR1 a1 c1 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=90.29
XR2 b1 c1 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=90.29
XM5 a2 a1 VSS VSS sky130_fd_pr__nfet_01v8 W=0.679 L=0.281
XM6 b2 b1 VSS VSS sky130_fd_pr__nfet_01v8 W=0.679 L=0.281
XM7 a2 c2 vdd vdd sky130_fd_pr__pfet_01v8 W=1.049 L=0.295
XM8 b2 c2 vdd vdd sky130_fd_pr__pfet_01v8 W=1.049 L=0.295
XR3 a2 c2 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=44.09
XR4 b2 c2 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=44.09
XM9 OUT b2 vdd vdd sky130_fd_pr__pfet_01v8 W=1.049 L=0.295 mult=2 m=2
XM10 OUT a1 VSS VSS sky130_fd_pr__nfet_01v8 W=0.679 L=0.281 mult=2 m=2
.ends DUT

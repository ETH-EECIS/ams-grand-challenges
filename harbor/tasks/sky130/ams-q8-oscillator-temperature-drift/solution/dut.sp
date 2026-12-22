* Baseline (Q8): RC relaxation oscillator - comparator with resistive hysteresis, VDD-ratio thresholds; the timing resistor mixes xhigh poly
* (about -2400 ppm/C) with high poly (about +500 ppm/C) to cancel the first-order drift
* Author: baseline
.subckt DUT VSS OUT
XR1X OUT r1 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=3
XR1H r1 r2 VSS sky130_fd_pr__res_high_po W=0.35 L=285
XR1P r2 vc VSS sky130_fd_pr__res_xhigh_po W=0.35 L=5
XR1Q r2 vc VSS sky130_fd_pr__res_high_po W=0.35 L=90
XC1 vc VSS sky130_fd_pr__cap_mim_m3_1 W=32 L=32
XRA1 vdd th VSS sky130_fd_pr__res_xhigh_po W=0.35 L=58
XRA2 th VSS VSS sky130_fd_pr__res_xhigh_po W=0.35 L=70
XRF OUT rfm VSS sky130_fd_pr__res_xhigh_po W=0.35 L=217
XRFH rfm th VSS sky130_fd_pr__res_high_po W=0.35 L=36
XRB vdd nb VSS sky130_fd_pr__res_xhigh_po W=0.35 L=82
XMB nb nb VSS VSS sky130_fd_pr__nfet_01v8 W=1 L=1 nf=1
XMT t nb VSS VSS sky130_fd_pr__nfet_01v8 W=1 L=1 nf=1
XM1 a th t VSS sky130_fd_pr__nfet_01v8 W=2 L=1 nf=1
XM2 o vc t VSS sky130_fd_pr__nfet_01v8 W=2 L=1 nf=1
XM3 a a vdd vdd sky130_fd_pr__pfet_01v8 W=1 L=1 nf=1
XM4 o a vdd vdd sky130_fd_pr__pfet_01v8 W=1 L=1 nf=1
XP5 ob o vdd vdd sky130_fd_pr__pfet_01v8 W=1 L=0.15 nf=1
XN5 ob o VSS VSS sky130_fd_pr__nfet_01v8 W=0.42 L=0.15 nf=1
XP6 OUT ob vdd vdd sky130_fd_pr__pfet_01v8 W=1 L=0.15 nf=1
XN6 OUT ob VSS VSS sky130_fd_pr__nfet_01v8 W=0.42 L=0.15 nf=1
.ends DUT

* Baseline (Q8): RC relaxation oscillator - comparator with resistive hysteresis, VDD-ratio thresholds, temperature-compensated divider
* Author: baseline
.subckt DUT VSS OUT
XR1 OUT vc VSS sky130_fd_pr__res_xhigh_po W=0.35 L=44.533
XC1 vc VSS sky130_fd_pr__cap_mim_m3_1 W=31.623 L=31.623
XRA1 vdd th VSS sky130_fd_pr__res_xhigh_po W=0.35 L=58.553
XRA2 th VSS VSS sky130_fd_pr__res_xhigh_po W=0.35 L=73.233
XRF OUT rfm VSS sky130_fd_pr__res_xhigh_po W=0.35 L=156.032
XRFH rfm th VSS sky130_fd_pr__res_high_po W=0.35 L=148.485
XRB vdd nb VSS sky130_fd_pr__res_xhigh_po W=0.35 L=82.469
XMB nb nb VSS VSS sky130_fd_pr__nfet_01v8 W=1 L=1
XMT t nb VSS VSS sky130_fd_pr__nfet_01v8 W=1 L=1
XM1 a th t VSS sky130_fd_pr__nfet_01v8 W=2 L=1
XM2 o vc t VSS sky130_fd_pr__nfet_01v8 W=2 L=1
XM3 a a vdd vdd sky130_fd_pr__pfet_01v8 W=1 L=1
XM4 o a vdd vdd sky130_fd_pr__pfet_01v8 W=1 L=1
XMP5 ob o vdd vdd sky130_fd_pr__pfet_01v8 W=1 L=0.15
XMN5 ob o VSS VSS sky130_fd_pr__nfet_01v8 W=0.42 L=0.15
XMP6 OUT ob vdd vdd sky130_fd_pr__pfet_01v8 W=1 L=0.15
XMN6 OUT ob VSS VSS sky130_fd_pr__nfet_01v8 W=0.42 L=0.15
.ends DUT

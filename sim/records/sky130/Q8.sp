* Record (SKY130 Q8): 2-stage comparator relaxation oscillator with series-parallel 2nd-order TC timing and differential-TC hysteresis
* Author: Gemini Neon
.subckt DUT VSS OUT
XR1S OUT rmid VSS sky130_fd_pr__res_xhigh_po W=0.69 L=45
XR1A rmid vc VSS sky130_fd_pr__res_xhigh_po W=0.69 L=12
XR1B rmid vc VSS sky130_fd_pr__res_high_po W=0.69 L=554
XC1 vc VSS sky130_fd_pr__cap_mim_m3_1 W=40 L=40
XRA1 vdd th VSS sky130_fd_pr__res_high_po W=0.69 L=220
XRA2 th VSS VSS sky130_fd_pr__res_high_po W=0.69 L=250
XRF OUT th VSS sky130_fd_pr__res_xhigh_po W=0.69 L=68
XRB vdd nb VSS sky130_fd_pr__res_xhigh_po W=0.69 L=45
XMB nb nb VSS VSS sky130_fd_pr__nfet_01v8 W=1 L=0.5 nf=1
XMT t nb VSS VSS sky130_fd_pr__nfet_01v8 W=2 L=0.5 nf=1
XM1 a vc t VSS sky130_fd_pr__nfet_01v8 W=4 L=0.3 nf=1
XM2 o1 th t VSS sky130_fd_pr__nfet_01v8 W=4 L=0.3 nf=1
XM3 a a vdd vdd sky130_fd_pr__pfet_01v8 W=3 L=0.3 nf=1
XM4 o1 a vdd vdd sky130_fd_pr__pfet_01v8 W=3 L=0.3 nf=1
XM5 o2 o1 vdd vdd sky130_fd_pr__pfet_01v8 W=2 L=0.3 nf=1
XM6 o2 nb VSS VSS sky130_fd_pr__nfet_01v8 W=1 L=0.5 nf=1
XMP1 ob o2 vdd vdd sky130_fd_pr__pfet_01v8 W=2 L=0.15 nf=1
XMN1 ob o2 VSS VSS sky130_fd_pr__nfet_01v8 W=1 L=0.15 nf=1
XMP2 OUT ob vdd vdd sky130_fd_pr__pfet_01v8 W=8 L=0.15 nf=1
XMN2 OUT ob VSS VSS sky130_fd_pr__nfet_01v8 W=4 L=0.15 nf=1
.ends DUT

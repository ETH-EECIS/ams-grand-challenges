* Baseline: three-stage RC ring oscillator (xhigh-poly resistors, MIM capacitors)
.subckt DUT VSS OUT
XMP1 a1 OUT vdd vdd sky130_fd_pr__pfet_01v8 W=2 L=0.15
XMN1 a1 OUT VSS VSS sky130_fd_pr__nfet_01v8 W=2 L=0.15
XR1 a1 x1 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=10
XC1 x1 VSS sky130_fd_pr__cap_mim_m3_1 W=20 L=20
XMP2 a2 x1 vdd vdd sky130_fd_pr__pfet_01v8 W=2 L=0.15
XMN2 a2 x1 VSS VSS sky130_fd_pr__nfet_01v8 W=2 L=0.15
XR2 a2 x2 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=10
XC2 x2 VSS sky130_fd_pr__cap_mim_m3_1 W=20 L=20
XMP3 a3 x2 vdd vdd sky130_fd_pr__pfet_01v8 W=2 L=0.15
XMN3 a3 x2 VSS VSS sky130_fd_pr__nfet_01v8 W=2 L=0.15
XR3 a3 OUT VSS sky130_fd_pr__res_xhigh_po W=0.35 L=10
XC3 OUT VSS sky130_fd_pr__cap_mim_m3_1 W=20 L=20
.ends DUT

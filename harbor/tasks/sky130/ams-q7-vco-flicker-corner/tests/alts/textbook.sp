* Baseline: three-stage current-starved ring oscillator
.subckt DUT VSS VCTRL OUT
XMP1 a1 OUT vdd vdd sky130_fd_pr__pfet_01v8 W=2 L=0.15
XMN1 a1 OUT s1 VSS sky130_fd_pr__nfet_01v8 W=1 L=0.15
XMS1 s1 VCTRL VSS VSS sky130_fd_pr__nfet_01v8 W=2 L=0.15
XMP2 a2 a1 vdd vdd sky130_fd_pr__pfet_01v8 W=2 L=0.15
XMN2 a2 a1 s2 VSS sky130_fd_pr__nfet_01v8 W=1 L=0.15
XMS2 s2 VCTRL VSS VSS sky130_fd_pr__nfet_01v8 W=2 L=0.15
XMP3 OUT a2 vdd vdd sky130_fd_pr__pfet_01v8 W=2 L=0.15
XMN3 OUT a2 s3 VSS sky130_fd_pr__nfet_01v8 W=1 L=0.15
XMS3 s3 VCTRL VSS VSS sky130_fd_pr__nfet_01v8 W=2 L=0.15
.ends DUT

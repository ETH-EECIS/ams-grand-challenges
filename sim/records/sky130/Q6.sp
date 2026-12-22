* Record (SKY130 Q6): LC VCO with second-harmonic LC tail filters on both sides
* Author: Claude Opus 5.6
.subckt DUT VSS VCTRL OUT
L1 OUT b 6n
XMN1 OUT b sn VSS sky130_fd_pr__nfet_01v8 W=24 L=0.2 nf=6
XMP1 OUT b sp vdd sky130_fd_pr__pfet_01v8 W=90 L=0.15 nf=18
XMN2 b OUT sn VSS sky130_fd_pr__nfet_01v8 W=24 L=0.2 nf=6
XMP2 b OUT sp vdd sky130_fd_pr__pfet_01v8 W=90 L=0.15 nf=18
L2 sn VSS 1.4n
XCTN sn VSS sky130_fd_pr__cap_mim_m3_1 W=19.5 L=19.5
L3 sp vdd 1.4n
XCTP vdd sp sky130_fd_pr__cap_mim_m3_1 W=18.5 L=18.5
XC1 OUT VSS sky130_fd_pr__cap_mim_m3_1 W=22 L=22
XC2 b VSS sky130_fd_pr__cap_mim_m3_1 W=22.5 L=22.5
XV1 VCTRL OUT VCTRL VCTRL sky130_fd_pr__pfet_01v8 W=80 L=0.5 nf=16 mult=3 m=3
XV2 VCTRL b VCTRL VCTRL sky130_fd_pr__pfet_01v8 W=80 L=0.5 nf=16 mult=3 m=3
.ends DUT

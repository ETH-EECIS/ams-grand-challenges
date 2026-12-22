* Record (Q7): complementary cross-coupled LC VCO with second-harmonic LC tail filters at the NMOS and PMOS sources, which suppress flicker
* up-conversion
* Author: Claude Opus 5.6
.subckt DUT VSS VCTRL OUT
L1 OUT b 6.085n
XMN1 OUT b sn VSS sky130_fd_pr__nfet_01v8 W=22.457 L=0.15
XMP1 OUT b sp vdd sky130_fd_pr__pfet_01v8 W=68.42 L=0.15
XMN2 b OUT sn VSS sky130_fd_pr__nfet_01v8 W=22.457 L=0.15
XMP2 b OUT sp vdd sky130_fd_pr__pfet_01v8 W=68.42 L=0.15
L2 sn VSS 1.387n
XCTN sn VSS sky130_fd_pr__cap_mim_m3_1 W=19.623 L=19.623
L3 sp vdd 1.387n
XCTP vdd sp sky130_fd_pr__cap_mim_m3_1 W=18.9 L=18.9
XC1 OUT VSS sky130_fd_pr__cap_mim_m3_1 W=21.891 L=21.891
XC2 b VSS sky130_fd_pr__cap_mim_m3_1 W=22.217 L=22.217
XV1 VCTRL OUT VCTRL VCTRL sky130_fd_pr__pfet_01v8 W=80.374 L=0.5 mult=3 m=3
XV2 VCTRL b VCTRL VCTRL sky130_fd_pr__pfet_01v8 W=80.374 L=0.5 mult=3 m=3
.ends DUT

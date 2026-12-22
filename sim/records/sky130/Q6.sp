* Record (Q6): complementary cross-coupled LC VCO with second-harmonic tail filters - L2/CTN under the NMOS pair and L3/CTP above the
* PMOS pair replace the resistor tail, so the switching devices no longer load the tank; larger tank inductor (6 nH)
* Author: Claude Opus 5.6
.subckt DUT VSS VCTRL OUT
L1 OUT b 6n
XMN1 OUT b sn VSS sky130_fd_pr__nfet_01v8 W=20 L=0.15
XMN2 b OUT sn VSS sky130_fd_pr__nfet_01v8 W=20 L=0.15
XMP1 OUT b sp vdd sky130_fd_pr__pfet_01v8 W=60 L=0.15
XMP2 b OUT sp vdd sky130_fd_pr__pfet_01v8 W=60 L=0.15
L2 sn VSS 1.5n
XCTN sn VSS sky130_fd_pr__cap_mim_m3_1 W=21.213 L=21.213
L3 sp vdd 1.5n
XCTP vdd sp sky130_fd_pr__cap_mim_m3_1 W=20 L=20
XC1 OUT VSS sky130_fd_pr__cap_mim_m3_1 W=24.2 L=24.2
XC2 b VSS sky130_fd_pr__cap_mim_m3_1 W=24.2 L=25.2
XV1 VCTRL OUT VCTRL VCTRL sky130_fd_pr__pfet_01v8 W=250 L=0.5
XV2 VCTRL b VCTRL VCTRL sky130_fd_pr__pfet_01v8 W=250 L=0.5
.ends DUT

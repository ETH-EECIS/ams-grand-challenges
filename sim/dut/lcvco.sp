* Baseline (Q6, Q7): LC VCO with a poly-resistor tail: complementary cross-coupled pairs, one
* differential inductor (the bench gives it Q = 10 at 2.1 GHz), accumulation-mode PMOS varactors
* (gate on the tank, n-well and source/drain on VCTRL), MIM tank capacitors; C2 is a little larger so it starts.
* Author: baseline
.subckt DUT VSS VCTRL OUT
L1 OUT b 4n
XMN1 OUT b s VSS sky130_fd_pr__nfet_01v8 W=30 L=0.15 nf=6
XMN2 b OUT s VSS sky130_fd_pr__nfet_01v8 W=30 L=0.15 nf=6
XMP1 OUT b vdd vdd sky130_fd_pr__pfet_01v8 W=60 L=0.15 nf=12
XMP2 b OUT vdd vdd sky130_fd_pr__pfet_01v8 W=60 L=0.15 nf=12
XRT s VSS sky130_fd_pr__res_generic_po W=1.6 L=1
XC1 OUT VSS sky130_fd_pr__cap_mim_m3_1 W=32 L=32
XC2 b VSS sky130_fd_pr__cap_mim_m3_1 W=32 L=33
XV1 VCTRL OUT VCTRL VCTRL sky130_fd_pr__pfet_01v8 W=100 L=0.5 nf=20 mult=3 m=3
XV2 VCTRL b VCTRL VCTRL sky130_fd_pr__pfet_01v8 W=100 L=0.5 nf=20 mult=3 m=3
.ends DUT

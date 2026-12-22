* Memory mutant of Q1c/Q2c: the first baseline. It settles within 2 % when the input repeats, because the output keeps the last
* sample, and fails when the input changes sign between cycles.
.subckt DUT VSS CLK INP INN OUTP OUTN
XMBN nb nb VSS VSS sky130_fd_pr__nfet_01v8 W=4 L=0.5
XRB vdd nb VSS sky130_fd_pr__res_xhigh_po W=0.35 L=9
XMT1 t1 nb VSS VSS sky130_fd_pr__nfet_01v8 W=40 L=0.5
XMN1 n1n INP t1 VSS sky130_fd_pr__nfet_01v8 W=60 L=0.3
XMN2 n1p INN t1 VSS sky130_fd_pr__nfet_01v8 W=60 L=0.3
XMP1 n1n cm1 vdd vdd sky130_fd_pr__pfet_01v8 W=60 L=0.3
XMP2 n1p cm1 vdd vdd sky130_fd_pr__pfet_01v8 W=60 L=0.3
XR1A n1n cm1 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=30
XR1B n1p cm1 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=30
XMP3 OUTP n1n vdd vdd sky130_fd_pr__pfet_01v8 W=120 L=0.3
XMP4 OUTN n1p vdd vdd sky130_fd_pr__pfet_01v8 W=120 L=0.3
XMN3 OUTP cm2 VSS VSS sky130_fd_pr__nfet_01v8 W=12 L=0.5
XMN4 OUTN cm2 VSS VSS sky130_fd_pr__nfet_01v8 W=12 L=0.5
XR2A OUTP cm2 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=30
XR2B OUTN cm2 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=30
XC2A OUTP cm2 sky130_fd_pr__cap_mim_m3_1 W=4 L=4
XC2B OUTN cm2 sky130_fd_pr__cap_mim_m3_1 W=4 L=4
XCM1 OUTP mz1 sky130_fd_pr__cap_mim_m3_1 W=5.5 L=5.5
XRZ1 mz1 n1n VSS sky130_fd_pr__res_high_po W=0.35 L=0.8
XCM2 OUTN mz2 sky130_fd_pr__cap_mim_m3_1 W=5.5 L=5.5
XRZ2 mz2 n1p VSS sky130_fd_pr__res_high_po W=0.35 L=0.8
XMRST OUTP CLK OUTN vdd sky130_fd_pr__pfet_01v8 W=4 L=0.15
.ends DUT

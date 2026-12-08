* Baseline (Q1c, Q2c): clock-gated fully-differential current-reuse OTA with resistive CMFB and reset equalizer
* Bias turns on during CLK high (amplify) and shuts off during CLK low (sample/reset); outputs equalise during reset.
.subckt DUT VSS CLK INP INN OUTP OUTN
XMPB pb pb vdd vdd sky130_fd_pr__pfet_01v8 W=4 L=0.5
XRB pb b_en VSS sky130_fd_pr__res_xhigh_po W=0.35 L=10
XMSW b_en CLK VSS VSS sky130_fd_pr__nfet_01v8 W=2 L=0.15
XMP_OFF pb CLK vdd vdd sky130_fd_pr__pfet_01v8 W=2 L=0.15
XMPT tp pb vdd vdd sky130_fd_pr__pfet_01v8 W=40 L=0.5
XMP1 OUTN INP tp vdd sky130_fd_pr__pfet_01v8_lvt W=80 L=0.5
XMP2 OUTP INN tp vdd sky130_fd_pr__pfet_01v8_lvt W=80 L=0.5
XMN1 OUTN INP tn VSS sky130_fd_pr__nfet_01v8 W=40 L=0.5
XMN2 OUTP INN tn VSS sky130_fd_pr__nfet_01v8 W=40 L=0.5
XRCM1 OUTP cm_s VSS sky130_fd_pr__res_xhigh_po W=0.35 L=30
XRCM2 OUTN cm_s VSS sky130_fd_pr__res_xhigh_po W=0.35 L=30
XMNT tn cm_s VSS VSS sky130_fd_pr__nfet_01v8 W=12 L=0.5
XMRST OUTP CLK OUTN vdd sky130_fd_pr__pfet_01v8 W=4 L=0.15
.ends DUT

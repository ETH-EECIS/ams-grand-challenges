* Baseline (Q1, Q2): current-reuse OTA - stacked PMOS and NMOS input pairs share one bias current
* Author: baseline
.subckt DUT VSS INP INN OUT IB
XMB IB IB VSS VSS sky130_fd_pr__nfet_01v8 W=2 L=1
XMN3 pd IB VSS VSS sky130_fd_pr__nfet_01v8 W=0.42 L=1
XMPD pd pd vdd vdd sky130_fd_pr__pfet_01v8_lvt W=1 L=1
XMPT tp pd vdd vdd sky130_fd_pr__pfet_01v8_lvt W=84 L=1
XMP1 x INP tp vdd sky130_fd_pr__pfet_01v8_lvt W=240 L=3
XMP2 OUT INN tp vdd sky130_fd_pr__pfet_01v8_lvt W=240 L=3
XMN1 x INP tn VSS sky130_fd_pr__nfet_01v8 W=240 L=3
XMN2 OUT INN tn VSS sky130_fd_pr__nfet_01v8 W=240 L=3
XMNT tn x VSS VSS sky130_fd_pr__nfet_01v8 W=16 L=1
.ends DUT

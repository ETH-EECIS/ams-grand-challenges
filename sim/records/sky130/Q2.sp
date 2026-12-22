* Record (Q2): current-reuse OTA (baseline topology) resized for noise x power - wider NMOS pair, higher bias current to dilute the fixed IB
* Author: Claude Opus 5.6
.subckt DUT VSS INP INN OUT IB
XMB IB IB VSS VSS sky130_fd_pr__nfet_01v8 W=2 L=1
XMN3 pd IB VSS VSS sky130_fd_pr__nfet_01v8 W=0.42 L=1
XMPD pd pd vdd vdd sky130_fd_pr__pfet_01v8_lvt W=1 L=1
XMPT tp pd vdd vdd sky130_fd_pr__pfet_01v8_lvt W=110.124 L=1
XMP1 x INP tp vdd sky130_fd_pr__pfet_01v8_lvt W=74.414 L=2.998 mult=3 m=3
XMN1 x INP tn VSS sky130_fd_pr__nfet_01v8 W=81.925 L=2.907 mult=5 m=5
XMP2 OUT INN tp vdd sky130_fd_pr__pfet_01v8_lvt W=74.414 L=2.998 mult=3 m=3
XMN2 OUT INN tn VSS sky130_fd_pr__nfet_01v8 W=81.925 L=2.907 mult=5 m=5
XMNT tn x VSS VSS sky130_fd_pr__nfet_01v8 W=12.093 L=0.899
.ends DUT

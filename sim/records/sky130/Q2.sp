* Record (SKY130 Q2): current-reuse OTA with cascodes on the PMOS input pair
* Author: Claude Opus 5.6
.subckt DUT VSS INP INN OUT IB
XMB IB IB VSS VSS sky130_fd_pr__nfet_01v8 W=2 L=1 nf=1
XMN3 pd IB VSS VSS sky130_fd_pr__nfet_01v8 W=0.6 L=1 nf=1
XMPD pd pd vdd vdd sky130_fd_pr__pfet_01v8_lvt W=1 L=1 nf=1
XMPT tp pd vdd vdd sky130_fd_pr__pfet_01v8_lvt W=100 L=1 nf=20
XMP1 dp1 INP tp vdd sky130_fd_pr__pfet_01v8_lvt W=100 L=4 nf=20 mult=6 m=6
XMN1 x INP tn VSS sky130_fd_pr__nfet_01v8 W=100 L=2 nf=20 mult=5 m=5
XMC1 x vb dp1 vdd sky130_fd_pr__pfet_01v8_lvt W=70 L=0.4 nf=14
XMP2 dp2 INN tp vdd sky130_fd_pr__pfet_01v8_lvt W=100 L=4 nf=20 mult=6 m=6
XMN2 OUT INN tn VSS sky130_fd_pr__nfet_01v8 W=100 L=2 nf=20 mult=5 m=5
XMC2 OUT vb dp2 vdd sky130_fd_pr__pfet_01v8_lvt W=70 L=0.4 nf=14
XMNT tn x VSS VSS sky130_fd_pr__nfet_01v8 W=7 L=0.7 nf=2
XRA1 vdd ra1 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=150
XRA2 ra1 ra2 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=150
XRA3 ra2 vb VSS sky130_fd_pr__res_xhigh_po W=0.35 L=150
XRB1 vb rb1 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=150
XRB2 rb1 VSS VSS sky130_fd_pr__res_xhigh_po W=0.35 L=150
.ends DUT

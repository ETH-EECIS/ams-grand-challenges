* Baseline (Q1, Q2): folded-cascode OTA with wide-swing NMOS cascode mirror at 1.8 V
* Author: baseline
.subckt DUT VSS INP INN OUT IB
XMB IB IB VSS VSS sky130_fd_pr__nfet_01v8 W=2 L=1 nf=1
XMT t IB VSS VSS sky130_fd_pr__nfet_01v8 W=2 L=1 nf=1 mult=20 m=20
XMN1 p1 INP t VSS sky130_fd_pr__nfet_01v8 W=80 L=0.4 nf=16 mult=3 m=3
XMN2 p2 INN t VSS sky130_fd_pr__nfet_01v8 W=80 L=0.4 nf=16 mult=3 m=3
XMNB1 pb IB VSS VSS sky130_fd_pr__nfet_01v8 W=2 L=1 nf=1
XMPB1 pb pb vdd vdd sky130_fd_pr__pfet_01v8 W=2.5 L=1 nf=1
XMP1 p1 pb vdd vdd sky130_fd_pr__pfet_01v8 W=2.5 L=1 nf=1 mult=12 m=12
XMP2 p2 pb vdd vdd sky130_fd_pr__pfet_01v8 W=2.5 L=1 nf=1 mult=12 m=12
XMNB2 pbc IB VSS VSS sky130_fd_pr__nfet_01v8 W=2 L=1 nf=1
XMPB2 pbc pbc vdd vdd sky130_fd_pr__pfet_01v8 W=0.8 L=2 nf=1
XMPC1 n1 pbc p1 vdd sky130_fd_pr__pfet_01v8 W=18 L=0.5 nf=4
XMPC2 OUT pbc p2 vdd sky130_fd_pr__pfet_01v8 W=18 L=0.5 nf=4
XMNCB nbc nbc VSS VSS sky130_fd_pr__nfet_01v8 W=1 L=2 nf=1
XMPNB nbc pb vdd vdd sky130_fd_pr__pfet_01v8 W=2.5 L=1 nf=1
XMN3 n1 nbc s1 VSS sky130_fd_pr__nfet_01v8 W=3 L=0.2 nf=1
XMN4 OUT nbc s2 VSS sky130_fd_pr__nfet_01v8 W=3 L=0.2 nf=1
XMN5 s1 n1 VSS VSS sky130_fd_pr__nfet_01v8 W=3.5 L=0.3 nf=1
XMN6 s2 n1 VSS VSS sky130_fd_pr__nfet_01v8 W=3.5 L=0.3 nf=1
.ends DUT

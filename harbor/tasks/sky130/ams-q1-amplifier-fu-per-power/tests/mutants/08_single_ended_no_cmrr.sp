.subckt DUT VSS INP INN OUT IB
XMB IB IB VSS VSS sky130_fd_pr__nfet_01v8 W=2 L=1
XMP OUT INP vdd vdd sky130_fd_pr__pfet_01v8 W=20 L=1
XMN OUT INP VSS VSS sky130_fd_pr__nfet_01v8 W=10 L=1
.ends DUT

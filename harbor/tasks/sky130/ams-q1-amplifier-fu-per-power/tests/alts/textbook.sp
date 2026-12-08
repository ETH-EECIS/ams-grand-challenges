* Baseline: five-transistor OTA (NMOS pair, PMOS mirror, NMOS tail mirrored 10:1 from the 1 uA IB)
.subckt DUT VSS INP INN OUT IB
XM1 a INP t VSS sky130_fd_pr__nfet_01v8 W=8 L=1
XM2 OUT INN t VSS sky130_fd_pr__nfet_01v8 W=8 L=1
XM3 a a vdd vdd sky130_fd_pr__pfet_01v8 W=4 L=1
XM4 OUT a vdd vdd sky130_fd_pr__pfet_01v8 W=4 L=1
XM5 t IB VSS VSS sky130_fd_pr__nfet_01v8 W=20 L=1
XMB IB IB VSS VSS sky130_fd_pr__nfet_01v8 W=2 L=1
.ends DUT

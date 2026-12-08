* Baseline: sampling phase detector - REF samples the VCO sine on OSC onto CS, M2 turns the held voltage into current
.subckt DUT VSS REF OSC OUT IB
XMS OSC REF s VSS sky130_fd_pr__nfet_01v8 W=1 L=0.15
XCS s VSS sky130_fd_pr__cap_mim_m3_1 W=10 L=10
XM2 OUT s VSS VSS sky130_fd_pr__nfet_01v8 W=2 L=1
XM3 OUT IB vdd vdd sky130_fd_pr__pfet_01v8 W=4 L=1
XMB IB IB vdd vdd sky130_fd_pr__pfet_01v8 W=4 L=1
.ends DUT

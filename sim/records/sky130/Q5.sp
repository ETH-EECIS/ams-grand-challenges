* Record (Q5): sampling phase detector with a gated differential readout - REF samples the VCO sine on CS (~270 fF); a PMOS pair
* in weak inversion compares the held voltage with OUT (0.9 V) and an NMOS mirror returns the difference; MG turns the pair off while REF tracks
* Author: Claude Opus 5.6
.subckt DUT VSS REF OSC OUT IB
XMS OSC REF s VSS sky130_fd_pr__nfet_01v8 W=3 L=0.15
XCS s VSS sky130_fd_pr__cap_mim_m3_1 W=11.619 L=11.619
XMB IB IB vdd vdd sky130_fd_pr__pfet_01v8 W=4 L=1
XMT t IB vdd vdd sky130_fd_pr__pfet_01v8 W=4 L=1 mult=3 m=3
XMG u REF t vdd sky130_fd_pr__pfet_01v8 W=6 L=0.15
XM1 x s u vdd sky130_fd_pr__pfet_01v8_lvt W=10 L=0.35
XM2 OUT OUT u vdd sky130_fd_pr__pfet_01v8_lvt W=10 L=0.35
XM3 x x VSS VSS sky130_fd_pr__nfet_01v8 W=4 L=4
XM4 OUT x VSS VSS sky130_fd_pr__nfet_01v8 W=4 L=4
.ends DUT

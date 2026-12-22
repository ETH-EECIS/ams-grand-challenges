* Record (SKY130 Q1): three-stage amplifier, diode plus cross-coupled loads of unit transistors, push-pull output
* Author: Claude Opus 5.6
.subckt DUT VSS INP INN OUT IB
XM1 a1 INP IB vdd sky130_fd_pr__pfet_01v8_lvt W=20 L=0.4 nf=4
XM2 b1 INN IB vdd sky130_fd_pr__pfet_01v8_lvt W=20 L=0.4 nf=4
XM3A a1 a1 VSS VSS sky130_fd_pr__nfet_01v8 W=1 L=0.5 nf=1 mult=2 m=2
XM4A a1 b1 VSS VSS sky130_fd_pr__nfet_01v8 W=1 L=0.5 nf=1
XM3B b1 b1 VSS VSS sky130_fd_pr__nfet_01v8 W=1 L=0.5 nf=1 mult=2 m=2
XM4B b1 a1 VSS VSS sky130_fd_pr__nfet_01v8 W=1 L=0.5 nf=1
XM5A a2 a1 VSS VSS sky130_fd_pr__nfet_01v8 W=1 L=0.5 nf=1 mult=3 m=3
XM5B b2 b1 VSS VSS sky130_fd_pr__nfet_01v8 W=1 L=0.5 nf=1 mult=3 m=3
XM7A a2 a2 vdd vdd sky130_fd_pr__pfet_01v8 W=0.8 L=0.3 nf=1 mult=3 m=3
XM8A a2 b2 vdd vdd sky130_fd_pr__pfet_01v8 W=0.8 L=0.3 nf=1
XM7B b2 b2 vdd vdd sky130_fd_pr__pfet_01v8 W=0.8 L=0.3 nf=1 mult=3 m=3
XM8B b2 a2 vdd vdd sky130_fd_pr__pfet_01v8 W=0.8 L=0.3 nf=1
XM9 OUT b2 vdd vdd sky130_fd_pr__pfet_01v8 W=0.8 L=0.3 nf=1 mult=8 m=8
XM10 OUT a1 VSS VSS sky130_fd_pr__nfet_01v8 W=1 L=0.5 nf=1 mult=6 m=6
.ends DUT

* Record (Q1): three-stage amplifier with the dominant pole at OUT - IB is the tail of the PMOS input pair; two low-gain wideband stages with
* diode plus cross-coupled loads (gain set by width ratios, no resistors) drive a push-pull output
* Author: Claude Opus 5.6
.subckt DUT VSS INP INN OUT IB
XM1 a1 INP IB vdd pfet_03v3 w=9.21u l=0.455u m=1
XM2 b1 INN IB vdd pfet_03v3 w=9.21u l=0.455u m=1
XM3A a1 a1 VSS VSS nfet_03v3 w=3.37u l=0.59u m=1
XM4A a1 b1 VSS VSS nfet_03v3 w=1.01u l=0.59u m=1
XM3B b1 b1 VSS VSS nfet_03v3 w=3.37u l=0.59u m=1
XM4B b1 a1 VSS VSS nfet_03v3 w=1.01u l=0.59u m=1
XM5A a2 a1 VSS VSS nfet_03v3 w=4.38u l=0.59u m=1
XM5B b2 b1 VSS VSS nfet_03v3 w=4.38u l=0.59u m=1
XM7A a2 a2 vdd vdd pfet_03v3 w=1.59u l=0.465u m=1
XM8A a2 b2 vdd vdd pfet_03v3 w=0.324u l=0.465u m=1
XM7B b2 b2 vdd vdd pfet_03v3 w=1.59u l=0.465u m=1
XM8B b2 a2 vdd vdd pfet_03v3 w=0.324u l=0.465u m=1
XM9 OUT b2 vdd vdd pfet_03v3 w=1.92u l=0.465u m=3
XM10 OUT a1 VSS VSS nfet_03v3 w=4.38u l=0.59u m=3
.ends DUT

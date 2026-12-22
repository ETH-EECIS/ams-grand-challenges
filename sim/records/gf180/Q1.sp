* Record (GF180MCU Q1): three-stage amplifier, diode plus cross-coupled loads of unit transistors, push-pull output
* Author: Claude Opus 5.6
.subckt DUT VSS INP INN OUT IB
XM1 a1 INP IB vdd pfet_03v3 w=10u l=0.3u nf=2 m=1
XM2 b1 INN IB vdd pfet_03v3 w=10u l=0.3u nf=2 m=1
XM3A a1 a1 VSS VSS nfet_03v3 w=0.4u l=0.5u nf=1 m=3
XM4A a1 b1 VSS VSS nfet_03v3 w=0.4u l=0.5u nf=1 m=1
XM3B b1 b1 VSS VSS nfet_03v3 w=0.4u l=0.5u nf=1 m=3
XM4B b1 a1 VSS VSS nfet_03v3 w=0.4u l=0.5u nf=1 m=1
XM5A a2 a1 VSS VSS nfet_03v3 w=0.4u l=0.5u nf=1 m=4
XM5B b2 b1 VSS VSS nfet_03v3 w=0.4u l=0.5u nf=1 m=4
XM7A a2 a2 vdd vdd pfet_03v3 w=0.4u l=0.3u nf=1 m=3
XM8A a2 b2 vdd vdd pfet_03v3 w=0.4u l=0.3u nf=1 m=1
XM7B b2 b2 vdd vdd pfet_03v3 w=0.4u l=0.3u nf=1 m=3
XM8B b2 a2 vdd vdd pfet_03v3 w=0.4u l=0.3u nf=1 m=1
XM9 OUT b2 vdd vdd pfet_03v3 w=0.4u l=0.3u nf=1 m=14
XM10 OUT a1 VSS VSS nfet_03v3 w=0.4u l=0.5u nf=1 m=14
.ends DUT

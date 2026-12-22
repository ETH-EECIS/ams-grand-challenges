* Record (IHP SG13G2 Q1): three-stage amplifier, diode plus cross-coupled loads of unit transistors, push-pull output
* Author: Claude Opus 5.6
.subckt DUT VSS INP INN OUT IB
XM1 a1 INP IB vdd sg13_lv_pmos w=6u l=0.2u ng=2 m=1
XM2 b1 INN IB vdd sg13_lv_pmos w=6u l=0.2u ng=2 m=1
XM3A a1 a1 VSS VSS sg13_lv_nmos w=0.4u l=0.8u ng=1 m=2
XM4A a1 b1 VSS VSS sg13_lv_nmos w=0.4u l=0.8u ng=1 m=1
XM3B b1 b1 VSS VSS sg13_lv_nmos w=0.4u l=0.8u ng=1 m=2
XM4B b1 a1 VSS VSS sg13_lv_nmos w=0.4u l=0.8u ng=1 m=1
XM5A a2 a1 VSS VSS sg13_lv_nmos w=0.4u l=0.8u ng=1 m=3
XM5B b2 b1 VSS VSS sg13_lv_nmos w=0.4u l=0.8u ng=1 m=3
XM7A a2 a2 vdd vdd sg13_lv_pmos w=0.4u l=0.3u ng=1 m=2
XM8A a2 b2 vdd vdd sg13_lv_pmos w=0.4u l=0.3u ng=1 m=1
XM7B b2 b2 vdd vdd sg13_lv_pmos w=0.4u l=0.3u ng=1 m=2
XM8B b2 a2 vdd vdd sg13_lv_pmos w=0.4u l=0.3u ng=1 m=1
XM9 OUT b2 vdd vdd sg13_lv_pmos w=0.4u l=0.3u ng=1 m=4
XM10 OUT a1 VSS VSS sg13_lv_nmos w=0.4u l=0.8u ng=1 m=4
.ends DUT

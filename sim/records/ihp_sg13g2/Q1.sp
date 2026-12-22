* Record (Q1): three-stage amplifier with the dominant pole at OUT - IB is the tail of the PMOS input pair; two low-gain wideband stages with
* diode plus cross-coupled loads (gain set by width ratios, no resistors) drive a push-pull output
* Author: Claude Opus 5.6
.subckt DUT VSS INP INN OUT IB
XM1 a1 INP IB vdd sg13_lv_pmos w=5.68u l=0.228u ng=2 m=1
XM2 b1 INN IB vdd sg13_lv_pmos w=5.68u l=0.228u ng=2 m=1
XM3A a1 a1 VSS VSS sg13_lv_nmos w=0.645u l=0.871u ng=1 m=1
XM4A a1 b1 VSS VSS sg13_lv_nmos w=0.294u l=0.871u ng=1 m=1
XM3B b1 b1 VSS VSS sg13_lv_nmos w=0.645u l=0.871u ng=1 m=1
XM4B b1 a1 VSS VSS sg13_lv_nmos w=0.294u l=0.871u ng=1 m=1
XM5A a2 a1 VSS VSS sg13_lv_nmos w=0.939u l=0.871u ng=1 m=1
XM5B b2 b1 VSS VSS sg13_lv_nmos w=0.939u l=0.871u ng=1 m=1
XM7A a2 a2 vdd vdd sg13_lv_pmos w=1.42u l=0.349u ng=1 m=1
XM8A a2 b2 vdd vdd sg13_lv_pmos w=0.773u l=0.349u ng=1 m=1
XM7B b2 b2 vdd vdd sg13_lv_pmos w=1.42u l=0.349u ng=1 m=1
XM8B b2 a2 vdd vdd sg13_lv_pmos w=0.773u l=0.349u ng=1 m=1
XM9 OUT b2 vdd vdd sg13_lv_pmos w=2.2u l=0.349u ng=1 m=1
XM10 OUT a1 VSS VSS sg13_lv_nmos w=0.939u l=0.871u ng=1 m=1
.ends DUT

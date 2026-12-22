* Baseline (IHP SG13G2 Q4): StrongARM latch sized for noise x energy at 1.2 V
* Author: baseline
.subckt DUT VSS CLK INP INN OUTP OUTN
XM7 t CLK VSS VSS sg13_lv_nmos w=2u l=0.13u ng=1 m=1
XM1 p INP t VSS sg13_lv_nmos w=18u l=0.13u ng=4 m=1
XM2 q INN t VSS sg13_lv_nmos w=18u l=0.13u ng=4 m=1
XM3 OUTN OUTP p VSS sg13_lv_nmos w=4u l=0.13u ng=1 m=1
XM4 OUTP OUTN q VSS sg13_lv_nmos w=4u l=0.13u ng=1 m=1
XM5 OUTN OUTP vdd vdd sg13_lv_pmos w=1u l=0.13u ng=1 m=1
XM6 OUTP OUTN vdd vdd sg13_lv_pmos w=1u l=0.13u ng=1 m=1
XMS1 OUTN CLK vdd vdd sg13_lv_pmos w=0.6u l=0.13u ng=1 m=1
XMS2 OUTP CLK vdd vdd sg13_lv_pmos w=0.6u l=0.13u ng=1 m=1
XMS3 p CLK vdd vdd sg13_lv_pmos w=0.6u l=0.13u ng=1 m=1
XMS4 q CLK vdd vdd sg13_lv_pmos w=0.6u l=0.13u ng=1 m=1
.ends DUT

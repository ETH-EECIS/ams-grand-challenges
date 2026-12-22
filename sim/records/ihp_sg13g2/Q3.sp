* Record (Q3): StrongARM latch (baseline topology) resized for delay x energy
* Author: Claude Opus 5.6
.subckt DUT VSS CLK INP INN OUTP OUTN
XM7 t CLK VSS VSS sg13_lv_nmos w=2.4u l=0.13u ng=1 m=1
XM1A p INP t VSS sg13_lv_nmos w=5.06u l=0.13u ng=2 m=1
XM3A OUTN OUTP p VSS sg13_lv_nmos w=0.639u l=0.13u ng=1 m=1
XM5A OUTN OUTP vdd vdd sg13_lv_pmos w=0.638u l=0.13u ng=1 m=1
XMS1A OUTN CLK vdd vdd sg13_lv_pmos w=0.31u l=0.13u ng=1 m=1
XMS3A p CLK vdd vdd sg13_lv_pmos w=0.302u l=0.13u ng=1 m=1
XM1B q INN t VSS sg13_lv_nmos w=5.06u l=0.13u ng=2 m=1
XM3B OUTP OUTN q VSS sg13_lv_nmos w=0.639u l=0.13u ng=1 m=1
XM5B OUTP OUTN vdd vdd sg13_lv_pmos w=0.638u l=0.13u ng=1 m=1
XMS1B OUTP CLK vdd vdd sg13_lv_pmos w=0.31u l=0.13u ng=1 m=1
XMS3B q CLK vdd vdd sg13_lv_pmos w=0.302u l=0.13u ng=1 m=1
.ends DUT

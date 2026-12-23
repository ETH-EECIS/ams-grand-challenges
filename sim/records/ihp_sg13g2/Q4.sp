* Record (IHP SG13G2 Q4): PMOS-reservoir complementary current-reuse StrongARM comparator
* Author: Gemini Neon
.subckt DUT VSS CLK INP INN OUTP OUTN
XCP vp vdd cap_cmim w=2u l=2u m=1
XMRP vp CLK vdd vdd sg13_lv_pmos w=2u l=0.13u ng=1 m=1
XMT t CLK VSS VSS sg13_lv_nmos w=2.5u l=0.13u ng=1 m=1
XMN1 p INP t VSS sg13_lv_nmos w=18u l=0.13u ng=4 m=1
XMN2 q INN t VSS sg13_lv_nmos w=18u l=0.13u ng=4 m=1
XMP1 p INP vp vdd sg13_lv_pmos w=6u l=0.13u ng=1 m=1
XMP2 q INN vp vdd sg13_lv_pmos w=6u l=0.13u ng=1 m=1
XM3 OUTN OUTP p VSS sg13_lv_nmos w=3u l=0.13u ng=1 m=1
XM4 OUTP OUTN q VSS sg13_lv_nmos w=3u l=0.13u ng=1 m=1
XM5 OUTN OUTP vdd vdd sg13_lv_pmos w=0.8u l=0.13u ng=1 m=1
XM6 OUTP OUTN vdd vdd sg13_lv_pmos w=0.8u l=0.13u ng=1 m=1
XMS1 OUTN CLK vdd vdd sg13_lv_pmos w=0.4u l=0.13u ng=1 m=1
XMS2 OUTP CLK vdd vdd sg13_lv_pmos w=0.4u l=0.13u ng=1 m=1
XMS3 p CLK vdd vdd sg13_lv_pmos w=0.4u l=0.13u ng=1 m=1
XMS4 q CLK vdd vdd sg13_lv_pmos w=0.4u l=0.13u ng=1 m=1
.ends DUT

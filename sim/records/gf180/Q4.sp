* Record (GF180MCU Q4): PMOS-reservoir complementary current-reuse StrongARM comparator
* Author: Gemini Neon
.subckt DUT VSS CLK INP INN OUTP OUTN
XCP vp vdd cap_mim_2f0_m4m5_noshield c_width=5u c_length=5u m=1
XMRP vp CLK vdd vdd pfet_03v3 w=3u l=0.28u nf=1 m=1
XMT t CLK VSS VSS nfet_03v3 w=1.5u l=0.28u nf=1 m=1
XMN1 p INP t VSS nfet_03v3 w=12u l=0.28u nf=2 m=1
XMN2 q INN t VSS nfet_03v3 w=12u l=0.28u nf=2 m=1
XMP1 p INP vp vdd pfet_03v3 w=6u l=0.28u nf=1 m=1
XMP2 q INN vp vdd pfet_03v3 w=6u l=0.28u nf=1 m=1
XM3 OUTN OUTP p VSS nfet_03v3 w=2.5u l=0.28u nf=1 m=1
XM4 OUTP OUTN q VSS nfet_03v3 w=2.5u l=0.28u nf=1 m=1
XM5 OUTN OUTP vdd vdd pfet_03v3 w=1u l=0.28u nf=1 m=1
XM6 OUTP OUTN vdd vdd pfet_03v3 w=1u l=0.28u nf=1 m=1
XMS1 OUTN CLK vdd vdd pfet_03v3 w=0.8u l=0.28u nf=1 m=1
XMS2 OUTP CLK vdd vdd pfet_03v3 w=0.8u l=0.28u nf=1 m=1
XMS3 p CLK vdd vdd pfet_03v3 w=0.8u l=0.28u nf=1 m=1
XMS4 q CLK vdd vdd pfet_03v3 w=0.8u l=0.28u nf=1 m=1
.ends DUT

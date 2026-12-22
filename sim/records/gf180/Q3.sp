* Record (Q3): StrongARM latch (baseline topology) resized for delay x energy
* Author: Claude Opus 5.6
.subckt DUT VSS CLK INP INN OUTP OUTN
XM7 t CLK VSS VSS nfet_03v3 w=1.51u l=0.28u m=1
XM1A p INP t VSS nfet_03v3 w=2.87u l=0.28u m=1
XM3A OUTN OUTP p VSS nfet_03v3 w=0.917u l=0.28u m=1
XM5A OUTN OUTP vdd vdd pfet_03v3 w=0.399u l=0.28u m=1
XMS1A OUTN CLK vdd vdd pfet_03v3 w=0.455u l=0.28u m=1
XMS3A p CLK vdd vdd pfet_03v3 w=0.3u l=0.28u m=1
XM1B q INN t VSS nfet_03v3 w=2.87u l=0.28u m=1
XM3B OUTP OUTN q VSS nfet_03v3 w=0.917u l=0.28u m=1
XM5B OUTP OUTN vdd vdd pfet_03v3 w=0.399u l=0.28u m=1
XMS1B OUTP CLK vdd vdd pfet_03v3 w=0.455u l=0.28u m=1
XMS3B q CLK vdd vdd pfet_03v3 w=0.3u l=0.28u m=1
.ends DUT

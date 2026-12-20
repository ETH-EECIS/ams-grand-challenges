* Baseline (GF180MCU Q3): StrongARM latch sized for delay x energy at 3.3 V
* Author: baseline
.subckt DUT VSS CLK INP INN OUTP OUTN
XM7 t CLK VSS VSS nfet_03v3 w=2u l=0.28u m=1
XM1 p INP t VSS nfet_03v3 w=4u l=0.28u m=1
XM2 q INN t VSS nfet_03v3 w=4u l=0.28u m=1
XM3 OUTN OUTP p VSS nfet_03v3 w=1u l=0.28u m=1
XM4 OUTP OUTN q VSS nfet_03v3 w=1u l=0.28u m=1
XM5 OUTN OUTP vdd vdd pfet_03v3 w=1u l=0.28u m=1
XM6 OUTP OUTN vdd vdd pfet_03v3 w=1u l=0.28u m=1
XMS1 OUTN CLK vdd vdd pfet_03v3 w=0.5u l=0.28u m=1
XMS2 OUTP CLK vdd vdd pfet_03v3 w=0.5u l=0.28u m=1
XMS3 p CLK vdd vdd pfet_03v3 w=0.5u l=0.28u m=1
XMS4 q CLK vdd vdd pfet_03v3 w=0.5u l=0.28u m=1
.ends DUT

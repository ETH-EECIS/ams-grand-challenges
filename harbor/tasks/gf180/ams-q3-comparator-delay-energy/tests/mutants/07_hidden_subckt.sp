.subckt helper a b
XMH a b VSS VSS nfet_03v3 w=1u l=0.28u m=1
.ends helper
.subckt DUT VSS CLK INP INN OUTP OUTN
XH1 OUTP VSS helper
.ends DUT

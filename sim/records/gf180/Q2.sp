* Record (Q2): current-reuse OTA - stacked PMOS and NMOS input pairs share one bias current
* Author: Claude Opus 5.6
.subckt DUT VSS INP INN OUT IB
XMB IB IB VSS VSS nfet_03v3 w=2u l=1u m=1
XMN3 pd IB VSS VSS nfet_03v3 w=0.302u l=1u m=1
XMPD pd pd vdd vdd pfet_03v3 w=1u l=1u m=1
XMPT tp pd vdd vdd pfet_03v3 w=57.9u l=1u m=2
XMP1 x INP tp vdd pfet_03v3 w=77.7u l=0.391u m=1
XMN1 x INP tn VSS nfet_03v3 w=51.5u l=0.483u m=2
XMP2 OUT INN tp vdd pfet_03v3 w=77.7u l=0.391u m=1
XMN2 OUT INN tn VSS nfet_03v3 w=51.5u l=0.483u m=2
XMNT tn x VSS VSS nfet_03v3 w=2.5u l=1.38u m=1
.ends DUT

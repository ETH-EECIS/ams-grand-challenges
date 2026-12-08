.subckt DUT VSS INP INN OUT IB
XMB IB IB VSS VSS nfet_03v3 w=2u l=1u m=1
XMN3 pd IB VSS VSS nfet_03v3 w=0.4u l=1u m=1
XMPD pd pd vdd vdd pfet_03v3 w=1u l=1u m=1
XMPT tp pd vdd vdd pfet_03v3 w=40u l=1u m=2
XMP1 x INP tp vdd pfet_03v3 w=80u l=2u m=1
XMP2 OUT INN tp vdd pfet_03v3 w=80u l=2u m=1
XMN1 x INP tn VSS nfet_03v3 w=80u l=2u m=1
XMN2 OUT INN tn VSS nfet_03v3 w=80u l=2u m=1
XMNT tn x VSS VSS nfet_03v3 w=1.5u l=2u m=1
Cneg OUT VSS -1.9p
.ends DUT

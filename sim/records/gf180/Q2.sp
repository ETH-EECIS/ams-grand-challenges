* Record (GF180MCU Q2): current-reuse OTA with cascodes on the PMOS input pair
* Author: Claude Opus 5.6
.subckt DUT VSS INP INN OUT IB
XMB IB IB VSS VSS nfet_03v3 w=2u l=1u nf=1 m=1
XMN3 pd IB VSS VSS nfet_03v3 w=0.4u l=1u nf=1 m=1
XMPD pd pd vdd vdd pfet_03v3 w=1u l=1u nf=1 m=1
XMPT tp pd vdd vdd pfet_03v3 w=70u l=1u nf=14 m=2
XMP1 dp1 INP tp vdd pfet_03v3 w=100u l=0.28u nf=20 m=1
XMN1 x INP tn VSS nfet_03v3 w=100u l=0.5u nf=20 m=1
XMC1 x vb dp1 vdd pfet_03v3 w=14u l=0.28u nf=4 m=1
XMP2 dp2 INN tp vdd pfet_03v3 w=100u l=0.28u nf=20 m=1
XMN2 OUT INN tn VSS nfet_03v3 w=100u l=0.5u nf=20 m=1
XMC2 OUT vb dp2 vdd pfet_03v3 w=14u l=0.28u nf=4 m=1
XMNT tn x VSS VSS nfet_03v3 w=3u l=1u nf=1 m=1
XRA1 vdd ra1 VSS ppolyf_u_3k r_width=1u r_length=200u m=1
XRA2 ra1 ra2 VSS ppolyf_u_3k r_width=1u r_length=200u m=1
XRA3 ra2 vb VSS ppolyf_u_3k r_width=1u r_length=200u m=1
XRB vb VSS VSS ppolyf_u_3k r_width=1u r_length=200u m=1
.ends DUT

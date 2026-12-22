* Record (IHP SG13G2 Q2): current-reuse OTA with cascodes on the PMOS input pair
* Author: Claude Opus 5.6
.subckt DUT VSS INP INN OUT IB
XMB IB IB VSS VSS sg13_lv_nmos w=2u l=1u ng=1 m=1
XMN3 pd IB VSS VSS sg13_lv_nmos w=0.4u l=1u ng=1 m=1
XMPD pd pd vdd vdd sg13_lv_pmos w=1u l=1u ng=1 m=1
XMPT tp pd vdd vdd sg13_lv_pmos w=80u l=1u ng=16 m=3
XMP1 dp1 INP tp vdd sg13_lv_pmos w=100u l=0.9u ng=20 m=6
XMN1 x INP tn VSS sg13_lv_nmos w=50u l=8u ng=10 m=1
XMC1 x vb dp1 vdd sg13_lv_pmos w=70u l=0.2u ng=14 m=2
XMP2 dp2 INN tp vdd sg13_lv_pmos w=100u l=0.9u ng=20 m=6
XMN2 OUT INN tn VSS sg13_lv_nmos w=50u l=8u ng=10 m=1
XMC2 OUT vb dp2 vdd sg13_lv_pmos w=70u l=0.2u ng=14 m=2
XMNT tn x VSS VSS sg13_lv_nmos w=2.5u l=0.3u ng=1 m=1
XRA1 vdd ra1 VSS rhigh w=0.5u l=200u m=1
XRA2 ra1 vb VSS rhigh w=0.5u l=200u m=1
XRB vb VSS VSS rhigh w=0.5u l=200u m=1
.ends DUT

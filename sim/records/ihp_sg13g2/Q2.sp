* Record (Q2): current-reuse OTA with cascoded PMOS and NMOS input pairs; a resistive divider biases the cascode gates
* Author: Claude Opus 5.6
.subckt DUT VSS INP INN OUT IB
XMB IB IB VSS VSS sg13_lv_nmos w=2u l=1u ng=1 m=1
XMN3 pd IB VSS VSS sg13_lv_nmos w=0.686u l=1u ng=1 m=1
XMPD pd pd vdd vdd sg13_lv_pmos w=1u l=1u ng=1 m=1
XMPT tp pd vdd vdd sg13_lv_pmos w=74u l=1u ng=15 m=1
XMP1 dp1 INP tp vdd sg13_lv_pmos w=158u l=0.623u ng=32 m=1
XMCP1 x vbp dp1 vdd sg13_lv_pmos w=52.7u l=0.342u ng=11 m=1
XMCN1 x vbn dn1 VSS sg13_lv_nmos w=30u l=0.174u ng=7 m=1
XMN1 dn1 INP tn VSS sg13_lv_nmos w=23.5u l=1.65u ng=5 m=1
XMP2 dp2 INN tp vdd sg13_lv_pmos w=158u l=0.623u ng=32 m=1
XMCP2 OUT vbp dp2 vdd sg13_lv_pmos w=52.7u l=0.342u ng=11 m=1
XMCN2 OUT vbn dn2 VSS sg13_lv_nmos w=30u l=0.174u ng=7 m=1
XMN2 dn2 INN tn VSS sg13_lv_nmos w=23.5u l=1.65u ng=5 m=1
XMNT tn x VSS VSS sg13_lv_nmos w=2.88u l=1.74u ng=1 m=1
XRA1 vdd rA VSS rhigh w=0.5u l=129u m=1
XRA2 rA vbn VSS rhigh w=0.5u l=129u m=1
XRB1 vbn rB VSS rhigh w=0.5u l=158u m=1
XRB2 rB vbp VSS rhigh w=0.5u l=158u m=1
XRC1 vbp rC VSS rhigh w=0.5u l=133u m=1
XRC2 rC VSS VSS rhigh w=0.5u l=133u m=1
.ends DUT

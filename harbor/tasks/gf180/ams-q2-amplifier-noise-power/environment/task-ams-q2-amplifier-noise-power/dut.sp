* Baseline (GF180MCU Q1, Q2): folded-cascode OTA with wide-swing NMOS cascode mirror at 3.3 V
* Author: baseline
.subckt DUT VSS INP INN OUT IB
XMB IB IB VSS VSS nfet_03v3 w=2u l=1u nf=1 m=1
XMT t IB VSS VSS nfet_03v3 w=2u l=1u nf=1 m=22
XMN1 p1 INP t VSS nfet_03v3 w=90u l=0.3u nf=18 m=2
XMN2 p2 INN t VSS nfet_03v3 w=90u l=0.3u nf=18 m=2
XMNB1 pb IB VSS VSS nfet_03v3 w=2u l=1u nf=1 m=1
XMPB1 pb pb vdd vdd pfet_03v3 w=1u l=4u nf=1 m=1
XMP1 p1 pb vdd vdd pfet_03v3 w=1u l=4u nf=1 m=12
XMP2 p2 pb vdd vdd pfet_03v3 w=1u l=4u nf=1 m=12
XMNB2 pbc IB VSS VSS nfet_03v3 w=2u l=1u nf=1 m=1
XMPB2 pbc pbc vdd vdd pfet_03v3 w=0.4u l=2u nf=1 m=1
XMPC1 n1 pbc p1 vdd pfet_03v3 w=12u l=0.3u nf=4 m=1
XMPC2 OUT pbc p2 vdd pfet_03v3 w=12u l=0.3u nf=4 m=1
XMNCB nbc nbc VSS VSS nfet_03v3 w=3u l=2u nf=1 m=1
XMPNB nbc pb vdd vdd pfet_03v3 w=1u l=4u nf=1 m=1
XMN3 n1 nbc s1 VSS nfet_03v3 w=2u l=0.28u nf=1 m=1
XMN4 OUT nbc s2 VSS nfet_03v3 w=2u l=0.28u nf=1 m=1
XMN5 s1 n1 VSS VSS nfet_03v3 w=3u l=0.5u nf=1 m=1
XMN6 s2 n1 VSS VSS nfet_03v3 w=3u l=0.5u nf=1 m=1
.ends DUT

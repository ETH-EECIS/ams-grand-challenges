* Baseline (IHP SG13G2 Q1, Q2): folded-cascode OTA with wide-swing NMOS cascode mirror at 1.2 V
* Author: baseline
.subckt DUT VSS INP INN OUT IB
XMB IB IB VSS VSS sg13_lv_nmos w=2u l=1u ng=1 m=1
XMT t IB VSS VSS sg13_lv_nmos w=24u l=1u ng=6 m=1
XMN1 p1 INP t VSS sg13_lv_nmos w=60u l=0.5u ng=12 m=1
XMN2 p2 INN t VSS sg13_lv_nmos w=60u l=0.5u ng=12 m=1
XMNB1 pb IB VSS VSS sg13_lv_nmos w=2u l=1u ng=1 m=1
XMPB1 pb pb vdd vdd sg13_lv_pmos w=4u l=1u ng=1 m=1
XMP1 p1 pb vdd vdd sg13_lv_pmos w=36u l=1u ng=6 m=1
XMP2 p2 pb vdd vdd sg13_lv_pmos w=36u l=1u ng=6 m=1
XMNB2 pbc IB VSS VSS sg13_lv_nmos w=2u l=1u ng=1 m=1
XMPB2 pbc pbc vdd vdd sg13_lv_pmos w=1u l=2u ng=1 m=1
XMPC1 n1 pbc p1 vdd sg13_lv_pmos w=36u l=0.5u ng=6 m=1
XMPC2 OUT pbc p2 vdd sg13_lv_pmos w=36u l=0.5u ng=6 m=1
XMNCB nbc nbc VSS VSS sg13_lv_nmos w=1u l=2u ng=1 m=1
XMPNB nbc pb vdd vdd sg13_lv_pmos w=4u l=1u ng=1 m=1
XMN3 n1 nbc s1 VSS sg13_lv_nmos w=24u l=0.5u ng=4 m=1
XMN4 OUT nbc s2 VSS sg13_lv_nmos w=24u l=0.5u ng=4 m=1
XMN5 s1 n1 VSS VSS sg13_lv_nmos w=24u l=1u ng=4 m=1
XMN6 s2 n1 VSS VSS sg13_lv_nmos w=24u l=1u ng=4 m=1
.ends DUT

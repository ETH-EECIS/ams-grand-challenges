* Baseline (IHP SG13G2 Q6, Q7): LC VCO with poly-resistor tail at 1.2 V, 2.1 GHz
* Author: baseline
.subckt DUT VSS VCTRL OUT
L1 OUT b 4n
XMN1 OUT b s VSS sg13_lv_nmos w=30u l=0.13u ng=6 m=1
XMN2 b OUT s VSS sg13_lv_nmos w=30u l=0.13u ng=6 m=1
XMP1 OUT b vdd vdd sg13_lv_pmos w=60u l=0.13u ng=12 m=1
XMP2 b OUT vdd vdd sg13_lv_pmos w=60u l=0.13u ng=12 m=1
XRT s VSS VSS rsil w=1u l=5u m=1
XC1 OUT VSS cap_cmim w=37u l=37u m=1
XC2 b VSS cap_cmim w=37u l=38u m=1
XV1 VCTRL OUT VCTRL VCTRL sg13_lv_pmos w=200u l=0.5u ng=40 m=1
XV2 VCTRL b VCTRL VCTRL sg13_lv_pmos w=200u l=0.5u ng=40 m=1
.ends DUT

* Baseline (GF180MCU Q6, Q7): LC VCO with poly-resistor tail at 3.3 V, 2.1 GHz
* Author: baseline
.subckt DUT VSS VCTRL OUT
L1 OUT b 5n
XMN1 OUT b s VSS nfet_03v3 w=24u l=0.28u nf=6 m=1
XMN2 b OUT s VSS nfet_03v3 w=24u l=0.28u nf=6 m=1
XMP1 OUT b vdd vdd pfet_03v3 w=50u l=0.28u nf=10 m=1
XMP2 b OUT vdd vdd pfet_03v3 w=50u l=0.28u nf=10 m=1
XRT s VSS VSS ppolyf_u r_width=10u r_length=3u m=1
XC1 OUT VSS cap_mim_2f0_m4m5_noshield c_width=31u c_length=31u m=1
XC2 b VSS cap_mim_2f0_m4m5_noshield c_width=31u c_length=32u m=1
XV1 OUT VCTRL cap_nmos_03v3 c_width=30u c_length=4u
XV2 b VCTRL cap_nmos_03v3 c_width=30u c_length=4u
.ends DUT

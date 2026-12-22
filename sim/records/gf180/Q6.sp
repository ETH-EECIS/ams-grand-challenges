* Record (GF180MCU Q6): LC VCO with second-harmonic LC tail filters on both sides
* Author: Claude Opus 5.6
.subckt DUT VSS VCTRL OUT
L1 OUT b 6n
XMN1 OUT b sn VSS nfet_03v3 w=60u l=0.6u nf=12 m=1
XMP1 OUT b sp vdd pfet_03v3 w=70u l=0.5u nf=14 m=2
XMN2 b OUT sn VSS nfet_03v3 w=60u l=0.6u nf=12 m=1
XMP2 b OUT sp vdd pfet_03v3 w=70u l=0.5u nf=14 m=2
L2 sn VSS 1.5n
XCTN sn VSS cap_mim_2f0_m4m5_noshield c_width=18.5u c_length=18.5u m=1
L3 sp vdd 1.5n
XCTP vdd sp cap_mim_2f0_m4m5_noshield c_width=14.5u c_length=14.5u m=1
XC1 OUT VSS cap_mim_2f0_m4m5_noshield c_width=24.5u c_length=24.5u m=1
XC2 b VSS cap_mim_2f0_m4m5_noshield c_width=25u c_length=25u m=1
XV1 OUT VCTRL cap_nmos_03v3 c_width=30u c_length=4u
XV2 b VCTRL cap_nmos_03v3 c_width=30u c_length=4u
.ends DUT

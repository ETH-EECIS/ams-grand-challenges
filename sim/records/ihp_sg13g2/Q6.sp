* Record (IHP SG13G2 Q6): LC VCO with second-harmonic LC tail filters on both sides
* Author: Claude Opus 5.6
.subckt DUT VSS VCTRL OUT
L1 OUT b 4.9n
XMN1 OUT b sn VSS sg13_lv_nmos w=18u l=0.13u ng=4 m=1
XMP1 OUT b sp vdd sg13_lv_pmos w=60u l=0.13u ng=12 m=1
XMN2 b OUT sn VSS sg13_lv_nmos w=18u l=0.13u ng=4 m=1
XMP2 b OUT sp vdd sg13_lv_pmos w=60u l=0.13u ng=12 m=1
L2 sn VSS 1.5n
XCTN sn VSS cap_cmim w=18u l=18u m=1
L3 sp vdd 1.5n
XCTP vdd sp cap_cmim w=22.5u l=22.5u m=1
XC1 OUT VSS cap_cmim w=31.5u l=31.5u m=1
XC2 b VSS cap_cmim w=32u l=32u m=1
XV1 VCTRL OUT VCTRL VCTRL sg13_lv_pmos w=70u l=0.5u ng=14 m=2
XV2 VCTRL b VCTRL VCTRL sg13_lv_pmos w=70u l=0.5u ng=14 m=2
.ends DUT

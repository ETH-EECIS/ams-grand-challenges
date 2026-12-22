* Record (Q7): complementary cross-coupled LC VCO with second-harmonic LC tail filters at the NMOS and PMOS sources, which suppress flicker
* up-conversion
* Author: Claude Opus 5.6
.subckt DUT VSS VCTRL OUT
L1 OUT b 4.926n
XMN1 OUT b sn VSS sg13_lv_nmos w=17.4u l=0.13u ng=4 m=1
XMP1 OUT b sp vdd sg13_lv_pmos w=56.9u l=0.13u ng=12 m=1
XMN2 b OUT sn VSS sg13_lv_nmos w=17.4u l=0.13u ng=4 m=1
XMP2 b OUT sp vdd sg13_lv_pmos w=56.9u l=0.13u ng=12 m=1
L2 sn VSS 1.602n
XCTN sn VSS cap_cmim w=17.7u l=17.7u m=1
L3 sp vdd 1.602n
XCTP vdd sp cap_cmim w=22.3u l=22.3u m=1
XC1 OUT VSS cap_cmim w=31.6u l=31.6u m=1
XC2 b VSS cap_cmim w=32.1u l=32.1u m=1
XV1 VCTRL OUT VCTRL VCTRL sg13_lv_pmos w=125u l=0.5u ng=26 m=1
XV2 VCTRL b VCTRL VCTRL sg13_lv_pmos w=125u l=0.5u ng=26 m=1
.ends DUT

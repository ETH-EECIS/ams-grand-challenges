* Record (IHP SG13G2 Q8): 2-stage comparator relaxation oscillator with series-parallel 2nd-order TC timing and differential-TC hysteresis
* Author: Gemini Neon
.subckt DUT VSS OUT
XR1S OUT rmid VSS rppd w=0.5u l=220u m=1
XR1A rmid vc VSS rhigh w=0.5u l=133u m=1
XR1B rmid vc VSS rppd w=0.5u l=117u m=1
XC1 vc VSS cap_cmim w=60u l=60u m=1
XRA1 vdd th VSS rhigh w=0.5u l=40u m=1
XRA2 th VSS VSS rhigh w=0.5u l=58u m=1
XRF OUT th VSS rhigh w=0.5u l=115u m=1
XRB vdd nb VSS rhigh w=0.5u l=20u m=1
XMB nb nb VSS VSS sg13_lv_nmos w=1u l=0.5u ng=1 m=1
XMT t nb VSS VSS sg13_lv_nmos w=2u l=0.5u ng=1 m=1
XM1 a vc t VSS sg13_lv_nmos w=4u l=0.25u ng=1 m=1
XM2 o1 th t VSS sg13_lv_nmos w=4u l=0.25u ng=1 m=1
XM3 a a vdd vdd sg13_lv_pmos w=3u l=0.25u ng=1 m=1
XM4 o1 a vdd vdd sg13_lv_pmos w=3u l=0.25u ng=1 m=1
XM5 o2 o1 vdd vdd sg13_lv_pmos w=2u l=0.25u ng=1 m=1
XM6 o2 nb VSS VSS sg13_lv_nmos w=1u l=0.5u ng=1 m=1
XMP1 ob o2 vdd vdd sg13_lv_pmos w=2u l=0.13u ng=1 m=1
XMN1 ob o2 VSS VSS sg13_lv_nmos w=1u l=0.13u ng=1 m=1
XMP2 OUT ob vdd vdd sg13_lv_pmos w=8u l=0.13u ng=1 m=1
XMN2 OUT ob VSS VSS sg13_lv_nmos w=4u l=0.13u ng=1 m=1
.ends DUT

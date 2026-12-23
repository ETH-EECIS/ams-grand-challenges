* Record (GF180MCU Q8): 2-stage comparator relaxation oscillator with series-parallel 2nd-order TC timing and differential-TC hysteresis
* Author: Gemini Neon
.subckt DUT VSS OUT
XR1S OUT rmid VSS ppolyf_u r_width=1u r_length=20u m=1
XR1A rmid vc VSS ppolyf_u_2k r_width=1u r_length=100u m=1
XR1B rmid vc VSS ppolyf_u r_width=1u r_length=1200u m=1
XC1 vc VSS cap_mim_2f0_m4m5_noshield c_width=40u c_length=40u m=1
XRA1 vdd th VSS ppolyf_u r_width=1u r_length=700u m=1
XRA2 th VSS VSS ppolyf_u r_width=1u r_length=725u m=1
XRF OUT th VSS ppolyf_u_2k r_width=1u r_length=100u m=1
XRB vdd nb VSS ppolyf_u_2k r_width=1u r_length=200u m=1
XMB nb nb VSS VSS nfet_03v3 w=1u l=0.5u m=1
XMT t nb VSS VSS nfet_03v3 w=2u l=0.5u m=1
XM1 a vc t VSS nfet_03v3 w=4u l=0.3u m=1
XM2 o1 th t VSS nfet_03v3 w=4u l=0.3u m=1
XM3 a a vdd vdd pfet_03v3 w=3u l=0.3u m=1
XM4 o1 a vdd vdd pfet_03v3 w=3u l=0.3u m=1
XM5 o2 o1 vdd vdd pfet_03v3 w=2u l=0.3u m=1
XM6 o2 nb VSS VSS nfet_03v3 w=1u l=0.5u m=1
XMP1 ob o2 vdd vdd pfet_03v3 w=2u l=0.28u m=1
XMN1 ob o2 VSS VSS nfet_03v3 w=1u l=0.28u m=1
XMP2 OUT ob vdd vdd pfet_03v3 w=8u l=0.28u m=1
XMN2 OUT ob VSS VSS nfet_03v3 w=4u l=0.28u m=1
.ends DUT

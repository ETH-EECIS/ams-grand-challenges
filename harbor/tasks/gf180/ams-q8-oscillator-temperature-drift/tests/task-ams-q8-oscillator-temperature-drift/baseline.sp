* Baseline (GF180MCU Q8): RC relaxation oscillator at 3.3 V - comparator with resistive hysteresis, VDD-ratio thresholds, TC-compensated poly timing resistor
* Author: baseline
.subckt DUT VSS OUT
XR1 OUT r1m VSS ppolyf_u r_width=1u r_length=220u m=1
XR1N r1m vc VSS npolyf_u r_width=1u r_length=30u m=1
XC1 vc VSS cap_mim_2f0_m4m5_noshield c_width=32u c_length=32u m=1
XRA1 vdd th VSS ppolyf_u_1k r_width=1u r_length=200u m=1
XRA2 th VSS VSS ppolyf_u_1k r_width=1u r_length=250u m=1
XRF OUT th VSS ppolyf_u_1k r_width=1u r_length=600u m=1
XRB vdd nb VSS ppolyf_u_1k r_width=1u r_length=350u m=1
XMB nb nb VSS VSS nfet_03v3 w=1u l=1u m=1
XMT t nb VSS VSS nfet_03v3 w=1u l=1u m=1
XM1 a th t VSS nfet_03v3 w=2u l=1u m=1
XM2 o vc t VSS nfet_03v3 w=2u l=1u m=1
XM3 a a vdd vdd pfet_03v3 w=1u l=1u m=1
XM4 o a vdd vdd pfet_03v3 w=1u l=1u m=1
XMP5 ob o vdd vdd pfet_03v3 w=1u l=0.28u m=1
XMN5 ob o VSS VSS nfet_03v3 w=0.5u l=0.28u m=1
XMP6 OUT ob vdd vdd pfet_03v3 w=1u l=0.28u m=1
XMN6 OUT ob VSS VSS nfet_03v3 w=0.5u l=0.28u m=1
.ends DUT

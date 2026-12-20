* Baseline (IHP SG13G2 Q8): RC relaxation oscillator at 1.2 V - comparator with resistive hysteresis, VDD-ratio thresholds, TC-compensated rppd+rhigh timing resistor
* Author: baseline
.subckt DUT VSS OUT
XR1 OUT r1m VSS rppd w=0.5u l=240u m=1
XR1H r1m vc VSS rhigh w=0.5u l=2.0u m=1
XC1 vc VSS cap_cmim w=36u l=36u m=1
XRA1 vdd th VSS rhigh w=0.5u l=60u m=1
XRA2 th VSS VSS rhigh w=0.5u l=75u m=1
XRF OUT th VSS rhigh w=0.5u l=180u m=1
XRB vdd nb VSS rhigh w=0.5u l=90u m=1
XMB nb nb VSS VSS sg13_lv_nmos w=1u l=1u ng=1 m=1
XMT t nb VSS VSS sg13_lv_nmos w=1u l=1u ng=1 m=1
XM1 a th t VSS sg13_lv_nmos w=2u l=1u ng=1 m=1
XM2 o vc t VSS sg13_lv_nmos w=2u l=1u ng=1 m=1
XM3 a a vdd vdd sg13_lv_pmos w=1u l=1u ng=1 m=1
XM4 o a vdd vdd sg13_lv_pmos w=1u l=1u ng=1 m=1
XMP5 ob o vdd vdd sg13_lv_pmos w=1u l=0.13u ng=1 m=1
XMN5 ob o VSS VSS sg13_lv_nmos w=0.5u l=0.13u ng=1 m=1
XMP6 OUT ob vdd vdd sg13_lv_pmos w=1u l=0.13u ng=1 m=1
XMN6 OUT ob VSS VSS sg13_lv_nmos w=0.5u l=0.13u ng=1 m=1
.ends DUT

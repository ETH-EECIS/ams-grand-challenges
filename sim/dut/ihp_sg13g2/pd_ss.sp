* Baseline (IHP SG13G2 Q5): sampling phase detector at 1.2 V - REF samples VCO sine onto MIM cap CS, M2 converts held voltage to current
* Author: baseline
.subckt DUT VSS REF OSC OUT IB
XMS OSC REF s VSS sg13_lv_nmos w=1u l=0.13u ng=1 m=1
XCS s VSS cap_cmim w=10u l=10u m=1
XM2 OUT s VSS VSS sg13_lv_nmos w=2u l=1u ng=1 m=1
XM3 OUT IB vdd vdd sg13_lv_pmos w=16u l=1u ng=4 m=1
XMB IB IB vdd vdd sg13_lv_pmos w=4u l=1u ng=1 m=1
.ends DUT

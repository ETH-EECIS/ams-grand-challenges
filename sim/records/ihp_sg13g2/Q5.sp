* Record (IHP SG13G2 Q5): sampling phase detector with a gated differential readout
* Author: Claude Opus 5.6
.subckt DUT VSS REF OSC OUT IB
XMS OSC REF s VSS sg13_lv_nmos w=3u l=0.13u ng=1 m=1
XCS s VSS cap_cmim w=13u l=13u m=1
XMB IB IB vdd vdd sg13_lv_pmos w=5u l=1u ng=1 m=1
XMT t IB vdd vdd sg13_lv_pmos w=5u l=1u ng=1 m=1
XMG u REF t vdd sg13_lv_pmos w=10u l=0.13u ng=2 m=1
XM1 x s u vdd sg13_lv_pmos w=60u l=0.2u ng=12 m=1
XM2 OUT OUT u vdd sg13_lv_pmos w=60u l=0.2u ng=12 m=1
XM3 x x VSS VSS sg13_lv_nmos w=8u l=5u ng=2 m=1
XM4 OUT x VSS VSS sg13_lv_nmos w=8u l=5u ng=2 m=1
.ends DUT

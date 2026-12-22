* Record (GF180MCU Q5): sampling phase detector with a gated differential readout
* Author: Claude Opus 5.6
.subckt DUT VSS REF OSC OUT IB
XMS OSC REF s VSS nfet_03v3 w=1.5u l=0.28u nf=1 m=1
XCS s VSS cap_mim_2f0_m4m5_noshield c_width=11u c_length=11u m=1
XMB IB IB vdd vdd pfet_03v3 w=12u l=0.7u nf=4 m=1
XMT t IB vdd vdd pfet_03v3 w=12u l=0.7u nf=4 m=2
XMG u REF t vdd pfet_03v3 w=16u l=0.28u nf=4 m=1
XM1 x s u vdd pfet_03v3 w=30u l=0.3u nf=6 m=1
XM2 OUT OUT u vdd pfet_03v3 w=30u l=0.3u nf=6 m=1
XM3 x x VSS VSS nfet_03v3 w=6u l=6u nf=2 m=1
XM4 OUT x VSS VSS nfet_03v3 w=6u l=6u nf=2 m=1
.ends DUT

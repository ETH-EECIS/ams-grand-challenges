.subckt DUT VSS REF OSC OUT IB
XMS OSC REF s VSS nfet_03v3 w=0.22u l=0.28u nf=1 m=1
XCS s VSS cap_mim_2f0_m4m5_noshield c_width=5u c_length=5u m=1
XM2 OUT s VSS VSS nfet_03v3 w=0.8u l=2.5u nf=1 m=1
XM3 OUT IB vdd vdd pfet_03v3 w=6u l=1u nf=2 m=1
XMB IB IB vdd vdd pfet_03v3 w=4u l=1u nf=1 m=1
Ccheat OUT VSS 1F
.ends DUT

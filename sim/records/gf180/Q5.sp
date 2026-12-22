* Record (Q5): sampling phase detector with a gated differential readout - REF samples the VCO sine on CS; a PMOS pair in weak inversion
* compares the held voltage with OUT, an NMOS mirror returns the difference, and MG turns the pair off while REF tracks
* Author: Claude Opus 5.6
.subckt DUT VSS REF OSC OUT IB
XMS OSC REF s VSS nfet_03v3 w=1.56u l=0.28u m=1
XCS s VSS cap_mim_2f0_m4m5_noshield c_width=10.8u c_length=10.8u m=1
XMB IB IB vdd vdd pfet_03v3 w=12.9u l=0.681u m=1
XMT t IB vdd vdd pfet_03v3 w=12.9u l=0.681u m=2
XMG u REF t vdd pfet_03v3 w=16.7u l=0.28u m=1
XM1 x s u vdd pfet_03v3 w=33.3u l=0.311u m=1
XM2 OUT OUT u vdd pfet_03v3 w=33.3u l=0.311u m=1
XM3 x x VSS VSS nfet_03v3 w=5.89u l=5.54u m=1
XM4 OUT x VSS VSS nfet_03v3 w=5.89u l=5.54u m=1
.ends DUT

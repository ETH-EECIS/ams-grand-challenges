* Record (Q5): sampling phase detector with a gated differential readout - REF samples the VCO sine on CS; a PMOS pair in weak inversion
* compares the held voltage with OUT, an NMOS mirror returns the difference, and MG turns the pair off while REF tracks
* Author: Claude Opus 5.6
.subckt DUT VSS REF OSC OUT IB
XMS OSC REF s VSS sg13_lv_nmos w=2.84u l=0.13u ng=1 m=1
XCS s VSS cap_cmim w=13.2u l=13.2u m=1
XMB IB IB vdd vdd sg13_lv_pmos w=5.08u l=1.09u ng=2 m=1
XMT t IB vdd vdd sg13_lv_pmos w=5.08u l=1.09u ng=2 m=1
XMG u REF t vdd sg13_lv_pmos w=9.65u l=0.13u ng=2 m=1
XM1 x s u vdd sg13_lv_pmos w=56.2u l=0.247u ng=12 m=1
XM2 OUT OUT u vdd sg13_lv_pmos w=56.2u l=0.247u ng=12 m=1
XM3 x x VSS VSS sg13_lv_nmos w=8.14u l=5.07u ng=2 m=1
XM4 OUT x VSS VSS sg13_lv_nmos w=8.14u l=5.07u ng=2 m=1
.ends DUT

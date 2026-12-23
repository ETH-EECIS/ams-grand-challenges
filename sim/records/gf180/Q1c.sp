* Record (GF180MCU Q1c): 2-stage dual-reservoir dynamic floating-inverter amplifier
* Author: Gemini Neon
.subckt DUT VSS CLK INP INN OUTP OUTN
XMIP1 ckb CLK vdd vdd pfet_03v3 w=2u l=0.28u nf=1 m=1
XMIN1 ckb CLK VSS VSS nfet_03v3 w=1u l=0.28u nf=1 m=1
XMIP2 ckd ckb vdd vdd pfet_03v3 w=2u l=0.28u nf=1 m=1
XMIN2 ckd ckb VSS VSS nfet_03v3 w=1u l=0.28u nf=1 m=1
XCR1 vp1 vn1 cap_mim_2f0_m4m5_noshield c_width=8u c_length=8u m=1
XMPR1 vp1 CLK vdd vdd pfet_03v3 w=6u l=0.28u nf=2 m=1
XMNR1 vn1 ckb VSS VSS nfet_03v3 w=3u l=0.28u nf=1 m=1
XMPE1 vpi1 ckb vp1 vdd pfet_03v3 w=6u l=0.28u nf=2 m=1
XMNE1 vni1 ckd vn1 VSS nfet_03v3 w=3u l=0.28u nf=1 m=1
XMP1 n1n INP vpi1 vdd pfet_03v3 w=10u l=0.35u nf=2 m=1
XMP2 n1p INN vpi1 vdd pfet_03v3 w=10u l=0.35u nf=2 m=1
XMN1 n1n INP vni1 VSS nfet_03v3 w=5u l=0.35u nf=1 m=1
XMN2 n1p INN vni1 VSS nfet_03v3 w=5u l=0.35u nf=1 m=1
XCR2 vp2 vn2 cap_mim_2f0_m4m5_noshield c_width=13u c_length=13u m=2
XMPR2 vp2 CLK vdd vdd pfet_03v3 w=12u l=0.28u nf=3 m=1
XMNR2 vn2 ckb VSS VSS nfet_03v3 w=6u l=0.28u nf=2 m=1
XMPE2 vpi2 ckb vp2 vdd pfet_03v3 w=12u l=0.28u nf=3 m=1
XMNE2 vni2 ckd vn2 VSS nfet_03v3 w=6u l=0.28u nf=2 m=1
XMP3 OUTP n1n vpi2 vdd pfet_03v3 w=32u l=0.35u nf=8 m=1
XMP4 OUTN n1p vpi2 vdd pfet_03v3 w=32u l=0.35u nf=8 m=1
XMN3 OUTP n1n vni2 VSS nfet_03v3 w=16u l=0.35u nf=4 m=1
XMN4 OUTN n1p vni2 VSS nfet_03v3 w=16u l=0.35u nf=4 m=1
XCM1 OUTP mz1 cap_mim_2f0_m4m5_noshield c_width=5u c_length=5u m=1
XRZ1 mz1 n1n VSS ppolyf_u r_width=0.8u r_length=5u m=1
XCM2 OUTN mz2 cap_mim_2f0_m4m5_noshield c_width=5u c_length=5u m=1
XRZ2 mz2 n1p VSS ppolyf_u r_width=0.8u r_length=5u m=1
XMEQ n1n ckb n1p VSS nfet_03v3 w=2u l=0.28u nf=1 m=1
XMRST OUTP ckb OUTN VSS nfet_03v3 w=4u l=0.28u nf=1 m=1
XMR1 OUTN CLK INP vdd pfet_03v3 w=1.5u l=0.28u nf=1 m=1
XMR2 OUTP CLK INN vdd pfet_03v3 w=1.5u l=0.28u nf=1 m=1
XMEQ1 n1n CLK INP vdd pfet_03v3 w=1.5u l=0.28u nf=1 m=1
XMEQ2 n1p CLK INN vdd pfet_03v3 w=1.5u l=0.28u nf=1 m=1
.ends DUT

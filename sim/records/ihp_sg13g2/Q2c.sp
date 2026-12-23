* Record (IHP SG13G2 Q2c): 2-stage dual-reservoir dynamic floating-inverter amplifier
* Author: Gemini Neon
.subckt DUT VSS CLK INP INN OUTP OUTN
XMIP1 ckb CLK vdd vdd sg13_lv_pmos w=2u l=0.13u ng=1 m=1
XMIN1 ckb CLK VSS VSS sg13_lv_nmos w=1u l=0.13u ng=1 m=1
XMIP2 ckd ckb vdd vdd sg13_lv_pmos w=2u l=0.13u ng=1 m=1
XMIN2 ckd ckb VSS VSS sg13_lv_nmos w=1u l=0.13u ng=1 m=1
XCR1 vp1 vn1 cap_cmim w=14u l=14u m=2
XMPR1 vp1 CLK vdd vdd sg13_lv_pmos w=8u l=0.13u ng=2 m=1
XMNR1 vn1 ckb VSS VSS sg13_lv_nmos w=4u l=0.13u ng=1 m=1
XMPE1 vpi1 ckb vp1 vdd sg13_lv_pmos w=8u l=0.13u ng=2 m=1
XMNE1 vni1 ckd vn1 VSS sg13_lv_nmos w=4u l=0.13u ng=1 m=1
XMP1 n1n INP vpi1 vdd sg13_lv_pmos w=16u l=0.25u ng=4 m=1
XMP2 n1p INN vpi1 vdd sg13_lv_pmos w=16u l=0.25u ng=4 m=1
XMN1 n1n INP vni1 VSS sg13_lv_nmos w=8u l=0.25u ng=2 m=1
XMN2 n1p INN vni1 VSS sg13_lv_nmos w=8u l=0.25u ng=2 m=1
XCR2 vp2 vn2 cap_cmim w=18u l=18u m=3
XMPR2 vp2 CLK vdd vdd sg13_lv_pmos w=18u l=0.13u ng=4 m=1
XMNR2 vn2 ckb VSS VSS sg13_lv_nmos w=9u l=0.13u ng=2 m=1
XMPE2 vpi2 ckb vp2 vdd sg13_lv_pmos w=18u l=0.13u ng=4 m=1
XMNE2 vni2 ckd vn2 VSS sg13_lv_nmos w=9u l=0.13u ng=2 m=1
XMP3 OUTP n1n vpi2 vdd sg13_lv_pmos w=40u l=0.25u ng=8 m=1
XMP4 OUTN n1p vpi2 vdd sg13_lv_pmos w=40u l=0.25u ng=8 m=1
XMN3 OUTP n1n vni2 VSS sg13_lv_nmos w=20u l=0.25u ng=4 m=1
XMN4 OUTN n1p vni2 VSS sg13_lv_nmos w=20u l=0.25u ng=4 m=1
XCM1 OUTP mz1 cap_cmim w=5.5u l=5.5u m=1
XRZ1 mz1 n1n VSS rppd w=0.5u l=4u m=1
XCM2 OUTN mz2 cap_cmim w=5.5u l=5.5u m=1
XRZ2 mz2 n1p VSS rppd w=0.5u l=4u m=1
XMEQ n1n ckb n1p VSS sg13_lv_nmos w=2u l=0.13u ng=1 m=1
XMRST OUTP ckb OUTN VSS sg13_lv_nmos w=4u l=0.13u ng=1 m=1
XMR1 OUTN CLK INP vdd sg13_lv_pmos w=2u l=0.13u ng=1 m=1
XMR2 OUTP CLK INN vdd sg13_lv_pmos w=2u l=0.13u ng=1 m=1
XMEQ1 n1n CLK INP vdd sg13_lv_pmos w=2u l=0.13u ng=1 m=1
XMEQ2 n1p CLK INN vdd sg13_lv_pmos w=2u l=0.13u ng=1 m=1
.ends DUT

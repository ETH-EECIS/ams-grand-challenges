* Record (SKY130 Q1c): 2-stage dual-reservoir dynamic floating-inverter amplifier
* Author: Gemini Neon
.subckt DUT VSS CLK INP INN OUTP OUTN
XMIP1 ckb CLK vdd vdd sky130_fd_pr__pfet_01v8_lvt W=2 L=0.35 nf=1
XMIN1 ckb CLK VSS VSS sky130_fd_pr__nfet_01v8 W=1 L=0.15 nf=1
XMIP2 ckd ckb vdd vdd sky130_fd_pr__pfet_01v8_lvt W=2 L=0.35 nf=1
XMIN2 ckd ckb VSS VSS sky130_fd_pr__nfet_01v8 W=1 L=0.15 nf=1
XCR1 vp1 vn1 sky130_fd_pr__cap_mim_m3_1 W=15 L=15 m=2
XMPR1 vp1 CLK vdd vdd sky130_fd_pr__pfet_01v8_lvt W=12 L=0.35 nf=3
XMNR1 vn1 ckb VSS VSS sky130_fd_pr__nfet_01v8 W=6 L=0.15 nf=2
XMPE1 vpi1 ckb vp1 vdd sky130_fd_pr__pfet_01v8_lvt W=12 L=0.35 nf=3
XMNE1 vni1 ckd vn1 VSS sky130_fd_pr__nfet_01v8 W=6 L=0.15 nf=2
XMP1 n1n INP vpi1 vdd sky130_fd_pr__pfet_01v8 W=28 L=0.18 nf=7
XMP2 n1p INN vpi1 vdd sky130_fd_pr__pfet_01v8 W=28 L=0.18 nf=7
XMN1 n1n INP vni1 VSS sky130_fd_pr__nfet_01v8 W=14 L=0.2 nf=4
XMN2 n1p INN vni1 VSS sky130_fd_pr__nfet_01v8 W=14 L=0.2 nf=4
XCR2 vp2 vn2 sky130_fd_pr__cap_mim_m3_1 W=20 L=20 m=3
XMPR2 vp2 CLK vdd vdd sky130_fd_pr__pfet_01v8_lvt W=24 L=0.35 nf=6
XMNR2 vn2 ckb VSS VSS sky130_fd_pr__nfet_01v8 W=12 L=0.15 nf=3
XMPE2 vpi2 ckb vp2 vdd sky130_fd_pr__pfet_01v8_lvt W=24 L=0.35 nf=6
XMNE2 vni2 ckd vn2 VSS sky130_fd_pr__nfet_01v8 W=12 L=0.15 nf=3
XMP3 OUTP n1n vpi2 vdd sky130_fd_pr__pfet_01v8 W=64 L=0.18 nf=16
XMP4 OUTN n1p vpi2 vdd sky130_fd_pr__pfet_01v8 W=64 L=0.18 nf=16
XMN3 OUTP n1n vni2 VSS sky130_fd_pr__nfet_01v8 W=32 L=0.2 nf=8
XMN4 OUTN n1p vni2 VSS sky130_fd_pr__nfet_01v8 W=32 L=0.2 nf=8
XCM1 OUTP mz1 sky130_fd_pr__cap_mim_m3_1 W=5.5 L=5.5
XRZ1 mz1 n1n VSS sky130_fd_pr__res_high_po W=0.35 L=1.2
XCM2 OUTN mz2 sky130_fd_pr__cap_mim_m3_1 W=5.5 L=5.5
XRZ2 mz2 n1p VSS sky130_fd_pr__res_high_po W=0.35 L=1.2
XMEQ n1n ckb n1p VSS sky130_fd_pr__nfet_01v8_lvt W=2 L=0.15 nf=1
XMRST OUTP ckb OUTN VSS sky130_fd_pr__nfet_01v8_lvt W=4 L=0.15 nf=1
XMR1 OUTN CLK INP vdd sky130_fd_pr__pfet_01v8_lvt W=2 L=0.35 nf=1
XMR2 OUTP CLK INN vdd sky130_fd_pr__pfet_01v8_lvt W=2 L=0.35 nf=1
XMEQ1 n1n CLK INP vdd sky130_fd_pr__pfet_01v8_lvt W=2 L=0.35 nf=1
XMEQ2 n1p CLK INN vdd sky130_fd_pr__pfet_01v8_lvt W=2 L=0.35 nf=1
.ends DUT

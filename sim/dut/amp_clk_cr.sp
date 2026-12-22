* Baseline (Q1c, Q2c): 2-stage fully-differential Miller OTA in 100 MHz SC x2 stage at 1.8 V; switches equalize both stages
* while CLK is low (NMOS on the inverted clock, plus a PMOS on the first stage)
* Author: baseline
.subckt DUT VSS CLK INP INN OUTP OUTN
XMBN nb nb VSS VSS sky130_fd_pr__nfet_01v8 W=4 L=0.5 nf=1
XRB vdd nb VSS sky130_fd_pr__res_xhigh_po W=0.35 L=7
XMT1 t1 nb VSS VSS sky130_fd_pr__nfet_01v8 W=60 L=0.5 nf=12
XMN1 n1n INP t1 VSS sky130_fd_pr__nfet_01v8 W=16 L=0.2 nf=4
XMP1 n1n cm1 vdd vdd sky130_fd_pr__pfet_01v8 W=20 L=0.2 nf=4
XR1A n1n cm1 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=12
XMP3 OUTP n1n vdd vdd sky130_fd_pr__pfet_01v8 W=40 L=0.2 nf=8
XMN3 OUTP cm2 VSS VSS sky130_fd_pr__nfet_01v8 W=10 L=0.4 nf=2
XR2A OUTP cm2 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=40
XC2A OUTP cm2 sky130_fd_pr__cap_mim_m3_1 W=4.5 L=4.5
XCM1 OUTP mz1 sky130_fd_pr__cap_mim_m3_1 W=6 L=6
XRZ1 mz1 n1n VSS sky130_fd_pr__res_high_po W=0.35 L=3
XMN2 n1p INN t1 VSS sky130_fd_pr__nfet_01v8 W=16 L=0.2 nf=4
XMP2 n1p cm1 vdd vdd sky130_fd_pr__pfet_01v8 W=20 L=0.2 nf=4
XR1B n1p cm1 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=12
XMP4 OUTN n1p vdd vdd sky130_fd_pr__pfet_01v8 W=40 L=0.2 nf=8
XMN4 OUTN cm2 VSS VSS sky130_fd_pr__nfet_01v8 W=10 L=0.4 nf=2
XR2B OUTN cm2 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=40
XC2B OUTN cm2 sky130_fd_pr__cap_mim_m3_1 W=4.5 L=4.5
XCM2 OUTN mz2 sky130_fd_pr__cap_mim_m3_1 W=6 L=6
XRZ2 mz2 n1p VSS sky130_fd_pr__res_high_po W=0.35 L=3
XMIP ckb CLK vdd vdd sky130_fd_pr__pfet_01v8 W=2 L=0.15 nf=1
XMIN ckb CLK VSS VSS sky130_fd_pr__nfet_01v8 W=1 L=0.15 nf=1
XMRST OUTP ckb OUTN VSS sky130_fd_pr__nfet_01v8_lvt W=4 L=0.15 nf=1
XMEQ n1n ckb n1p VSS sky130_fd_pr__nfet_01v8_lvt W=2 L=0.15 nf=1
XMEQP n1n CLK n1p vdd sky130_fd_pr__pfet_01v8_lvt W=2 L=0.35 nf=1
.ends DUT

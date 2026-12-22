* Baseline (Q1c, Q2c): 2-stage fully-differential Miller OTA in 100 MHz SC x2 stage; low-Vt PMOS switches equalize both
* stages while CLK is low (standard PMOS would stay off at the 0.9 V output common mode)
* Author: baseline
.subckt DUT VSS CLK INP INN OUTP OUTN
XMBN nb nb VSS VSS sky130_fd_pr__nfet_01v8 W=4 L=0.5
XRB vdd nb VSS sky130_fd_pr__res_xhigh_po W=0.35 L=6.6
XMT1 t1 nb VSS VSS sky130_fd_pr__nfet_01v8 W=58 L=0.5
XMN1 n1n INP t1 VSS sky130_fd_pr__nfet_01v8 W=16 L=0.22
XMP1 n1n cm1 vdd vdd sky130_fd_pr__pfet_01v8 W=22 L=0.22
XR1A n1n cm1 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=12.5
XMP3 OUTP n1n vdd vdd sky130_fd_pr__pfet_01v8 W=46 L=0.22
XMN3 OUTP cm2 VSS VSS sky130_fd_pr__nfet_01v8 W=11 L=0.35
XR2A OUTP cm2 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=41
XC2A OUTP cm2 sky130_fd_pr__cap_mim_m3_1 W=4.6 L=4.6
XCM1 OUTP mz1 sky130_fd_pr__cap_mim_m3_1 W=5.9 L=5.9
XRZ1 mz1 n1n VSS sky130_fd_pr__res_high_po W=0.35 L=2.7
XMN2 n1p INN t1 VSS sky130_fd_pr__nfet_01v8 W=16 L=0.22
XMP2 n1p cm1 vdd vdd sky130_fd_pr__pfet_01v8 W=22 L=0.22
XR1B n1p cm1 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=12.5
XMP4 OUTN n1p vdd vdd sky130_fd_pr__pfet_01v8 W=46 L=0.22
XMN4 OUTN cm2 VSS VSS sky130_fd_pr__nfet_01v8 W=11 L=0.35
XR2B OUTN cm2 VSS sky130_fd_pr__res_xhigh_po W=0.35 L=41
XC2B OUTN cm2 sky130_fd_pr__cap_mim_m3_1 W=4.6 L=4.6
XCM2 OUTN mz2 sky130_fd_pr__cap_mim_m3_1 W=5.9 L=5.9
XRZ2 mz2 n1p VSS sky130_fd_pr__res_high_po W=0.35 L=2.7
XMRST OUTP CLK OUTN vdd sky130_fd_pr__pfet_01v8_lvt W=9 L=0.35
XMEQ n1n CLK n1p vdd sky130_fd_pr__pfet_01v8_lvt W=3.2 L=0.35
.ends DUT

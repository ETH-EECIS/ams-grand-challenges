* Baseline (GF180MCU Q1c, Q2c): 2-stage fully-differential Miller OTA in 100 MHz SC x2 stage at 3.3 V; switches equalize
* both stages while CLK is low (NMOS on the inverted clock, plus a PMOS on the first stage)
* Author: baseline
.subckt DUT VSS CLK INP INN OUTP OUTN
XMBN nb nb VSS VSS nfet_03v3 w=4u l=0.5u nf=1 m=1
XRB vdd nb VSS ppolyf_u_1k r_width=1u r_length=45u m=1
XMT1 t1 nb VSS VSS nfet_03v3 w=40u l=0.5u nf=8 m=1
XMN1 n1n INP t1 VSS nfet_03v3 w=14u l=0.4u nf=4 m=1
XMP1 n1n cm1 vdd vdd pfet_03v3 w=16u l=0.4u nf=4 m=1
XR1A n1n cm1 VSS ppolyf_u_1k r_width=1u r_length=75u m=1
XMP3 OUTP n1n vdd vdd pfet_03v3 w=50u l=0.4u nf=10 m=1
XMN3 OUTP cm2 VSS VSS nfet_03v3 w=9u l=0.5u nf=2 m=1
XR2A OUTP cm2 VSS ppolyf_u_1k r_width=1u r_length=135u m=1
XC2A OUTP cm2 cap_mim_2f0_m4m5_noshield c_width=5u c_length=5u m=1
XCM1 OUTP mz1 cap_mim_2f0_m4m5_noshield c_width=7.5u c_length=7.5u m=1
XRZ1 mz1 n1n VSS ppolyf_u r_width=1u r_length=6u m=1
XMN2 n1p INN t1 VSS nfet_03v3 w=14u l=0.4u nf=4 m=1
XMP2 n1p cm1 vdd vdd pfet_03v3 w=16u l=0.4u nf=4 m=1
XR1B n1p cm1 VSS ppolyf_u_1k r_width=1u r_length=75u m=1
XMP4 OUTN n1p vdd vdd pfet_03v3 w=50u l=0.4u nf=10 m=1
XMN4 OUTN cm2 VSS VSS nfet_03v3 w=9u l=0.5u nf=2 m=1
XR2B OUTN cm2 VSS ppolyf_u_1k r_width=1u r_length=135u m=1
XC2B OUTN cm2 cap_mim_2f0_m4m5_noshield c_width=5u c_length=5u m=1
XCM2 OUTN mz2 cap_mim_2f0_m4m5_noshield c_width=7.5u c_length=7.5u m=1
XRZ2 mz2 n1p VSS ppolyf_u r_width=1u r_length=6u m=1
XMIP ckb CLK vdd vdd pfet_03v3 w=4u l=0.28u nf=1 m=1
XMIN ckb CLK VSS VSS nfet_03v3 w=2u l=0.28u nf=1 m=1
XMRST OUTP ckb OUTN VSS nfet_03v3 w=4u l=0.28u nf=1 m=1
XMEQ n1n ckb n1p VSS nfet_03v3 w=2u l=0.28u nf=1 m=1
XMEQP n1n CLK n1p vdd pfet_03v3 w=2u l=0.28u nf=1 m=1
.ends DUT

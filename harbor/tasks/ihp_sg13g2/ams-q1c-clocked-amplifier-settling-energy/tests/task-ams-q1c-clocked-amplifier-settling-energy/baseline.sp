* Baseline (IHP SG13G2 Q1c, Q2c): 2-stage fully-differential Miller OTA in 100 MHz SC x2 stage at 1.2 V; switches equalize both
* stages while CLK is low (NMOS on the inverted clock, because PMOS has too little gate drive at the 0.6 V common mode)
* Author: baseline
.subckt DUT VSS CLK INP INN OUTP OUTN
XMBN nb nb VSS VSS sg13_lv_nmos w=4u l=0.5u ng=1 m=1
XRB vdd nb VSS rhigh w=0.5u l=17.7u m=1
XMT1 t1 nb VSS VSS sg13_lv_nmos w=23.4u l=0.5u ng=5 m=1
XMN1 n1n INP t1 VSS sg13_lv_nmos w=13.2u l=0.239u ng=3 m=1
XMP1 n1n cm1 vdd vdd sg13_lv_pmos w=27.4u l=0.222u ng=6 m=1
XR1A n1n cm1 VSS rhigh w=0.5u l=53.2u m=1
XMP3 OUTP n1n vdd vdd sg13_lv_pmos w=117u l=0.222u ng=24 m=1
XMN3 OUTP cm2 VSS VSS sg13_lv_nmos w=8.76u l=0.406u ng=2 m=1
XR2A OUTP cm2 VSS rhigh w=0.5u l=56.4u m=1
XC2A OUTP cm2 cap_cmim w=2.71u l=2.71u m=1
XCM1 OUTP mz1 cap_cmim w=6.1u l=6.1u m=1
XRZ1 mz1 n1n VSS rppd w=0.5u l=7.92u m=1
XMN2 n1p INN t1 VSS sg13_lv_nmos w=13.2u l=0.239u ng=3 m=1
XMP2 n1p cm1 vdd vdd sg13_lv_pmos w=27.4u l=0.222u ng=6 m=1
XR1B n1p cm1 VSS rhigh w=0.5u l=53.2u m=1
XMP4 OUTN n1p vdd vdd sg13_lv_pmos w=117u l=0.222u ng=24 m=1
XMN4 OUTN cm2 VSS VSS sg13_lv_nmos w=8.76u l=0.406u ng=2 m=1
XR2B OUTN cm2 VSS rhigh w=0.5u l=56.4u m=1
XC2B OUTN cm2 cap_cmim w=2.71u l=2.71u m=1
XCM2 OUTN mz2 cap_cmim w=6.1u l=6.1u m=1
XRZ2 mz2 n1p VSS rppd w=0.5u l=7.92u m=1
XMIP ckb CLK vdd vdd sg13_lv_pmos w=2u l=0.13u ng=1 m=1
XMIN ckb CLK VSS VSS sg13_lv_nmos w=1u l=0.13u ng=1 m=1
XMRST OUTP ckb OUTN VSS sg13_lv_nmos w=3.16u l=0.13u ng=1 m=1
XMEQ n1n ckb n1p VSS sg13_lv_nmos w=1.93u l=0.13u ng=1 m=1
XMEQP n1n CLK n1p vdd sg13_lv_pmos w=1.93u l=0.13u ng=1 m=1
.ends DUT

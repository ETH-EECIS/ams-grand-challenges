* Memory mutant of Q1c/Q2c: the first baseline. It settles within 2 % when the input repeats, because the output keeps the last
* sample, and fails when the input changes sign between cycles.
.subckt DUT VSS CLK INP INN OUTP OUTN
XMBN nb nb VSS VSS sg13_lv_nmos w=4u l=0.5u ng=1 m=1
XRB vdd nb VSS rhigh w=0.5u l=12u m=1
XMT1 t1 nb VSS VSS sg13_lv_nmos w=40u l=0.5u ng=8 m=1
XMN1 n1n INP t1 VSS sg13_lv_nmos w=60u l=0.3u ng=12 m=1
XMN2 n1p INN t1 VSS sg13_lv_nmos w=60u l=0.3u ng=12 m=1
XMP1 n1n cm1 vdd vdd sg13_lv_pmos w=60u l=0.3u ng=12 m=1
XMP2 n1p cm1 vdd vdd sg13_lv_pmos w=60u l=0.3u ng=12 m=1
XR1A n1n cm1 VSS rhigh w=0.5u l=40u m=1
XR1B n1p cm1 VSS rhigh w=0.5u l=40u m=1
XMP3 OUTP n1n vdd vdd sg13_lv_pmos w=120u l=0.3u ng=24 m=1
XMP4 OUTN n1p vdd vdd sg13_lv_pmos w=120u l=0.3u ng=24 m=1
XMN3 OUTP cm2 VSS VSS sg13_lv_nmos w=8u l=0.5u ng=2 m=1
XMN4 OUTN cm2 VSS VSS sg13_lv_nmos w=8u l=0.5u ng=2 m=1
XR2A OUTP cm2 VSS rhigh w=0.5u l=40u m=1
XR2B OUTN cm2 VSS rhigh w=0.5u l=40u m=1
XC2A OUTP cm2 cap_cmim w=5u l=5u m=1
XC2B OUTN cm2 cap_cmim w=5u l=5u m=1
XCM1 OUTP mz1 cap_cmim w=6.5u l=6.5u m=1
XRZ1 mz1 n1n VSS rppd w=0.5u l=1.5u m=1
XCM2 OUTN mz2 cap_cmim w=6.5u l=6.5u m=1
XRZ2 mz2 n1p VSS rppd w=0.5u l=1.5u m=1
XMRST OUTP CLK OUTN vdd sg13_lv_pmos w=4u l=0.13u ng=1 m=1
.ends DUT

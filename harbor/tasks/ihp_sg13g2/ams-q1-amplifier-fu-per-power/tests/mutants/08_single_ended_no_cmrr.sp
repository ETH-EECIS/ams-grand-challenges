.subckt DUT VSS INP INN OUT IB
XMB IB IB VSS VSS sg13_lv_nmos w=2u l=1u ng=1 m=1
XMP OUT INP vdd vdd sg13_lv_pmos w=20u l=1u ng=4 m=1
XMN OUT INP VSS VSS sg13_lv_nmos w=10u l=1u ng=2 m=1
.ends DUT

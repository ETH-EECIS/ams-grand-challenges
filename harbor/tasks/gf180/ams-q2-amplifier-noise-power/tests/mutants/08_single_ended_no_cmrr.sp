.subckt DUT VSS INP INN OUT IB
XMB IB IB VSS VSS nfet_03v3 w=2u l=1u m=1
XMP OUT INP vdd vdd pfet_03v3 w=20u l=1u m=1
XMN OUT INP VSS VSS nfet_03v3 w=10u l=1u m=1
.ends DUT

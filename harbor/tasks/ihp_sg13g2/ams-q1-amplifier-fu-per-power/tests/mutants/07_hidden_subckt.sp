.subckt helper a b
XMH a b VSS VSS sg13_lv_nmos w=1u l=0.13u ng=1 m=1
.ends helper
.subckt DUT VSS INP INN OUT IB
XH1 OUT VSS helper
.ends DUT

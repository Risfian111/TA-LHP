"""Tulis tabel panas (satu per sumber arus), solusi_v3.inp, lanjut_v3.inp, dan rekap_v3.inp.  python mechanical/TULIS_BEBAN_V3.py"""
import csv, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); V3 = os.path.dirname(HERE); sys.path.insert(0, os.path.join(V3, "config")); import model_v3 as m3; mv = m3.mv; c = m3.konfigurasi(); G = m3.Geo(c); f = lambda n: open(os.path.join(HERE, n), "w", encoding="ascii", newline="\r\n")
for n, v in m3.baca("config", "current_sources.json")["sumber"].items():
    if not v["berkas"]: continue
    t, I, P = m3.sumber(c, n); q = P / (G.v_sel)
    with f("panas_%s.inp" % n) as o: o.write("! Panas volumetrik per sel, I^2 R / V, sumber %s\n*dim,QSEL,table,%d,1,1,time, , ,0\n" % (n, len(t))); [o.write("*taxis,QSEL(%d),1,%s\n" % (i + 1, ",".join("%.8g" % a for a in t[i:i + 10]))) for i in range(0, len(t), 10)]; [o.write("QSEL(%d,1,1) = %.9g\n" % (i + 1, a)) for i, a in enumerate(q)]; o.write("TAKHIR_=%.8g\n" % t[-1])
with f("solusi_v3.inp") as o:
    o.write("""! Solve transien V3. Parameter dari atur.inp: BTDT_ langkah maksimum (s), BTNS_ jumlah waktu simpan, BTEQ_ 1 = PCG, 0 = sparse.
! Langkah awal 0,5 s menggantikan 5 s pada V2, yang memicu peringatan initial time increment.
/solu
antype,4
kbc,1
*if,BTEQ_,eq,1,then
  eqslv,pcg,1.e-8
*else
  eqslv,sparse
*endif
thopt,quasi,5.e-002
nlhist,nsol,MAX_TEMP,temp,max
nlhist,nsol,MIN_TEMP,temp,min
""" + "".join("bfe,%s,hgen,,%%QSEL%%\n" % mv.NAMA[b].upper() for b in mv.SEL) + """autots,on
deltim,0.5,0.25,BTDT_
time,TAKHIR_
timint,on
outres,erase
outres,all,none
outres,nsol,-BTNS_
outres,fflux,-BTNS_
rescontrol,define,all,-10,2     ! titik lanjut, dua terakhir disimpan
cnvtol,heat,,1.e-003,,1.e-006
save
solve
finish
""")
with f("lanjut_v3.inp") as o: o.write("! Lanjutkan solve yang terputus dari titik lanjut terakhir di folder kerja yang sama.\n/solu\nantype,,rest\nsolve\nfinish\n")
p = open(os.path.join(m3.V2, "mechanical", "post_dat_v2.inp"), encoding="ascii").read(); x0 = (G.x0[0] + G.x1[0]) / 2e3
for a, b in {"(V2)": "(V3)", "@ID@ V2": "@ID@ V3", "ESEL,S,TYPE,,1,6": "ESEL,S,MAT,,1,6", "@X0@": "%.6g" % x0, "@DX@": "%.6g" % ((G.x0[1] - G.x0[0]) / 1e3), "@YS@": "%.6g" % (G.hs / 2e3), "@ZS@": "%.6g" % (G.zs / 1e3), "@ZD@": "%.6g" % (G.cz / 1e3), "@T0@": "%.6g" % c["suhu"]["T0_C"], "@ID@": "S01_A", "@TE@": "TAKHIR_-1", "@A1@": "BTA1_", "@A2@": "BTA2_", "@A3@": "BTA3_"}.items(): p = p.replace(a, b)
assert "@" not in p
with f("rekap_v3.inp") as o: o.write("! Acuan BTA1_..BTA3_ (K) dan TAKHIR_ (s) dibaca dari atur.inp dan panas_*.inp.\n" + p + "finish\n")
print("selesai")

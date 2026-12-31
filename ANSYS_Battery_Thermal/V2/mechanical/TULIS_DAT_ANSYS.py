"""Tulis berkas input ANSYS Mechanical APDL (.dat) lengkap untuk satu skenario V2 dari mesh heksahedral FEM V2.

  python mechanical/TULIS_DAT_ANSYS.py S01_A --level M01 [--keluaran berkas.dat]

Isi: simpul, SOLID278 per benda, kontak bonded CONTA174/TARGE170 dengan TCC manual, konveksi SURF152, panas HGEN bertabel waktu,
suhu awal, solve transien, rekap 50 waktu (satu jatuh di 1.168 s, tepat di puncak suhu S01), pemeriksaan terhadap FEM Python, dan gambar PNG. Perintah mengikuti ds.dat yang ditulis
ANSYS Mechanical 2024 R1 pada proyek V1. Berkas dibuat Python; status ANSYS tetap NOT_RUN sampai diselesaikan ANSYS berlisensi.
GUI: File > Read Input from, model termuat lalu berhenti sebelum solve. Batch: solve, rekap, dan gambar otomatis."""
import argparse, csv, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); V2 = os.path.dirname(HERE); sys.path[:0] = [os.path.join(V2, "python_fem"), os.path.join(V2, "config")]
from fem import *


def acuan(skenario, level, T0, nset=50):
    """Kenaikan suhu FEM Python pada mesh yang sama, diambil pada nset waktu simpan: (maks sel, rata-rata sel akhir, evaporator akhir)."""
    r = list(csv.reader(open(os.path.join(V2, "results", skenario, "FEM", level, "riwayat_waktu.csv"), encoding="utf-8"))); a = dict(zip(r[0], np.array(r[1:], float).T)); t = a["Time_s"]; j = [int(np.argmin(abs(t - t[-1] * k / nset))) for k in range(1, nset + 1)]
    return max(a["Tmaks_Cell%d_C" % i][j].max() for i in range(1, 7)) - T0, np.mean([a["Tavg_Cell%d_C" % i][-1] for i in range(1, 7)]) - T0, a["Tavg_evaporator_C"][-1] - T0


def arahkan(X, q, n):
    """Urutkan simpul muka supaya normal kaidah tangan kanan searah n (keluar dari bendanya)."""
    p = X[q]; v = np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 1]) @ np.asarray(n, float); q = q.copy(); q[v < 0] = q[v < 0][:, ::-1]; return q


def normal_muka(X, q):
    """Sumbu tegak lurus muka datar (0, 1, 2)."""
    return int(np.ptp(X[q[0]], axis=0).argmin())


def tulis(m, c, skenario, masukan, level, keluaran, ref, judul, dt=5.0, nset=50):
    G = m.G; no = np.zeros(m.n, np.int64); pk = np.flatnonzero(m.pakai); no[pk] = np.arange(1, len(pk) + 1); X = m.X; f = open(keluaran, "w", encoding="latin-1", newline="\r\n"); w = f.write; S = c["suhu"]; ada = sorted(m.simpul_benda); K, RC = m.K, m.RC; mt = c["material"]; ud = c["udara"]
    w("/batch\n/config,noeldb,1     ! hasil tidak disalin ke database\n! Dibuat oleh V2/mechanical/TULIS_DAT_ANSYS.py. Mesh %s dari FEM Python V2, bukan mesher ANSYS.\n! GUI: File > Read Input from. Model termuat dan berhenti sebelum solve. Batch: solve dan rekap otomatis.\n/title,%s\n/units,MKS\n/nopr\n/prep7\nSHPP,OFF,,NOWARN     ! bentuk elemen sudah diperiksa pada pembuat mesh\n/nolist\netcon,set\n/com,*********** Nodes for the whole assembly ***********\n" % (level, judul))
    w("nblock,3,,%d\n(1i9,3e20.9e3)\n" % len(pk)); np.savetxt(f, np.c_[no[pk], X[pk]], fmt="%9d%20.9E%20.9E%20.9E"); w("-1\n"); e0 = 0; tip = {}
    for t, b in enumerate(ada, 1):
        l, q = np.nonzero(m.body == b); dd = m.d[m.kel[b]]; n8 = no[np.c_[dd[l[:, None] * m.n2 + m.Q[q]], dd[(l[:, None] + 1) * m.n2 + m.Q[q]]]]; k = len(l); tip[b] = t; assert n8.min() > 0
        w('/com,*********** Elements for Body %d "%s" ***********\net,%d,278\neblock,19,solid,,%d\n(19i9)\n' % (t, NAMA[b], t, k)); np.savetxt(f, np.c_[np.full((k, 4), t), np.zeros((k, 4), int), np.full(k, 8), np.zeros(k, int), e0 + np.arange(1, k + 1), n8], fmt="%9d"* 19); w("-1\n"); e0 += k
    w("/com,*********** Send Materials ***********\ncsys,0\ntoffst,273.15\n")
    for b, t in tip.items():
        if b in SEL: r, cp = mt["LFP_Cell_Effective"]["rho"], mt["LFP_Cell_Effective"]["cp"]
        elif b in CU: r, cp = mt["Copper_Evaporator"]["rho"], mt["Copper_Evaporator"]["cp"]
        elif b == LIQ: raise SystemExit("Cairan jaket belum didukung penulis .dat")
        else: r, cp = ud["rho"], ud["cp"]
        assert abs(r * cp / RC[b] - 1) < 1e-12; w("MP,DENS,%d,%.8g,\nMP,C,%d,%.8g,\nMP,KXX,%d,%.8g,\nMP,KYY,%d,%.8g,\nMP,KZZ,%d,%.8g,\n" % (t, r, t, cp, t, K[0, b], t, K[1, b], t, K[2, b]))
    # Kontak: elemen kontak pada sisi sel, udara, atau tutup; target pada tembaga kotak. Muka berpasangan dan simpulnya berimpit.
    nt = len(tip); grup = {}
    for n, a, b, h in m.muka_kontak: grup.setdefault(n, []).append((a, b, h))
    for n, bl in grup.items():
        tid, cid = nt + 1, nt + 2; nt += 2; h = bl[0][2]; ka, tg = [], []
        for a, b, h_ in bl:
            assert h_ == h; ax = normal_muka(X, a); s = np.zeros(3); s[ax] = -1.0 if ax == 1 else np.sign(X[a[0]][:, ax].mean()); ka.append(arahkan(X, a, s)); tg.append(arahkan(X, b, -s))
        w('/com,*********** Create Contact "%s" ***********\n*set,tid,%d\n*set,cid,%d\nr,tid\nr,cid\net,tid,170\net,cid,174\n' % (n, tid, cid))
        for ty, q in ((cid, np.vstack(ka)), (tid, np.vstack(tg))): k = len(q); w("eblock,10,,,%d\n(15i9)\n" % k); np.savetxt(f, np.c_[e0 + np.arange(1, k + 1), np.full(k, ty), np.full((k, 2), cid), np.zeros(k, int), no[q]], fmt="%9d" * 9); w("-1\n"); e0 += k
        w("keyo,cid,1,2     ! hanya termal\nkeyo,cid,2,0\nkeyo,cid,4,0     ! titik Gauss\nkeyo,cid,7,0\nkeyo,cid,8,0\nkeyo,cid,9,1     ! abaikan celah awal\nkeyo,cid,10,0\nkeyo,cid,12,5    ! bonded always\nkeyo,cid,18,1\nrmod,cid,3,10.      ! FKN\nrmod,cid,5,0.       ! ICONT\nrmod,cid,6,0.       ! PINB\nrmod,cid,10,0.      ! CNOF\nrmod,cid,12,0.      ! FKT\nrmod,cid,14,%.8g ! TCC\n" % h)
    w("nsel,all\nesel,all\n")
    for b in SEL: w("esel,s,type,,%d\ncm,%s,elem\nesel,all\n" % (tip[b], NAMA[b].upper()))
    cu = [tip[b] for b in CU if b in tip]; w("esel,s,type,,%d,%d\ncm,EVAPORATOR_01,elem\nesel,all\n" % (min(cu), max(cu))); assert cu == list(range(min(cu), max(cu) + 1)); nt += 1; q = []
    for p in m.muka_luar: ax = normal_muka(X, p); s = np.zeros((len(p), 3)); s[:, ax] = np.sign(X[p[:, 0], ax]); v = np.einsum("ij,ij->i", np.cross(X[p[:, 2]] - X[p[:, 0]], X[p[:, 3]] - X[p[:, 1]]), s); p = p.copy(); p[v < 0] = p[v < 0][:, ::-1]; q.append(p)
    q = np.vstack(q); k = len(q); w('/com,*********** Create "Konveksi_luar" ***********\net,%d,152\neblock,10,,,%d\n(15i9)\n' % (nt, k)); np.savetxt(f, np.c_[e0 + np.arange(1, k + 1), np.full((k, 3), nt), np.zeros(k, int), no[q]], fmt="%9d" * 9); w("-1\nkeyop,%d,8,2\nkeyop,%d,13,0\n" % (nt, nt)); e0 += k
    d = np.genfromtxt(os.path.join(V2, "thermal_inputs", masukan), delimiter=",", names=True, encoding="utf-8-sig"); t = d["Time_s"]; qv = d["Current_A"] ** 2 * c["listrik"].get("skala_arus", 1.0) ** 2 * c["listrik"]["R_sel_ohm"] / G.v_sel; n = len(t)
    w("/com,*********** Panas volumetrik I^2 R / V, sama untuk enam sel seri ***********\n*DIM,QSEL,TABLE,%d,1,1,TIME, , ,0\n" % n)
    for i in range(0, n, 10): w("*TAXIS,QSEL(%d),1,%s\n" % (i + 1, ",".join("%.8g" % v for v in t[i:i + 10])))
    for i, v in enumerate(qv): w("QSEL(%d,1,1) = %.9g\n" % (i + 1, v))
    w("tunif,%.8g\n/gst,on,on\nfini\n/com,--- Elemen padat %d, kontak dan target %d, konveksi %d, simpul %d\n" % (S["T0_C"], m.elemen, e0 - m.elemen - k, k, len(pk)))
    w("/com,*************************    SOLUTION       ********************************\n/solu\nantype,4\nkbc,1\ncntr,print,1\nrescontrol,,none\nthopt,quasi,5.e-002\nnlhist,nsol,MAX_TEMP,temp,max\nnlhist,nsol,MIN_TEMP,temp,min\nesel,s,type,,%d\nnsle\nsf,all,conv,%.8g,%.8g\nnsel,all\nesel,all\n" % (nt, c["batas"]["h_luar_W_m2K"], S["T_lingkungan_C"]))
    for b in SEL: w("bfe,%s,hgen,,%%QSEL%%\n" % NAMA[b].upper())
    w("autots,on\ndeltim,%g,1,%g,OFF\ntime,%.8g\ntimint,on\noutres,erase\noutres,all,none\noutres,nsol,-%d\noutres,rsol,-%d\noutres,fflux,-%d\ncnvtol,heat,,1.e-003,,1.e-006\n! Di GUI berhenti di sini, sebelum solve.\n*get,ANSINTER_,active,,int\n*if,ANSINTER_,ne,0,then\n/eof\n*endif\nsave\nsolve\nfinish\n" % (dt, dt, t[-1], nset, nset, nset))
    p = open(os.path.join(HERE, "post_dat_v2.inp"), encoding="ascii").read(); x0 = (G.x0[0] + G.x1[0]) / 2e3; ganti = {"@X0@": "%.6g" % x0, "@DX@": "%.6g" % ((G.x0[1] - G.x0[0]) / 1e3), "@YS@": "%.6g" % (G.hs / 2e3), "@ZS@": "%.6g" % (G.zs / 1e3), "@ZD@": "%.6g" % (G.cz / 1e3), "@T0@": "%.6g" % S["T0_C"], "@ID@": skenario, "@TE@": "%.0f" % (t[-1] - 1)}
    for i, v in enumerate(ref, 1): ganti["@A%d@" % i] = "%.5f" % v
    for a, v in ganti.items(): p = p.replace(a, v)
    assert "@" not in p; w(p); w("finish\n/exit,nosave\n"); f.close(); return dict(simpul=len(pk), elemen_padat=int(m.elemen), elemen_total=int(e0), ukuran_MB=round(os.path.getsize(keluaran) / 1e6, 1), acuan_K=[round(v, 5) for v in ref])


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("skenario"); p.add_argument("--level", default="M01"); p.add_argument("--keluaran"); A = p.parse_args(); SC = json.load(open(os.path.join(V2, "config", "scenarios.json"), encoding="utf-8"))["skenario"][A.skenario]
    if SC["status_data"] == "PENDING_DATA": sys.exit("%s: PENDING_DATA. %s" % (A.skenario, SC["catatan"]))
    if SC["ubah"].get("pendinginan") == "B": sys.exit("Kelompok B belum tersedia dalam bentuk .dat. Pakai jalur Workbench.")
    c = konfigurasi(SC["ubah"]); m = ModelFEM(c, c["mesh"][A.level]); out = A.keluaran or os.path.join(HERE, "%s_V2_%s.dat" % (A.skenario, A.level)); r = tulis(m, c, A.skenario, SC["masukan"], A.level, out, acuan(A.skenario, A.level, c["suhu"]["T0_C"]), "%s V2 pack LiFePO4 6S, mesh %s" % (A.skenario, A.level)); print(os.path.basename(out), json.dumps(r))

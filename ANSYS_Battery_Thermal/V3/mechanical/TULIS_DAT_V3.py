"""Tulis model ANSYS Mechanical APDL V3 yang ringkas: heksahedral penuh M01-M08, tanpa mesher ANSYS dan tanpa MultiZone.
  python mechanical/TULIS_DAT_V3.py M01 [M02 ...]     -> mechanical/dat/S01_A_V3_<level>.dat
Berkas memuat satu lapis simpul dan elemen penampang y-z. ANSYS menggandakannya sepanjang x dengan NGEN dan EGEN, jadi 30 juta elemen
cukup ditulis dalam beberapa puluh MB. Benda ditetapkan dari titik pusat elemen (ESEL,CENT), muka kontak dengan ESURF.
Kontak memakai simpul rangkap: dasar sel dan udara ruang baterai terhadap lantai, tepi tutup terhadap cincin."""
import csv, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); V3 = os.path.dirname(HERE); sys.path.insert(0, os.path.join(V3, "config")); import model_v3 as m3
fem, J, mh = m3.pasang(); mv = m3.mv      # TYPE elemen = 1 + tanda pipa (semuanya SOLID278), MAT = nomor benda


def penampang(c, lv):
    fem.mesh_yz.n = tuple(lv["cincin"]); G, x, y, z, s = mh.garis(c, lv); P, Q, tag = fem.mesh_yz(G, y, z, s); return G, x, P, Q, np.where(tag > 3, 0, tag)


def susunan(G, x, P, Q):
    """Penomoran simpul: lapis k memuat S simpul = penampang + rangkap lantai + rangkap garis tutup. Tutup di x = +-cx punya dua lapis tambahan."""
    e = 1e-6; n2 = len(P); g = G.g; lan = np.flatnonzero((abs(P[:, 0]) < e) & (abs(P[:, 1]) < G.cz - e)); ce = P[Q].mean(1); qt = np.flatnonzero((ce[:, 0] > G.H) & (ce[:, 1] > g["tutup_z0"]) & (ce[:, 1] < g["tutup_z1"])); nt = np.unique(Q[qt]); gar = nt[np.isin(np.round(abs(P[nt, 1]), 6), round(G.cz, 6))]
    S = n2 + len(lan) + len(gar); u = np.arange(n2); r1 = u.copy(); r1[lan] = n2 + np.arange(len(lan)); r2 = u.copy(); r2[gar] = n2 + len(lan) + np.arange(len(gar)); nx = len(x) - 1; k0, k1 = int(np.argmin(abs(x + G.cx))), int(np.argmin(abs(x - G.cx))); qf = np.flatnonzero((ce[:, 0] > 0) & (abs(ce[:, 1]) < G.cz) & (abs(P[Q, 0]) < e).any(1))
    eL = np.full(n2, -1); eL[nt] = np.arange(len(nt)); A = (nx + 1) * S; return dict(S=S, n2=n2, lan=lan, gar=gar, nt=nt, qf=qf, qt=qt, r1=r1, r2=r2, u=u, k0=k0, k1=k1, nx=nx, eL=A + eL, eR=A + len(nt) + eL, total=A + 2 * len(nt))


def segmen(Q, s):
    """[(elemen penampang, simpul sisi kiri, simpul sisi kanan, lapis awal, jumlah lapis)]. Nomor simpul mulai 0."""
    k0, k1, nx, S = s["k0"], s["k1"], s["nx"], s["S"]; u, r1, r2 = s["u"], s["r1"], s["r2"]; biasa = np.setdiff1d(np.arange(len(Q)), np.r_[s["qf"], s["qt"]]); f = lambda r, k: r + k * S; o = [(biasa, f(u, 0), f(u, 1), 0, nx)]
    for q in (s["qf"], s["qt"]): o += [(q, f(u, 0), f(u, 1), 0, k0), (q, f(u, k1), f(u, k1 + 1), k1, nx - k1)]
    o += [(s["qf"], f(u, k0), f(r1, k0 + 1), k0, 1), (s["qf"], f(r1, k0 + 1), f(r1, k0 + 2), k0 + 1, k1 - k0 - 2), (s["qf"], f(r1, k1 - 1), f(u, k1), k1 - 1, 1)]
    o += [(s["qt"], s["eL"], f(r2, k0 + 1), k0, 1), (s["qt"], f(r2, k0 + 1), f(r2, k0 + 2), k0 + 1, k1 - k0 - 2), (s["qt"], f(r2, k1 - 1), s["eR"], k1 - 1, 1)]; return o


def kotak_benda(G):
    """Aturan benda berurutan, yang belakangan menimpa. (benda, [rentang x, y, z atau None], tanda pipa atau None). Isi sama dengan model_v3.benda."""
    g, t = G.g, G.t; B = 1e3; cx, cz, s0, s1, H, hs, zs, w = G.cx, G.cz, G.s0, G.s1, G.H, G.hs, G.zs, G.cz + G.t; px = g.get("pipa_x0"); L = []; a = lambda b, x=None, y=None, z=None, tag=None: L.append((b, (x, y, z), tag))
    a(mv.JEV, (-B, s0)); a(mv.JCC, (s0, B)); a(mv.JEVE, (-B, -cx - t), None, (-w, w)); a(mv.JCCE, (cx + t, B), None, (-w, w)); a(mv.PIPE, (px, s0), None, None, 1); a(mv.APIPE, (px, s0), None, None, 2)
    for z in ((-B, -w), (w, B)): a(mv.PART, (s0, s1), None, z)
    a(mv.APIPE, (s0, s1), None, None, 2); a(mv.APIPE, (s0, s1), None, None, 3); a(mv.WIN, (-cx - t, cx + t), None, (-w, w)); r = (0, H); a(mv.GAP, (-cx, cx), r, (-cz, cz)); a(mv.ENDL, (-cx, G.x0[0]), r, (-cz, cz)); a(mv.ENDR, (G.x1[-1], cx), r, (-cz, cz))
    for z in ((-cz, -zs), (zs, cz)): a(mv.SIDE, (-cx, cx), r, z)
    a(mv.HEAD, (-cx, cx), (hs, H), (-cz, cz)); [a(i + 1, (G.x0[i], G.x1[i]), (0, hs), (-zs, zs)) for i in range(6)]
    for x in ((-B, -G.X + t), (G.X - t, B)): a(mv.WOUT, x)
    for z in ((-B, -G.Z + t), (G.Z - t, B)): a(mv.WOUT, None, None, z)
    a(mv.FLOOR, None, (-B, 0)); a(mv.RING, None, (H, B)); a(mv.SLOT, (-cx, cx), (H, B), (-cz, cz)); a(mv.LID, (-cx, cx), (H, B), (g["tutup_z0"], g["tutup_z1"]))
    if G.terminal: [a(b, (x0, x1), (y0, y1), (z0, z1)) for x0, x1, y0, y1, z0, z1, b in m3.terminal(G)]
    return L


def tulis(nama, keluaran, c=None):
    c = c or m3.konfigurasi(); lv = m3.level(nama, "FEM"); G, x, P, Q, tag = penampang(c, lv); s = susunan(G, x, P, Q); K, RC = mv.material(c, G); mt, ud, kt = c["material"], c["udara"], c["kontak"]; f = open(keluaran, "w", encoding="ascii", newline="\r\n"); w = f.write; n2, S = s["n2"], s["S"]; X2 = np.r_[P, P[s["lan"]], P[s["gar"]]] * 1e-3; x = np.asarray(x) * 1e-3; nel = s["nx"] * len(Q)
    w("! Model V3 %s, target %d elemen, dibangkitkan %d elemen SOLID278. Dibuat mechanical/TULIS_DAT_V3.py.\n! Hanya model. Solve ada di solusi_v3.inp, rekap di rekap_v3.inp. Jangan dijalankan dari /SOLU.\n/title,S01_A V3 pack LiFePO4 6S, mesh %s\n/units,MKS\n/nopr\n/prep7\nSHPP,OFF,,NOWARN\net,1,278\net,2,278\net,3,278\net,4,278\n" % (nama, m3.baca("config", "mesh_levels.json")["level"][nama]["target_elemen"], nel, nama))
    w("nblock,3,,%d\n(1i9,3e20.9e3)\n" % S); np.savetxt(f, np.c_[np.arange(1, S + 1), np.full(S, x[0]), X2], fmt="%9d%20.9E%20.9E%20.9E"); w("-1\n"); [w("ngen,2,%d,1,%d,1,%.10g\n" % (k * S, S, x[k] - x[0])) for k in range(1, s["nx"] + 1)]
    m = len(s["nt"]); E = np.r_[np.c_[np.full(m, x[s["k0"]]), P[s["nt"]] * 1e-3], np.c_[np.full(m, x[s["k1"]]), P[s["nt"]] * 1e-3]]; w("nblock,3,,%d\n(1i9,3e20.9e3)\n" % (2 * m)); np.savetxt(f, np.c_[(s["nx"] + 1) * S + np.arange(1, 2 * m + 1), E], fmt="%9d%20.9E%20.9E%20.9E"); w("-1\n"); e0 = 0
    for q, a, b, k, n in segmen(Q, s):
        if n < 1 or not len(q): continue
        h = np.c_[a[Q[q]], b[Q[q]]] + 1; r = len(q); assert h.min() > 0; w("eblock,19,solid,,%d\n(19i9)\n" % r); np.savetxt(f, np.c_[np.ones(r, int), 1 + tag[q], np.ones(r, int), np.ones(r, int), np.zeros((r, 4), int), np.full(r, 8), np.zeros(r, int), e0 + np.arange(1, r + 1), h].astype(np.int64), fmt="%9d" * 19); w("-1\n")
        if n > 1: w("egen,%d,%d,%d,%d,1\n" % (n, S, e0 + 1, e0 + r))
        e0 += r * n
    assert e0 == nel; w("nsle,s\nnsel,inve\nndele,all\nallsel,all\n! Simpul rangkap yang tidak terpakai sudah dihapus.\ntoffst,273.15\n"); L = kotak_benda(G); rp = lambda v: "%.9g" % (v * 1e-3)
    for b, R, t in L:
        p = "s"
        if t is not None: w("esel,s,type,,%d\n" % (1 + t)); p = "r"
        for ax, v in zip("xyz", R):
            if v is not None: w("esel,%s,cent,%s,%s,%s\n" % (p, ax, rp(v[0]), rp(v[1]))); p = "r"
        w("emodif,all,mat,%d\n" % b)
    w("esel,all\n"); ada = sorted({b for b, _, _ in L}); lfp, cu = mt["LFP_Cell_Effective"], mt["Copper_Evaporator"]
    for b in ada:
        r, cp = (lfp["rho"], lfp["cp"]) if b <= 6 else (cu["rho"], cu["cp"]) if b in mv.CU + [mv.TERM] else (ud["rho"], ud["cp"]); assert abs(r * cp / RC[b] - 1) < 1e-12
        w("! %s\nmp,dens,%d,%.8g\nmp,c,%d,%.8g\nmp,kxx,%d,%.8g\nmp,kyy,%d,%.8g\nmp,kzz,%d,%.8g\n" % (mv.NAMA[b], b, r, b, cp, b, K[0, b], b, K[1, b], b, K[2, b]))
    X, Y, Z = "x", "y", "z"; cx, cz, H = G.cx / 1e3, G.cz / 1e3, G.H / 1e3; z0, z1 = [G.g["tutup_z%d" % i] / 1e3 for i in (0, 1)]; ch = [mv.GAP, mv.SIDE, mv.ENDL, mv.ENDR]
    def muka(mat, bid):
        """Elemen permukaan pada muka bebas benda terpilih yang seluruh simpulnya ada di bidang bid."""
        w("esel,s,mat,,%d\n" % mat[0]); [w("esel,a,mat,,%d\n" % b) for b in mat[1:]]
        for q in bid: w("nsle,s\n"); [w("nsel,r,loc,%s,%.9g,%.9g\n" % (a, l - 1e-7, h + 1e-7)) for a, l, h in q]; w("esurf\n")
    alas = [(Y, 0, 0), (X, -cx, cx), (Z, -cz, cz)]; tepi = [[(X, v, v), (Y, H, H + G.t / 1e3), (Z, z0, z1)] for v in (-cx, cx)] + [[(Z, v, v), (Y, H, H + G.t / 1e3), (X, -cx, cx)] for v in (z0, z1) if abs(abs(v) - cz) < 1e-9]; nt = 100
    for nm, a, b, bid, h in (("sel ke lantai", mv.SEL, [mv.FLOOR], [alas], kt["sel_lantai_W_m2K"]), ("udara ke lantai", ch, [mv.FLOOR], [alas], kt["udara_lantai_W_m2K"]), ("tutup ke cincin", [mv.LID], [mv.RING], tepi, kt["tutup_cincin_W_m2K"])):
        t, k = nt + 1, nt + 2; nt += 2; w("! Kontak %s, TCC %g W/m2K\n*set,tid,%d\n*set,cid,%d\nr,tid\nr,cid\net,tid,170\net,cid,174\n" % (nm, h, t, k)); w("type,cid\nreal,cid\nmat,cid\n"); muka(a, bid); w("type,tid\nreal,cid\nmat,cid\n"); muka(b, bid); w("keyo,cid,1,2\nkeyo,cid,2,0\nkeyo,cid,4,0\nkeyo,cid,7,0\nkeyo,cid,8,0\nkeyo,cid,9,1\nkeyo,cid,10,0\nkeyo,cid,12,5\nkeyo,cid,18,1\nrmod,cid,3,10.\nrmod,cid,5,0.\nrmod,cid,6,0.\nrmod,cid,10,0.\nrmod,cid,12,0.\nrmod,cid,14,%.8g\n" % h)
    w("allsel,all\n"); [w("esel,s,mat,,%d\ncm,%s,elem\n" % (b, mv.NAMA[b].upper())) for b in mv.SEL]; w("esel,s,mat,,%d,%d\ncm,EVAPORATOR_01,elem\nesel,all\n" % (min(mv.CU), max(mv.CU))); assert mv.CU == list(range(min(mv.CU), max(mv.CU) + 1)); C = c["suhu"]
    w("tunif,%.8g\n! Konveksi luar, dasar kotak adiabatik\n" % C["T0_C"]); [w("nsel,s,loc,%s,%.9g,%.9g\nsf,all,conv,%.8g,%.8g\n" % (a, v - 1e-7, v + 1e-7, c["batas"]["h_luar_W_m2K"], C["T_lingkungan_C"])) for a, v in ((X, -G.X / 1e3), (X, G.X / 1e3), (Z, -G.Z / 1e3), (Z, G.Z / 1e3), (Y, G.ytop / 1e3))]; w("nsel,all\n")
    # Catatan mesh yang ditulis ANSYS sendiri
    w("*dim,JB_,array,%d,2\n*do,I_,1,%d\n  esel,s,mat,,I_\n  esel,r,type,,1,4\n  *get,JB_(I_,1),elem,,count\n  nsle,s\n  *get,JB_(I_,2),node,,count\n*enddo\nallsel,all\nesel,s,type,,1,4\n*get,NE_,elem,,count\nallsel,all\n*get,NN_,node,,count\n*cfopen,mesh_ansys,csv\n*vwrite\n('Benda,Elemen,Simpul')\n*vwrite,SEQU,JB_(1,1),JB_(1,2)\n(F4.0,2(',',F12.0))\n*vwrite,NE_,NN_\n('0.,',F12.0,',',F12.0)\n*cfclos\n*if,NE_,ne,%d,then\n/com,*** JUMLAH ELEMEN SALAH ***\n/eof\n*endif\n" % (max(ada), max(ada), nel)); w("finish\n"); f.close()
    return dict(level=nama, elemen=nel, simpul_dipakai=int((s["nx"] + 1) * s["n2"] + (len(s["lan"])) * (s["k1"] - s["k0"] - 1) + len(s["gar"]) * (s["k1"] - s["k0"] - 1) + 2 * m), lapis_x=s["nx"], segiempat=len(Q), ukuran_MB=round(os.path.getsize(keluaran) / 1e6, 1))


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "dat"), exist_ok=True)
    for n in sys.argv[1:] or m3.LEVEL: print(json.dumps(tulis(n, os.path.join(HERE, "dat", "S01_A_V3_%s.dat" % n))), flush=True)

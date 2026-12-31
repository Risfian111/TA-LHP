"""Bangun geometri termal V3 untuk jalur Workbench. Butuh cadquery-ocp-novtk.
  python geometry/BUILD_GEOMETRY_V3.py
Perbaikan atas V2: komponen KOTAK (31 benda) gagal di MultiZone karena benda besar bersisi banyak jejak benda tetangga. Di sini semua benda
KOTAK dipotong pada bidang yang sama (x, y, z), jadi setiap potongan berupa balok bersisi enam atau prisma sejajar x yang bisa disapu.
Nama potongan: <nama V2>__<nomor>. Terminal diambil dari CAD: pelat berujung bulat dan tiang silinder.
Keluaran: BTMS_LHP_Thermal_Geometry_V3.step, BODY_TABLE_V3.json, CONTACT_TABLE_V3.json, audit/validasi_geometri_v3.csv"""
import csv, itertools, json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); V3 = os.path.dirname(HERE); sys.path[:0] = [os.path.join(V3, "config")]; import model_v3 as m3; mv = m3.mv; sys.path.insert(0, os.path.join(m3.V2, "geometry")); import BUILD_GEOMETRY_V2 as B2
from BUILD_GEOMETRY_V2 import balok, silinder, solid, ukur, isi, potong, BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepCheck_Analyzer, tulis_step, baca_step, gp_Ax2, gp_Pnt, gp_Dir, BRepPrimAPI_MakeCylinder
from DAFTAR_KONTAK import bagian, muka, luas
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Plane
from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_EDGE
c = m3.konfigurasi(); G = m3.Geo(c); G2 = mv.Geo(c); V = []; ok = lambda n, b, t: (V.append([n, "PASS" if b else "FAIL", t]), print("%-4s %-52s %s" % (V[-1][1], n, t), flush=True))


def pelat(x, z0, z1):
    """Pelat terminal: kedua ujungnya setengah lingkaran seperti pada CAD (selisih 4,55 mm3 dari balok)."""
    r = m3.T_LEBAR / 2; s = balok(x - r, x + r, G.hs, G.hs + m3.T_PELAT, z0 + r, z1 - r)
    for z in (z0 + r, z1 - r): s = BRepAlgoAPI_Fuse(s, BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x, G.hs, z), gp_Dir(0, 1, 0)), r, m3.T_PELAT).Shape()).Shape()
    u = ShapeUpgrade_UnifySameDomain(s, True, True, True); u.Build(); return solid(u.Shape())[0]


def terminal_cad():
    """[(nama, pelat berujung bulat atau silinder tiang)] dari ukuran yang dibaca pada CAD. Tiang di sisi z negatif bergeser 0,153 mm pada CAD (logs/ekstraksi_cad.log V2)."""
    r = []
    for i in range(6):
        x = (G.x0[i] + G.x1[i]) / 2
        for s, n in ((-1, "A"), (1, "B")): r += [("Terminal_%02d%s_Pelat" % (i + 1, n), pelat(x, *sorted((s * m3.T_Z0, s * m3.T_Z1)))), ("Terminal_%02d%s_Tiang" % (i + 1, n), BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x, G.hs + m3.T_PELAT, 16.395 if s > 0 else -16.548), gp_Dir(0, 1, 0)), m3.T_LEBAR / 2, m3.T_TIANG).Shape())]
    return r


def pecah(n, m, s, bid):
    """Potong solid pada bidang yang benar-benar melewatinya. Pipa dan isinya hanya dipotong pada x."""
    b = ukur(s)[2]; g = [[b[a]] + [v for v in bid[a] if b[a] + 1e-6 < v < b[a + 3] - 1e-6] + [b[a + 3]] for a in range(3)]
    if n.startswith(("Cu_Wick", "Air_Tube", "Air_Partition")): g[1], g[2] = [b[1], b[4]], [b[2], b[5]]
    if n.startswith(("Cu_Partition",)) or n.endswith("_C"): g[1], g[2] = [b[1], b[4]], [b[2], b[5]]
    k = list(itertools.product(*[list(zip(q, q[1:])) for q in g]))
    if len(k) == 1: return [(n, m, s)]
    r = []
    for (x, y, z) in k:
        for q in solid(BRepAlgoAPI_Common(s, balok(*x, *y, *z)).Shape()):
            if isi(q) > 1e-6: r.append(q)
    return [("%s__%02d" % (n, i + 1), m, q) for i, q in enumerate(r)]


def jenis(s):
    """Cara mesh: balok bersisi enam segi empat, prisma sejajar satu sumbu (dua alas sama luas, isi = alas x panjang), atau bebas."""
    F, LF = [], []; v, _, b, _ = ukur(s); e = TopExp_Explorer(s, TopAbs_FACE)
    while e.More():
        f = e.Current(); a = BRepAdaptor_Surface(B2.TopoDS.Face_s(f)); n = 0; q = TopExp_Explorer(f, TopAbs_EDGE)
        while q.More(): n += 1; q.Next()
        d = a.Plane().Axis().Direction() if a.GetType() == GeomAbs_Plane else None; F.append((None if d is None else int(np.argmax(np.abs([d.X(), d.Y(), d.Z()]))), n)); LF.append(luas(f)); e.Next()
    if len(F) == 6 and all(a is not None and n == 4 for a, n in F): return "balok"
    for ax in range(3):
        A = [luas_f for (q, _), luas_f in zip(F, LF) if q == ax]
        if len(A) == 2 and abs(A[0] - A[1]) < 1e-6 * A[0] and abs(A[0] * (b[ax + 3] - b[ax]) - v) < 1e-5 * v: return "prisma_%s" % "xyz"[ax]
    return "bebas"


if __name__ == "__main__":
    t0 = time.time(); B = []; X = [-G.X + G.t, -G.cx - G.t, -G.cx, G.g["pipa_x0"], G.s0, G.s1, G.cx, G.cx + G.t, G.X - G.t]; w = G.cz + G.t; Zb = [-G.Z + G.t, -w, -G.cz, G.cz, w, G.Z - G.t]; T = terminal_cad()
    for n, m, s in B2.benda_termal(G2):
        if n == "Air_Headspace": s = potong(s, *[q for _, q in T])
        B += pecah(n, m, s, (X, [0.0, G.H], Zb)) if bagian(n) == "KOTAK" else [(n, m, s)]
    B += [(n, "Copper_Evaporator", solid(s)[0]) for n, s in T]; wm = {"LFP_Cell_Effective": "#2f7fd6", "Copper_Evaporator": "#c77b4a"}; path = os.path.join(HERE, "BTMS_LHP_Thermal_Geometry_V3.step"); tulis_step([(n, s, "#c9cdd3" if n[:4] == "Term" else wm.get(m, "#dfe9f2")) for n, m, s in B], path, "BTMS_LHP_Thermal_Geometry_V3"); R = []; print("%d benda, %.0f s" % (len(B), time.time() - t0), flush=True)
    for n, m, s in B: v, p, b, l = ukur(s); R.append(dict(nama=n, induk=n.split("__")[0], bagian="RUANG" if n[:4] == "Term" else bagian(n), jenis=jenis(s), material=m, volume_mm3=round(v, 4), pusat_mm=[round(q, 5) for q in p], kotak_mm=[round(q, 5) for q in b], luas_mm2=round(l, 3), sah=BRepCheck_Analyzer(s).IsValid()))
    json.dump(dict(satuan="mm", jumlah=len(R), benda=R), open(os.path.join(HERE, "BODY_TABLE_V3.json"), "w"), indent=0); tot = sum(r["volume_mm3"] for r in R); amp = 2 * G.X * (G.ytop + G.t) * 2 * G.Z; ok("Semua solid sah", all(r["sah"] for r in R), "%d benda" % len(R)); ok("Jumlah volume = amplop kotak", abs(tot - amp) < 1e-6 * amp, "%.3f terhadap %.3f mm3" % (tot, amp)); ind = {}; [ind.__setitem__(r["induk"], ind.get(r["induk"], 0) + r["volume_mm3"]) for r in R]; T2 = {t["nama"]: t["volume_mm3"] for t in json.load(open(os.path.join(m3.V2, "geometry", "simplified", "BODY_TABLE_V2.json")))["benda"]}; vt = sum(v for k, v in ind.items() if k[:4] == "Term"); ok("Volume tiap benda induk = V2", max(abs(ind[k] - v) for k, v in T2.items() if k != "Air_Headspace") < 1e-2 and abs(ind["Air_Headspace"] + vt - T2["Air_Headspace"]) < 1e-2, "49 induk; ruang atas berkurang %.1f mm3 oleh terminal" % vt)
    cad = dict(baca_step(os.path.join(m3.V2, "geometry", "original_CAD", "BATERAI_EVAPORATOR_CAD_CELAH19.step"))); vc = [ukur(s) for n, s in cad.items() if n.startswith("CAD_batrai")]; pel = [v for v in vc if 100 < v[0] < 105]; tg = [v for v in vc if 20 < v[0] < 24]; ok("Terminal = CAD (24 solid, volume dan posisi)", len(pel) == len(tg) == 12 and abs(sum(v[0] for v in pel + tg) - vt) < 1e-3 * vt and max(min(np.linalg.norm(np.array(v[1]) - r["pusat_mm"]) for r in R if r["nama"][:4] == "Term") for v in pel + tg) < .02, "volume %.1f terhadap CAD %.1f mm3" % (vt, sum(v[0] for v in pel + tg))); j = {}; [j.__setitem__(r["jenis"], j.get(r["jenis"], 0) + 1) for r in R]; ok("Semua benda KOTAK bisa disapu", all(r["jenis"] != "bebas" for r in R if r["bagian"] == "KOTAK"), str(j))
    # Kontak antarkomponen: bidang sentuh sejajar yang beririsan
    M = [(r, muka(s)) for r, (_, _, s) in zip(R, B)]; k = c["kontak"]; K = []
    for (a, fa), (b, fb) in itertools.combinations(M, 2):
        if a["bagian"] == b["bagian"] or any(min(a["kotak_mm"][i + 3], b["kotak_mm"][i + 3]) - max(a["kotak_mm"][i], b["kotak_mm"][i]) < -1e-6 for i in range(3)): continue
        A = 0.0
        for ka, f in fa:
            for kb, g in fb:
                if ka == kb: q = BRepAlgoAPI_Common(f, g).Shape(); v = luas(q) if q is not None else 0; A += v if v > 1e-3 else 0
        if A > 0: s = {a["induk"], b["induk"]}; K.append(dict(a=a["nama"], b=b["nama"], luas_mm2=round(A, 4), tcc_W_m2K=k["tutup_cincin_W_m2K"] if s == {"Cu_Lid", "Cu_Ring_Top"} else (k["sel_lantai_W_m2K"] if any(x[:3] == "Bat" for x in s) else k["udara_lantai_W_m2K"]) if "Cu_Floor" in s else 1e5))
    A = lambda f: sum(q["luas_mm2"] for q in K if f(q)); fl = lambda q: "Cu_Floor" in q["a"] + q["b"]; ok("Luas kontak lantai = 304 x 105", abs(A(fl) - 31920) < .05, "%.2f mm2, dasar sel %.2f mm2" % (A(fl), A(lambda q: fl(q) and "Battery" in q["a"] + q["b"]))); ok("Luas kontak tutup-cincin = 1008", abs(A(lambda q: q["tcc_W_m2K"] == 250 and "Cu_Lid" in q["a"] + q["b"]) - 1008) < .05, "%d pasangan kontak" % len(K)); json.dump(dict(jumlah_kontak=len(K), kontak=K), open(os.path.join(HERE, "CONTACT_TABLE_V3.json"), "w"), indent=0)
    with open(os.path.join(V3, "audit", "validasi_geometri_v3.csv"), "w", newline="", encoding="utf-8-sig") as f: w_ = csv.writer(f); w_.writerow(["Pemeriksaan", "Status", "Bukti"]); w_.writerows(V)
    print("%.0f s" % (time.time() - t0)); sys.exit(any(v[1] == "FAIL" for v in V))

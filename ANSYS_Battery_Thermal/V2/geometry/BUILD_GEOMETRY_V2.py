"""Bangun geometri V2 dengan OpenCASCADE dan tulis STEP bernama.

  python BUILD_GEOMETRY_V2.py          butuh: pip install cadquery-ocp-novtk

detailed/BTMS_LHP_High_Fidelity_Geometry_V2.step     solid CAD asli (tidak diubah) + kabel AWG 10 jalur skematik
simplified/BTMS_LHP_Thermal_Geometry_V2.step         benda termal: sel, tembaga, udara. Sentuhan antarbenda persis, tanpa tumpang tindih
simplified/BODY_TABLE_V2.json                        nama, material, volume, pusat, kotak batas: dipakai skrip SpaceClaim dan Mechanical
audit/hasil_validasi_geometri.json, audit/perbandingan_geometri.csv"""
import csv, itertools, json, os, sys
import numpy as np
from OCP.gp import gp_Pnt, gp_Ax2, gp_Dir, gp_Vec, gp_Circ
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Common
from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipe
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire, BRepBuilderAPI_MakeFace
from OCP.GeomAPI import GeomAPI_PointsToBSpline
from OCP.TColgp import TColgp_Array1OfPnt
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID, TopAbs_FACE
from OCP.TopoDS import TopoDS
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
HERE = os.path.dirname(os.path.abspath(__file__)); V2 = os.path.dirname(HERE); sys.path[:0] = [HERE, os.path.join(V2, "config")]
from cad_io import tulis_step, baca_step
from model_v2 import *

balok = lambda x0, x1, y0, y1, z0, z1: BRepPrimAPI_MakeBox(gp_Pnt(x0, y0, z0), gp_Pnt(x1, y1, z1)).Shape()
silinder = lambda x0, x1, y, z, r: BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x0, y, z), gp_Dir(1, 0, 0)), r, x1 - x0).Shape()


def solid(s):
    e = TopExp_Explorer(s, TopAbs_SOLID); r = []
    while e.More(): r.append(TopoDS.Solid_s(e.Current())); e.Next()
    return r


def potong(a, *b):
    for t in b: a = BRepAlgoAPI_Cut(a, t).Shape()
    r = solid(a)
    if len(r) != 1: raise ValueError("hasil potong menghasilkan %d solid" % len(r))
    return r[0]


def ukur(s):
    g = GProp_GProps(); BRepGProp.VolumeProperties_s(s, g); b = Bnd_Box(); BRepBndLib.AddOptimal_s(s, b, True, False); c = g.CentreOfMass(); a = GProp_GProps(); BRepGProp.SurfaceProperties_s(s, a); return g.Mass(), [c.X(), c.Y(), c.Z()], list(b.Get()), a.Mass()


def isi(s): g = GProp_GProps(); BRepGProp.VolumeProperties_s(s, g); return g.Mass()          # volume saja, aman untuk irisan kosong


def benda_termal(G):
    """[(nama, material, solid)] benda termal. Semua balok atau prisma sejajar x supaya dapat disapu menjadi heksahedral."""
    t, X, Z, cx, cz, H, hs, zs = G.t, G.X, G.Z, G.cx, G.cz, G.H, G.hs, G.zs; w = cz + t; vx = cx + t; g = G.g; B = []; a = lambda n, m, s: B.append((n, m, s)); px = g["pipa_x0"]; s0, s1 = G.s0, G.s1
    for i in range(6): a("Battery_Cell_%02d" % (i + 1), "LFP_Cell_Effective", balok(G.x0[i], G.x1[i], 0, hs, -zs, zs))
    cu = "Copper_Evaporator"; a("Cu_Floor", cu, balok(-X, X, -t, 0, -Z, Z)); a("Cu_Outer_Left", cu, balok(-X, -X + t, 0, H, -Z, Z)); a("Cu_Outer_Right", cu, balok(X - t, X, 0, H, -Z, Z)); a("Cu_Outer_Front", cu, balok(-X + t, X - t, 0, H, -Z, -Z + t)); a("Cu_Outer_Rear", cu, balok(-X + t, X - t, 0, H, Z - t, Z))
    a("Cu_Inner_Left", cu, balok(-vx, -cx, 0, H, -w, w)); a("Cu_Inner_Right", cu, balok(cx, vx, 0, H, -w, w)); a("Cu_Inner_Front", cu, balok(-cx, cx, 0, H, -w, -cz)); a("Cu_Inner_Rear", cu, balok(-cx, cx, 0, H, cz, w))
    sisi = {-1: "Front", 1: "Rear"}; lub = {s: [(y, z, G.ri) for y, z in G.pipa if z * s > 0] + ([(*G.lubang, G.rl)] if G.lubang and G.lubang[1] * s > 0 else []) for s in (-1, 1)}
    for s in (-1, 1): z0, z1 = sorted((s * w, s * (Z - t))); a("Cu_Partition_" + sisi[s], cu, potong(balok(s0, s1, 0, H, z0, z1), *[silinder(s0 - 1, s1 + 1, y, z, r) for y, z, r in lub[s]]))
    a("Cu_Ring_Top", cu, potong(balok(-X, X, H, G.ytop, -Z, Z), balok(-cx, cx, H - 1, G.ytop + 1, -cz, cz)))
    for i, (y, z) in enumerate(G.pipa): a("Cu_Wick_Tube_%02d" % (i + 1), cu, potong(silinder(px, s0, y, z, G.ro), silinder(px - 1, s0 + 1, y, z, G.ri)))
    a("Cu_Lid", cu, balok(-cx, cx, H, G.ytop, g["tutup_z0"], g["tutup_z1"])); xe = [("End_Left", "Air_End_Left", -cx, G.x0[0]), ("End_Right", "Air_End_Right", G.x1[-1], cx)]
    for i in range(5): a("Air_Gap_%d%d" % (i + 1, i + 2), "Air_Gap_Cells", balok(G.x1[i], G.x0[i + 1], 0, hs, -zs, zs))
    for n, m, x0, x1 in xe: a("Air_" + n, m, balok(x0, x1, 0, hs, -zs, zs))
    for s in (-1, 1): z0, z1 = sorted((s * zs, s * cz)); a("Air_Side_" + sisi[s], "Air_Side_Cells", balok(-cx, cx, 0, hs, z0, z1))
    a("Air_Headspace", "Air_Headspace", balok(-cx, cx, hs, H, -cz, cz))
    if g["tutup_z1"] < cz - 1e-6: a("Air_Lid_Slot", "Air_Headspace", balok(-cx, cx, H, G.ytop, g["tutup_z1"], cz))
    for s in (-1, 1):
        z0, z1 = sorted((s * w, s * (Z - t))); n = sisi[s]; pp = [(y, z) for y, z in G.pipa if z * s > 0]; a("Air_Evap_%s_A" % n, "Air_Jacket_Side", balok(-X + t, -vx, 0, H, z0, z1)); a("Air_Evap_%s_B" % n, "Air_Jacket_Side", balok(-vx, px, 0, H, z0, z1)); a("Air_Evap_%s_C" % n, "Air_Jacket_Side", potong(balok(px, s0, 0, H, z0, z1), *[silinder(px - 1, s0 + 1, y, z, G.ro) for y, z in pp]))
        a("Air_Comp_%s_A" % n, "Air_Jacket_Side", balok(s1, vx, 0, H, z0, z1)); a("Air_Comp_%s_B" % n, "Air_Jacket_Side", balok(vx, X - t, 0, H, z0, z1))
    a("Air_Evap_End", "Air_Jacket_End", balok(-X + t, -vx, 0, H, -w, w)); a("Air_Comp_End", "Air_Jacket_End", balok(vx, X - t, 0, H, -w, w))
    for i, (y, z) in enumerate(G.pipa): a("Air_Tube_%02d" % (i + 1), "Air_Tube", silinder(px, s1, y, z, G.ri))
    if G.lubang: a("Air_Partition_Hole", "Air_Tube", silinder(s0, s1, *G.lubang, G.rl))
    return B


def kabel(G):
    """Sambungan seri S1-S5 dari DED: AWG 10. Kutub dan jalur lengkung bersifat skematik, dipakai untuk gambar saja."""
    out = []
    for i in range(5):
        x0, x1 = (G.x0[i] + G.x1[i]) / 2, (G.x0[i + 1] + G.x1[i + 1]) / 2; z = (1 if i % 2 == 0 else -1) * 16.395; y = G.hs + 4.8; p = TColgp_Array1OfPnt(1, 5)
        for k, (u, h) in enumerate(((0, 0), (.22, 7), (.5, 10), (.78, 7), (1, 0))): p.SetValue(k + 1, gp_Pnt(x0 + (x1 - x0) * u, y + h, z))
        c = GeomAPI_PointsToBSpline(p).Curve(); a, d = gp_Pnt(), gp_Vec(); c.D1(c.FirstParameter(), a, d); f = BRepBuilderAPI_MakeFace(BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(a, gp_Dir(d)), 1.294)).Edge()).Wire()).Face(); s = solid(BRepOffsetAPI_MakePipe(BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(c).Edge()).Wire(), f).Shape()); out.append(("Kabel_S%d_AWG10_skematik" % (i + 1), s[0]))
    return out


if __name__ == "__main__":
    c = konfigurasi(); G = Geo(c); U = []; ok = lambda n, b, t: U.append(dict(uji=n, status="PASS" if b else "FAIL", bukti=t)); cad = baca_step(os.path.join(HERE, "original_CAD", "BATERAI_EVAPORATOR_CAD_CELAH19.step")); D = dict(cad); warna = lambda n: "#2f7fd6" if "Cell" in n else "#c77b4a" if "BOX" in n else "#d9d9d9" if "Sok" in n or "Dop" in n else "#222222" if "karet" in n else "#b9b9b9"
    kb = kabel(G); tulis_step([(n.replace("CAD_batrai", "CAD_Terminal"), s, warna(n)) for n, s in cad] + [(n, s, "#1b1b1b") for n, s in kb], os.path.join(HERE, "detailed", "BTMS_LHP_High_Fidelity_Geometry_V2.step"), "BTMS_LHP_High_Fidelity_Geometry_V2")
    B = benda_termal(G); wm = {"LFP_Cell_Effective": "#2f7fd6", "Copper_Evaporator": "#c77b4a"}; path = os.path.join(HERE, "simplified", "BTMS_LHP_Thermal_Geometry_V2.step"); tulis_step([(n, s, wm.get(m, "#dfe9f2")) for n, m, s in B], path, "BTMS_LHP_Thermal_Geometry_V2")
    T = []
    for n, m, s in B: v, p, b, l = ukur(s); T.append(dict(nama=n, material=m, volume_mm3=round(v, 4), pusat_mm=[round(q, 5) for q in p], kotak_mm=[round(q, 5) for q in b], luas_mm2=round(l, 3), sah=BRepCheck_Analyzer(s).IsValid()))
    json.dump(dict(satuan="mm", jumlah=len(T), benda=T), open(os.path.join(HERE, "simplified", "BODY_TABLE_V2.json"), "w"), indent=1); tot = sum(t["volume_mm3"] for t in T); amp = 2 * G.X * (G.ytop + G.t) * 2 * G.Z; ok("Semua solid sah (BRepCheck)", all(t["sah"] for t in T), "%d benda" % len(T)); ok("Jumlah volume benda = amplop", abs(tot - amp) < 1e-3 * amp * 1e-3, "%.3f terhadap %.3f mm3" % (tot, amp))
    # Tumpang tindih: volume irisan setiap pasangan yang kotak batasnya beririsan
    worst = 0; n = 0
    for i, j in itertools.combinations(range(len(B)), 2):
        a, b = T[i]["kotak_mm"], T[j]["kotak_mm"]
        if all(min(a[k + 3], b[k + 3]) - max(a[k], b[k]) > 1e-6 for k in range(3)): n += 1; worst = max(worst, isi(BRepAlgoAPI_Common(B[i][2], B[j][2]).Shape()))
    ok("Tidak ada tumpang tindih", worst < 1e-3, "%d pasangan diperiksa, irisan terbesar %.2e mm3" % (n, worst)); r = baca_step(path); ok("STEP terbaca ulang dengan nama yang sama", [q[0] for q in r] == [q[0] for q in B] and max(abs(ukur(s)[0] - t["volume_mm3"]) for (_, s), t in zip(r, T)) < 1e-2, "%d benda" % len(r))
    # Terhadap CAD
    V = lambda k: sum(t["volume_mm3"] for t in T if k(t)); box = ukur(D["CAD_BOX_BATERAI_01"])[0]; lid = ukur(D["CAD_BOX_BATERAI_Boss_Extrude26_01"])[0]; sel = [ukur(D["CAD_Battery_Cell_%02d" % (i + 1)]) for i in range(6)]; gap = [sel[i + 1][2][0] - sel[i][2][3] for i in range(5)]; ok("Celah antarsel CAD 19 mm", max(abs(g - 19) for g in gap) < 1e-3, ", ".join("%.3f" % g for g in gap)); ok("Posisi sel termal = CAD", max(abs(sel[i][2][0] - G.x0[i]) for i in range(6)) < 1e-3, "x awal " + ", ".join("%.1f" % s[2][0] for s in sel))
    kot = V(lambda t: t["nama"].startswith("Cu_") and t["nama"] != "Cu_Lid"); port = kot - box; ok("Selisih tembaga hanya port yang ditutup", abs(port - (2 * np.pi * 12.705 ** 2 * 2 + 6 * np.pi * 121 * 2)) < 0.5, "termal %.1f, CAD %.1f, selisih %.1f mm3" % (kot, box, port)); irisan = isi(BRepAlgoAPI_Common(D["CAD_BOX_BATERAI_01"], balok(-G.cx, G.cx, 0, G.H, -G.cz, G.cz)).Shape()); rongga = isi(BRepAlgoAPI_Cut(BRepAlgoAPI_Cut(balok(-G.X + G.t, G.X - G.t, 0, G.H, -G.Z + G.t, G.Z - G.t), balok(-G.cx - G.t, G.cx + G.t, -1, G.H + 1, -G.cz - G.t, G.cz + G.t)).Shape(), D["CAD_BOX_BATERAI_01"]).Shape()); ok("Rongga evaporator dan ruang baterai kosong pada CAD", irisan < 1e-6, "irisan CAD dengan ruang baterai %.1e mm3, rongga jaket CAD %.0f mm3" % (irisan, rongga))
    v1 = {r["Nama"]: r for r in csv.DictReader(open(os.path.join(V2, "audit", "BODY_REGISTER_V1.csv"), encoding="utf-8-sig"))}; s1 = lambda p: sum(float(r["Volume_mm3"]) for k, r in v1.items() if k.startswith(p)); rows = [["Celah antarsel (mm)", 19.0, 23.0, G.L["antarsel"]], ["Jarak pusat antarsel (mm)", 41.0, 45.0, G.g["sel_x"] + G.g["celah"]], ["Volume satu sel (mm3)", sel[0][0], s1("Battery_Cell_01"), G.v_sel * 1e9], ["Volume enam sel (mm3)", sum(s[0] for s in sel), s1("Battery_Cell"), 6 * G.v_sel * 1e9], ["Volume kotak evaporator tanpa tutup (mm3)", box, s1("Evaporator_Wall") + s1("Evaporator_Floor") + (344 * 209 - 304 * 105) * 2, kot], ["Volume tutup (mm3)", lid, "menyatu dengan atap", V(lambda t: t["nama"] == "Cu_Lid")], ["Volume tembaga total (mm3)", box + lid, s1("Evaporator"), kot + V(lambda t: t["nama"] == "Cu_Lid")], ["Massa tembaga (kg)", (box + lid) * 8933e-9, s1("Evaporator") * 8933e-9, (kot + V(lambda t: t["nama"] == "Cu_Lid")) * 8933e-9], ["Tebal pelat (mm)", 2.0, 2.0, G.t], ["Pipa sumbu (buah)", 3, 0, len(G.pipa)], ["Lubang sekat tanpa pipa (buah)", 1, 0, 1 if G.lubang else 0], ["Sekat ruang kompensasi (buah)", 2, 2, 2], ["Port luar terbuka (buah)", 8, 0, 0], ["Celah buka tutup (mm)", round(52.5 - ukur(D["CAD_BOX_BATERAI_Boss_Extrude26_01"])[2][5], 2), 0, round(G.cz - G.g["tutup_z1"], 2)], ["Terminal pada sel", "ada", "tidak", "tidak (diuji terpisah)"], ["Volume rongga jaket dan pipa (mm3)", rongga, s1("Jacket"), V(lambda t: t["nama"].startswith(("Air_Evap", "Air_Comp", "Air_Tube", "Air_Part")))], ["Jumlah benda", len(cad), len(v1), len(B)]]
    f = lambda v: v if isinstance(v, str) else ("%.4g" % v if abs(v) < 1000 else "%.1f" % v)
    with open(os.path.join(V2, "audit", "perbandingan_geometri.csv"), "w", newline="", encoding="utf-8-sig") as q: w = csv.writer(q); w.writerow(["Besaran", "CAD SolidWorks", "ANSYS V1", "Termal V2"]); w.writerows([[r_[0]] + [f(v) for v in r_[1:]] for r_ in rows])
    json.dump(dict(uji=U, celah_cad_mm=gap, volume_port_mm3=port), open(os.path.join(V2, "audit", "hasil_validasi_geometri.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    for u in U: print("%-5s %-50s %s" % (u["status"], u["uji"], u["bukti"]))
    for r_ in rows: print("%-45s %14s %20s %22s" % (r_[0], *[f(v) for v in r_[1:]]))

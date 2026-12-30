"""Hitung luas bidang sentuh setiap pasangan benda termal V2 dan tentukan cara sambungnya.

  python geometry/DAFTAR_KONTAK.py       (venv dengan cadquery-ocp-novtk)
Keluaran: geometry/simplified/CONTACT_TABLE_V2.json (dibaca skrip Mechanical) dan audit/kontak_v2.csv"""
import csv, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); V2 = os.path.dirname(HERE); sys.path[:0] = [HERE, os.path.join(V2, "config")]
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE
from OCP.TopoDS import TopoDS
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Plane, GeomAbs_Cylinder
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from cad_io import baca_step
from model_v2 import konfigurasi


def bagian(n):
    """Komponen SpaceClaim: benda sekomponen berbagi topologi (simpul menyatu)."""
    return "TUTUP" if n == "Cu_Lid" else "KOTAK" if n.startswith(("Cu_", "Air_Evap", "Air_Comp", "Air_Tube", "Air_Part")) else "RUANG"


def luas(f): g = GProp_GProps(); BRepGProp.SurfaceProperties_s(f, g); return g.Mass()


def muka(s):
    e = TopExp_Explorer(s, TopAbs_FACE); r = []
    while e.More():
        f = TopoDS.Face_s(e.Current()); a = BRepAdaptor_Surface(f)
        if a.GetType() == GeomAbs_Plane: n = a.Plane().Axis().Direction(); p = a.Plane().Location(); v = np.array([n.X(), n.Y(), n.Z()]); k = int(abs(v).argmax()); r.append((("p", k, round([p.X(), p.Y(), p.Z()][k], 3)), f))
        elif a.GetType() == GeomAbs_Cylinder: c = a.Cylinder(); p = c.Location(); r.append((("c", round(p.Y(), 2), round(p.Z(), 2), round(c.Radius(), 3)), f))
        else: raise ValueError("Muka bukan bidang atau silinder")
        e.Next()
    return r


if __name__ == "__main__":
    c = konfigurasi(); k = c["kontak"]; B = [(n, muka(s)) for n, s in baca_step(os.path.join(HERE, "simplified", "BTMS_LHP_Thermal_Geometry_V2.step"))]; T = []
    for i, (a, fa) in enumerate(B):
        for b, fb in B[i + 1:]:
            A = 0.0; bid = set()
            for ka, f in fa:
                for kb, g in fb:
                    if ka == kb:
                        q = BRepAlgoAPI_Common(f, g).Shape(); v = luas(q) if q is not None else 0.0
                        if v > 1e-3: A += v; bid.add("silinder r=%g" % ka[3] if ka[0] == "c" else "%s=%g" % ("xyz"[ka[1]], ka[2]))
            if A > 0:
                pa, pb = bagian(a), bagian(b); sel = a.startswith("Battery") or b.startswith("Battery"); lantai = "Cu_Floor" in (a, b)
                if pa == pb: cara, tcc = "topologi bersama", None
                elif {a, b} == {"Cu_Lid", "Cu_Ring_Top"}: cara, tcc = "kontak", k["tutup_cincin_W_m2K"]
                elif lantai: cara, tcc = "kontak", k["sel_lantai_W_m2K"] if sel else k["udara_lantai_W_m2K"]
                else: cara, tcc = "kontak", 1e5
                T.append(dict(a=a, b=b, luas_mm2=round(A, 4), bidang=sorted(bid), cara=cara, tcc_W_m2K=tcc))
    kon = [t for t in T if t["cara"] == "kontak"]; n = lambda f: sum(1 for t in kon if f(t)); s = lambda t: {t["a"], t["b"]}; cek = [("Enam kontak sel ke lantai, 1430 mm2", [round(t["luas_mm2"], 3) for t in kon if any(x.startswith("Battery") for x in s(t))] == [1430.0] * 6), ("Luas lantai ruang baterai = 304 x 105", abs(sum(t["luas_mm2"] for t in kon if "Cu_Floor" in s(t)) - 304 * 105) < 1e-2), ("Sel tidak menyentuh tembaga selain lantai", not any(any(x.startswith("Battery") for x in s(t)) and any(x.startswith("Cu_") and x != "Cu_Floor" for x in s(t)) for t in T)), ("Sel tidak saling menyentuh", not any(t["a"].startswith("Battery") and t["b"].startswith("Battery") for t in T)), ("Luas tutup ke cincin = 2 x 100 x 2 + 304 x 2", abs([t for t in kon if s(t) == {"Cu_Lid", "Cu_Ring_Top"}][0]["luas_mm2"] - (2 * 100 * 2 + 304 * 2)) < 1e-2)]
    nama = {n for n, _ in B}; yatim = nama - {x for t in T for x in s(t)}; cek.append(("Setiap benda menyentuh benda lain", not yatim))
    json.dump(dict(jumlah_sentuhan=len(T), jumlah_kontak=len(kon), bagian={n: bagian(n) for n, _ in B}, kontak=kon), open(os.path.join(HERE, "simplified", "CONTACT_TABLE_V2.json"), "w"), indent=1)
    with open(os.path.join(V2, "audit", "kontak_v2.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f); w.writerow(["Benda_A", "Benda_B", "Luas_mm2", "Bidang", "Cara_sambung", "TCC_W_m2K", "Resistansi_K_W", "Dasar"])
        for t in T: g = "250 = film PET tipis dan celah mikro, asumsi" if t["tcc_W_m2K"] == 250 and "Lid" not in t["a"] + t["b"] else "250 = tutup lepas ditekan ringan, asumsi" if t["tcc_W_m2K"] == 250 else "100000 = praktis menyatu; udara menempel pada dinding" if t["tcc_W_m2K"] else "Simpul bersama, tanpa resistansi"; w.writerow([t["a"], t["b"], "%.3f" % t["luas_mm2"], " ".join(t["bidang"]), t["cara"], t["tcc_W_m2K"] or "", "%.5g" % (1e6 / (t["tcc_W_m2K"] * t["luas_mm2"])) if t["tcc_W_m2K"] else "0", g])
    print("%d bidang sentuh, %d di antaranya kontak antarkomponen" % (len(T), len(kon)))
    for n_, ok in cek: print("PASS" if ok else "FAIL", n_)
    for t in kon: print("  %-16s %-16s %10.2f mm2  TCC %g" % (t["a"], t["b"], t["luas_mm2"], t["tcc_W_m2K"]))
    sys.exit(not all(ok for _, ok in cek))

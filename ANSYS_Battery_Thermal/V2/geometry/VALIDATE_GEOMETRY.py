"""Validasi geometri V2 dari berkas STEP di disk, terpisah dari skrip pembangunnya.

  python geometry/VALIDATE_GEOMETRY.py      (Python dengan cadquery-ocp-novtk)
Keluaran: audit/validasi_geometri_ulang.csv. Kode keluar 1 bila ada FAIL."""
import csv, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); V2 = os.path.dirname(HERE); sys.path[:0] = [HERE, os.path.join(V2, "config")]
try: from OCP.GProp import GProp_GProps
except ImportError: sys.exit("Pustaka cadquery-ocp-novtk belum terpasang di Python ini. Pasang dengan: pip install cadquery-ocp-novtk")
from OCP.BRepGProp import BRepGProp
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from cad_io import baca_step
from model_v2 import konfigurasi, Geo
OUT = []


def cek(n, ok, bukti): OUT.append([n, "PASS" if ok else "FAIL", bukti]); print("%-4s %-58s %s" % (OUT[-1][1], n, bukti), flush=True)
def vol(s): g = GProp_GProps(); BRepGProp.VolumeProperties_s(s, g); return g.Mass()
def luas(s): g = GProp_GProps(); BRepGProp.SurfaceProperties_s(s, g); return g.Mass()
def kotak(s): b = Bnd_Box(); BRepBndLib.AddOptimal_s(s, b, False, False); return np.array(b.Get())


def main():
    J = lambda n: json.load(open(os.path.join(HERE, "simplified", n), encoding="utf-8")); tb = {b["nama"]: b for b in J("BODY_TABLE_V2.json")["benda"]}; c_ = konfigurasi(); G = Geo(c_); S = dict(baca_step(os.path.join(HERE, "simplified", "BTMS_LHP_Thermal_Geometry_V2.step")))
    cek("Nama benda di STEP sama dengan tabel", set(S) == set(tb), "%d benda" % len(S)); V = {n: vol(s) for n, s in S.items()}; K = {n: kotak(s) for n, s in S.items()}
    cek("Semua solid sah", all(BRepCheck_Analyzer(s).IsValid() for s in S.values()), "%d solid" % len(S)); d = max(abs(V[n] / tb[n]["volume_mm3"] - 1) for n in S); cek("Volume tiap benda sama dengan tabel", d < 1e-6, "selisih relatif terbesar %.1e" % d)
    env = (2 * G.X) * (2 * G.Z) * (G.ytop + G.t); cek("Jumlah volume sama dengan balok luar", abs(sum(V.values()) / env - 1) < 1e-9, "%.3f terhadap %.3f mm3" % (sum(V.values()), env))
    N = list(S); pas = [(a, b) for i, a in enumerate(N) for b in N[i + 1:] if (np.minimum(K[a][3:], K[b][3:]) - np.maximum(K[a][:3], K[b][:3])).min() > 1e-3]; m = max([vol(BRepAlgoAPI_Common(S[a], S[b]).Shape()) for a, b in pas] or [0.0]); cek("Tidak ada benda yang tumpang tindih", m < 1e-3, "%d pasangan diiris, terbesar %.1e mm3" % (len(pas), m))
    c = [K["Battery_Cell_%02d" % i] for i in range(1, 7)]; g = [c[i + 1][0] - c[i][3] for i in range(5)]; cek("Celah bersih antarsel", max(abs(x - c_["geometri"]["celah"]) for x in g) < 1e-3, ", ".join("%.3f" % x for x in g) + " mm"); cek("Ukuran sel", max(np.abs((q[3:] - q[:3]) - (22, 146, 65)).max() for q in c) < 1e-3, "22 x 146 x 65 mm")
    rows = list(csv.DictReader(open(os.path.join(V2, "audit", "kontak_v2.csv"), encoding="utf-8-sig"))); A = {n: 0.0 for n in S}
    for r in rows: A[r["Benda_A"]] += float(r["Luas_mm2"]); A[r["Benda_B"]] += float(r["Luas_mm2"])
    sisa = {n: luas(S[n]) - A[n] for n in S}; luar = {n for n in S if n.startswith(("Cu_Floor", "Cu_Outer", "Cu_Ring", "Cu_Lid", "Air_Lid_Slot"))}; dalam = max(abs(v) for n, v in sisa.items() if n not in luar)
    cek("Benda dalam: jumlah bidang sentuh = luas permukaan", dalam < .5, "sisa terbesar %.3f mm2 pada %d benda" % (dalam, len(S) - len(luar))); kulit = 2 * (2 * G.X * 2 * G.Z) + 2 * (2 * G.X + 2 * G.Z) * (G.ytop + G.t); s = sum(sisa[n] for n in luar); cek("Benda luar: sisa luas = kulit luar kotak", abs(s / kulit - 1) < 1e-5, "%.1f terhadap %.1f mm2" % (s, kulit))
    rong = sum(V[n] for n in S if n.startswith(("Air_Evap", "Air_Comp", "Air_Tube", "Air_Part"))); cu = sum(V[n] for n in S if n.startswith("Cu_")); cek("Evaporator berongga", rong > 5 * cu, "rongga %.0f mm3, tembaga %.0f mm3" % (rong, cu)); t = {n: sorted(K[n][3:] - K[n][:3])[0] for n in S if n.startswith("Cu_") and "Tube" not in n}; cek("Tebal semua pelat", max(abs(x - G.t) for x in t.values()) < 1e-3, "%.3f sampai %.3f mm" % (min(t.values()), max(t.values())))
    D = baca_step(os.path.join(HERE, "detailed", "BTMS_LHP_High_Fidelity_Geometry_V2.step")); h = lambda k: [s for a, s in D if k in a]; t = [kotak(s) for s in h("Terminal")]; t = {(round(((q[0] + q[3]) / 2 + 111) / 41), int(np.sign(q[2] + q[5]))) for q in t if abs(q[2] + q[5]) > 1}; cek("Geometri detail: isi lengkap", (len(t), len(h("Kabel")), len(h("Battery")), len(h("BOX"))) == (12, 5, 6, 2), "%d solid: %d sel, %d terminal (%d bagian), %d kabel, kotak dan tutup" % (len(D), len(h("Battery")), len(t), len(h("Terminal")), len(h("Kabel")))); kd = {a: kotak(s) for a, s in D if "Battery" in a}; dx = sorted(q[0] for q in kd.values()); e = max(abs(a - b[0]) for a, b in zip(dx, c)); cek("Posisi sel: detail = termal", e < 1e-3, "selisih terbesar %.1e mm" % e)
    with open(os.path.join(V2, "audit", "validasi_geometri_ulang.csv"), "w", newline="", encoding="utf-8-sig") as f: w = csv.writer(f); w.writerow(["Pemeriksaan", "Status", "Bukti"]); w.writerows(OUT)
    g = sum(o[1] == "FAIL" for o in OUT); print("%d pemeriksaan, %d FAIL" % (len(OUT), g)); return bool(g)


if __name__ == "__main__": sys.exit(main())

"""Penampil 3D hasil FEM Python pada mesh ANSYS, satu berkas HTML yang bisa dibuka offline. BUKAN ANSYS.

  python lihat_3d.py <ds.dat> [keluaran.html]      hitung S01_A (sekitar 1 menit), lalu tulis HTML
  python lihat_3d.py <bidang.npz> [keluaran.html]  pakai bidang suhu yang sudah dihitung"""
import base64, json, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T0 = 20.71
CSV = "Eksperimen/S01_2_Wirewound_Thermal_Input.csv"
MUKA = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def hitung(deck):
    import fem_mesh_ansys as F
    m = F.Mesh(F.read_deck(deck), os.path.join(os.path.dirname(deck), "solve.out")); n = 249; ts = np.linspace(0, 1242.782, n + 1)[1:]
    idx = sorted(set(np.linspace(0, n - 1, 42).round().astype(int)) | {232})
    R, i = F.run(m, ts, CSV, F.tcc_model(m, 250., 1e5, 250.), tol=1e-7, simpan=set(idx), talk=50)
    b = [q for q in m.body if q.startswith(("Battery", "Evap"))]
    return dict(X=m.X, t=ts[idx], U=np.array([i["bidang"][k] for k in idx], np.float32), R=R[idx], nama=b, **{"e_" + q: m.body[q]["e"] for q in b})


def permukaan(e):
    """Muka luar satu benda -> segitiga dan ruas tepi mesh (nomor simpul)."""
    seen = {}
    for q in e:
        for f in MUKA:
            v = list(dict.fromkeys(int(q[k]) for k in f))
            if len(v) >= 3: k = tuple(sorted(v)); seen[k] = None if k in seen else v
    F = [v for v in seen.values() if v]
    return [t for v in F for t in ([v[:3]] if len(v) == 3 else [v[:3], [v[0], v[2], v[3]]])], {tuple(sorted((a, b))) for v in F for a, b in zip(v, v[1:] + v[:1])}


def buat(d, out):
    U = np.vstack([np.zeros_like(d["U"][:1]), d["U"]]); t = np.r_[0, d["t"]]; R = np.vstack([np.r_[0, [T0] * 22, 0, 0], d["R"]]); nama = [str(q) for q in d["nama"]]
    grup = [[q] for q in nama if q.startswith("Battery")] + [[q for q in nama if q.startswith("Evap")]]; tri, tepi, rent = [], [], []
    for g in grup:
        a, b = len(tri), len(tepi)
        for q in g: s, l = permukaan(d["e_" + q]); tri += s; tepi += sorted(l)
        rent.append([a * 3, (len(tri) - a) * 3, b * 2, (len(tepi) - b) * 2])
    tri, tepi = np.array(tri), np.array(tepi); pakai = np.unique(tri); peta = np.full(len(d["X"]), -1); peta[pakai] = np.arange(len(pakai))
    maks = float(U.max()); b64 = lambda a: base64.b64encode(a.tobytes()).decode()
    sel = [q for q in nama if q.startswith("Battery")]; sn = [np.unique(d["e_" + q]) for q in sel]; panas = []
    for u in U:
        k = int(np.argmax([u[n].max() for n in sn])); n = sn[k][u[sn[k]].argmax()]; panas.append([k + 1] + [round(float(v) * 1e3, 1) for v in d["X"][n]])
    c = np.genfromtxt(os.path.join(ROOT, "05_Thermal_Inputs", CSV), delimiter=",", names=True)
    data = dict(t=[round(float(v), 1) for v in t], arus=[round(float(v), 2) for v in np.interp(t, c["Time_s"], c["Current_A"])], rata=np.round(R[:, 1:7], 4).tolist(), maks=np.round(R[:, 7:13], 4).tolist(), evap=np.round(R[:, 19], 4).tolist(),
                panas=panas, T0=T0, rentang=maks, grup=rent, nv=len(pakai), simpul=len(d["X"]),
                pos=b64(np.round(d["X"][pakai] * 1e5).astype("<i2")), tri=b64(peta[tri].astype("<u4")), tepi=b64(peta[tepi].astype("<u4")), suhu=b64(np.round(np.clip(U[:, pakai], 0, None) / maks * 65535).astype("<u2")))
    html = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lihat_3d_template.html"), encoding="utf-8").read()
    open(out, "w", encoding="utf-8").write(html.replace("/*DATA*/null", json.dumps(data, separators=(",", ":"))))
    print("%s | %.1f MB | %d simpul permukaan, %d segitiga, %d waktu" % (out, os.path.getsize(out) / 1e6, len(pakai), len(tri), len(t)))


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    a = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "11_Simulation_Results", "Python_FEM_mesh_ANSYS", "LIHAT_HASIL_3D_S01_A.html")
    buat(np.load(a) if a.endswith(".npz") else hitung(a), out)

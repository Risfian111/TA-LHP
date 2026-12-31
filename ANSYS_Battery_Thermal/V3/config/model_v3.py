"""Model termal V3. Rumus fisika tetap satu sumber dengan V2 (config/model_v2.py); yang ditambah di sini:
terminal CAD sebagai benda termal, tiga konfigurasi geometri, tiga pilihan arus, dan level mesh M01-M08.
V2 tidak diubah: penyesuaian dipasang pada modul saat dimuat, bukan pada berkasnya."""
import json, os, sys
import numpy as np
V3 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); BASE = os.path.dirname(V3); V2 = os.path.join(BASE, "V2")
sys.path[:0] = [os.path.join(V2, d) for d in ("config", "python_fem", "python_fvm")]
import model_v2 as mv
LEVEL = ["M01", "M02", "M03", "M04", "M05", "M06", "M07", "M08"]
baca = lambda *p: json.load(open(os.path.join(V3, *p), encoding="utf-8"))

# Terminal pada CAD: pelat 3,7587 x 1,5 x 19,0326 mm dan tiang silinder diameter 3,7587 mm setinggi 2 mm, dua per sel.
T_LEBAR, T_PELAT, T_TIANG, T_Z0, T_Z1 = 3.7587, 1.5, 2.0, 6.7337, 25.7663; T_ZC = 16.395; T_TIANG_Z = np.pi * T_LEBAR / 4


def terminal(G):
    """Balok (x0, x1, y0, y1, z0, z1, benda). Tiang diganti balok berluas penampang sama dan selebar pelat.
    Ujung bulat pelat dibuat siku: tembaga terminal lebih 54,6 mm3 dari CAD (3,6 persen), kapasitas panasnya sekitar 0,2 J/K."""
    r = []
    for i in range(6):
        c = (G.x0[i] + G.x1[i]) / 2; x = (c - T_LEBAR / 2, c + T_LEBAR / 2)
        for s in (-1, 1): r += [(*x, G.hs, G.hs + T_PELAT, *sorted((s * T_Z0, s * T_Z1)), mv.TERM), (*x, G.hs + T_PELAT, G.hs + T_PELAT + T_TIANG, s * T_ZC - T_TIANG_Z / 2, s * T_ZC + T_TIANG_Z / 2, mv.TERM)]
    return r


class Geo(mv.Geo):
    """Geometri V2 ditambah bidang terminal. Terminal dapat dimatikan untuk mengulang V2."""
    def __init__(self, c):
        super().__init__(c); self.terminal = bool(c.get("terminal", True))
        if self.terminal:
            for a, b, y0, y1, z0, z1, _ in terminal(self): self.px += [a, b]; self.py += [y0, y1]; self.pz += [z0, z1]
            self.px, self.py, self.pz = [sorted({round(v, 4) for v in q}) for q in (self.px, self.py, self.pz)]


_benda = mv.benda
def benda(G, x, y, z, q, detail=False, cair=None):
    b = _benda(G, x, y, z, q, False, cair)
    if getattr(G, "terminal", False):
        x, y, z = np.broadcast_arrays(x, y, z)
        for x0, x1, y0, y1, z0, z1, i in terminal(G): b[(x > x0) & (x < x1) & (y > y0) & (y < y1) & (z > z0) & (z < z1)] = i
    return b


def konfigurasi(geometri="CAD_BASELINE", ubah=None):
    """Konfigurasi V2 + parameter dari geometry_configurations.json + perubahan bebas."""
    g = baca("config", "geometry_configurations.json")["konfigurasi"][geometri]; u = {"terminal": g.get("terminal", True)}; u.update({k: v["nilai"] for k, v in g["parameter"].items() if v.get("dipakai", True)}); u.update(ubah or {}); return mv.konfigurasi(u)


def level(nama, solver): return baca("config", "mesh_levels.json")["level"][nama][solver]


def pasang():
    """Pasang geometri V3 pada modul solver V2. Dipanggil sekali sebelum model dibangun."""
    mv.benda = benda; import mesh_hex, fem, jalankan_fvm, fvm; asli = mesh_hex.mesh_yz if not hasattr(mesh_hex, "_asli") else mesh_hex._asli; mesh_hex._asli = asli
    for m in (mesh_hex, fem, jalankan_fvm): m.Geo = Geo; m.benda = benda
    def yz(G, y, z, s, **k): return asli(G, y, z, s, *yz.n)
    import jalankan_fem; ut = mv.UDARA + [mv.TERM]; jalankan_fem.UDARA = jalankan_fvm.UDARA = ut; jalankan_fvm.TERM = mv.CABLE      # panas tersimpan di terminal dicatat bersama udara pada kedua solver
    yz.n = (2, 4, 3); mesh_hex.mesh_yz = fem.mesh_yz = yz; return fem, jalankan_fvm, mesh_hex


def cincin(lv): return tuple(lv.get("cincin", (2, 4, 3)))


def sumber(c, arus="CURRENT_JK_BMS"):
    """-> t, I, P per sel untuk salah satu pilihan arus."""
    s = baca("config", "current_sources.json")["sumber"][arus]
    if s["status"] in ("PENDING_DATA", "NOT_RUN"): raise SystemExit("%s: %s. %s" % (arus, s["status"], s["catatan"]))
    d = np.genfromtxt(os.path.join(V3, "thermal_inputs", s["berkas"]), delimiter=",", names=True, encoding="utf-8-sig"); t, I = d["Time_s"], d["Current_A"]
    if t[0] != 0 or (np.diff(t) <= 0).any() or not np.isfinite(I).all(): raise ValueError("Waktu atau arus tidak sah")
    return t, I, I ** 2 * c["listrik"]["R_sel_ohm"]

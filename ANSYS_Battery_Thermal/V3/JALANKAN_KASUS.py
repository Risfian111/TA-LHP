"""Jalankan satu kasus V3 dengan solver Python (FEM atau FVM). Bukan ANSYS.
  python JALANKAN_KASUS.py FVM S01_A --level M03 [--dt 5] [--arus CURRENT_JK_BMS] [--geometri CAD_BASELINE] [--tag nama] [--ubah kunci=nilai ...] [--bidang] [--utas 6]
Hasil: results/<skenario>/<solver>/<tag>/{riwayat_waktu.csv, ringkasan.json}"""
import argparse, json, os, sys, time
import numpy as np
V3 = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(V3, "config")); import model_v3 as m3


def ram_puncak():
    import ctypes; from ctypes import wintypes as w
    class P(ctypes.Structure): _fields_ = [("cb", w.DWORD), ("n", w.DWORD)] + [(k, ctypes.c_size_t) for k in "abcdefgh"]
    q = P(); q.cb = ctypes.sizeof(P); f = ctypes.windll.psapi.GetProcessMemoryInfo; f.argtypes = [w.HANDLE, ctypes.POINTER(P), w.DWORD]; g = ctypes.windll.kernel32.GetCurrentProcess; g.restype = w.HANDLE; f(g(), ctypes.byref(q), q.cb); return q.a / 1e9


def nilai(s):
    try: return json.loads(s)
    except ValueError: return s


def main():
    p = argparse.ArgumentParser(); p.add_argument("solver", choices=["FEM", "FVM"]); p.add_argument("skenario"); p.add_argument("--level", default="M03"); p.add_argument("--dt", type=float, default=5.0); p.add_argument("--arus", default="CURRENT_JK_BMS"); p.add_argument("--geometri", default="CAD_BASELINE"); p.add_argument("--tag"); p.add_argument("--ubah", nargs="*", default=[]); p.add_argument("--bidang", action="store_true"); p.add_argument("--utas", type=int, default=6); p.add_argument("--tol", type=float, default=1e-8); A = p.parse_args()
    import numba; numba.set_num_threads(min(A.utas, numba.config.NUMBA_NUM_THREADS)); SC = json.load(open(os.path.join(m3.V2, "config", "scenarios.json"), encoding="utf-8"))["skenario"][A.skenario]
    if SC["status_data"] == "PENDING_DATA": sys.exit("%s: PENDING_DATA. %s" % (A.skenario, SC["catatan"]))
    ub = dict(SC.get("ubah", {})); ub.update({k: nilai(v) for k, v in (q.split("=", 1) for q in A.ubah)}); c = m3.konfigurasi(A.geometri, ub); lv = m3.level(A.level, A.solver); fem, J, mh = m3.pasang(); fem.mesh_yz.n = (lv["cincin"][0], lv["cincin"][1], lv["cincin"][2]); t0 = time.time(); D = os.path.join(V3, "results", A.skenario, A.solver, A.tag or A.level); os.makedirs(D, exist_ok=True); info_lama = os.path.join(D, "ringkasan.json")
    if os.path.exists(info_lama): os.remove(info_lama)                                     # hasil lama tidak boleh tersisa bila run ini gagal
    if A.solver == "FVM":
        m = J.bangun(c, lv); J.sumber = lambda c, _: m3.sumber(c, A.arus); L_ = J.Langkah if not hasattr(J, '_L') else J._L; J._L = L_; J.Langkah = lambda *a, **k: L_(*a, **k, **(dict(lebar=(1.2e-3, 2.5e-3, 5e-3, 10e-3, 20e-3, 40e-3)) if lv['h'] < 3 else {})); print("%s FVM: %d volume, siap %.0f s" % (A.level, m.vol.size, time.time() - t0), flush=True); R, info, F, e = J.hitung(m, c, None, A.dt, A.tol, bidang_=A.bidang, bicara=25); kol = J.KOLOM; med = dict(x=m.f[0], y=m.f[1], z=m.f[2], benda=m.body.astype(np.int8))
    else:
        if c.get("pendinginan") == "B": sys.exit("Kelompok B hanya tersedia pada FVM.")
        import jalankan_fem as K; m = fem.ModelFEM(c, lv); K.sumber = lambda c, _: m3.sumber(c, A.arus); print("%s FEM: %d elemen, %d simpul, siap %.0f s" % (A.level, m.elemen, m.n, time.time() - t0), flush=True); R, info, F, e = K.hitung(m, c, None, A.dt, A.tol, bidang_=A.bidang, bicara=25); kol = K.KOLOM; med = dict(X=m.X.astype(np.float32), P=m.P, Q=m.Q.astype(np.int32), x=m.x, benda=m.body.astype(np.int8), d1=m.d[1].astype(np.int32), d2=m.d[2].astype(np.int32))
    info.update(skenario=A.skenario, level=A.level, geometri=A.geometri, arus=A.arus, perubahan=ub, utas=A.utas, ram_puncak_GB=round(ram_puncak(), 2), waktu_total_s=round(time.time() - t0, 1)); np.savetxt(os.path.join(D, "riwayat_waktu.csv"), R, "%.8g", ",", header=",".join(kol), comments="")
    if A.bidang: np.savez(os.path.join(D, "_medan.npz"), t=e, T0=info["T0_C"], **med, **{k: v for k, v in F.items() if v is not None})
    json.dump(info, open(info_lama, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print({k: info[k] for k in ("kenaikan_maks_K", "kenaikan_rata_akhir_K", "kenaikan_evaporator_akhir_K", "sisa_energi_maks_relatif", "ram_puncak_GB", "waktu_total_s")}, flush=True)


if __name__ == "__main__": main()

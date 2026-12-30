"""Jalankan satu kasus V2 dengan FEM heksahedral. Argumen sama dengan jalankan_fvm.py.

  python jalankan_fem.py S01_A [--level M03] [--dt 5] [--tag nama] [--ubah kunci=nilai ...] [--bidang] [--utas 8]"""
import argparse, json, os, sys, time
import numpy as np
V2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(V2, "python_fvm")]
from fem import *
from fvm import rata_langkah
KOLOM = ["Time_s", "Current_A", "Q_pack_W"] + ["%s_Cell%d_C" % (a, i) for a in ("Tavg", "Tmaks", "Tmin") for i in range(1, 7)] + ["Tavg_evaporator_C", "Tmaks_evaporator_C", "Tmin_evaporator_C"] + ["Tavg_%s_C" % NAMA[i] for i in CU] + ["Q_dasar_Cell%d_W" % i for i in range(1, 7)] + ["Q_lingkungan_W", "E_sumber_J", "E_sel_J", "E_evaporator_J", "E_udara_J", "E_lingkungan_J", "E_sisa_J", "iterasi"]


def hitung(m, c, masukan, dt, tol=None, bidang_=False, bicara=0):
    t, I, P = sumber(c, masukan); n = max(1, int(round(t[-1] / dt))); e = np.linspace(0, t[-1], n + 1); dt = e[1]; Pa, Ek = rata_langkah(t, P, e); t0 = time.time(); s = LangkahFEM(m, dt, tol or c["numerik"]["toleransi_pcg"]); T0 = c["suhu"]["T0_C"]; Cb = m.cb.sum(1); cu = [i for i in CU if Cb[i] > 0]; ud = [i for i in UDARA if Cb[i] > 0]; csel, ccu, cud = m.cb[SEL], m.cb[cu], m.cb[ud].sum(0); kk = m.simpul_benda; ncu = np.unique(np.concatenate([kk[i] for i in cu])); rows = []; Eo = 0.0; F = {}; best = (-1, 0, 0); ta = c["suhu"]["T_lingkungan_C"] - T0; h = c["batas"]["h_luar_W_m2K"]; siap = time.time() - t0

    def catat(k):
        nonlocal best
        u = s.u; Es = csel @ u; Ec = ccu @ u; Eu = float(cud @ u); hi = np.array([u[kk[i]].max() for i in SEL]); lo = np.array([u[kk[i]].min() for i in SEL]); qo = h * float(m.hs @ u - ta * m.hs.sum())
        rows.append(np.r_[e[k], np.interp(e[k], t, I), 6 * np.interp(e[k], t, I) ** 2 * c["listrik"]["R_sel_ohm"], Es / Cb[SEL] + T0, hi + T0, lo + T0, Ec.sum() / Cb[cu].sum() + T0, u[ncu].max() + T0, u[ncu].min() + T0, [Ec[cu.index(i)] / Cb[i] + T0 if i in cu else np.nan for i in CU], [w @ u for w in m.wk], qo, 6 * Ek[k], Es.sum(), Ec.sum(), Eu, Eo, 6 * Ek[k] - Es.sum() - Ec.sum() - Eu - Eo, s.iter]); j = int(hi.argmax())
        if hi[j] > best[0]:
            v = kk[j + 1]; best = (float(hi[j]), k, j + 1, v[int(u[v].argmax())]); F["puncak"] = u.astype(np.float32) if bidang_ else None

    catat(0)
    for k in range(1, n + 1):
        s.maju(np.full(6, Pa[k - 1])); Eo += dt * h * float(m.hs @ s.u - ta * m.hs.sum()); catat(k)
        if bidang_ and k % max(1, n // 60) == 0: F["%05d" % k] = s.u.astype(np.float16)
        if bicara and k % bicara == 0: print("  %d/%d t=%.0f s, iterasi %d, %.0f s" % (k, n, e[k], s.iter, time.time() - t0), flush=True)
    F["akhir"] = s.u.astype(np.float32); R = np.array(rows); a = dict(zip(KOLOM, R.T)); Tm = np.array([a["Tmaks_Cell%d_C" % i] for i in range(1, 7)]); Ta = np.array([a["Tavg_Cell%d_C" % i] for i in range(1, 7)]); Tn = np.array([a["Tmin_Cell%d_C" % i] for i in range(1, 7)]); Vc = sum(m.volume[i] for i in SEL); Vk = sum(m.volume[i] for i in cu)
    info = dict(solver="FEM Python heksahedral, bukan ANSYS", elemen=int(m.elemen), simpul=int(m.pakai.sum()), **m.mutu, dt_s=float(dt), langkah=n, waktu_hitung_s=round(time.time() - t0, 1), waktu_siap_s=round(siap, 1), iterasi_total=int(R[:, -1].sum()), tingkat_multigrid=s.K.ukuran, T0_C=T0, durasi_s=float(e[-1]), kenaikan_maks_K=best[0], T_maks_C=best[0] + T0, t_maks_s=float(e[best[1]]), sel_terpanas=int(best[2]), hotspot_mm=[round(float(v * 1e3), 2) for v in m.X[best[3]]],
                kenaikan_maks_akhir_K=float(Tm[:, -1].max() - T0), kenaikan_rata_akhir_K=float(Ta[:, -1].mean() - T0), kenaikan_evaporator_akhir_K=float(a["Tavg_evaporator_C"][-1] - T0), beda_antarsel_akhir_K=float(np.ptp(Ta[:, -1])), beda_dalam_sel_maks_K=float((Tm - Tn).max()), fluks_dasar_rata_akhir_Wm2=float(sum(a["Q_dasar_Cell%d_W" % i][-1] for i in range(1, 7)) / sum(m.luas_kontak["sel_%d" % i] for i in range(1, 7))),
                E_sumber_J=float(a["E_sumber_J"][-1]), E_sel_J=float(a["E_sel_J"][-1]), E_evaporator_J=float(a["E_evaporator_J"][-1]), E_udara_J=float(a["E_udara_J"][-1]), E_lingkungan_J=float(a["E_lingkungan_J"][-1]), sisa_energi_maks_relatif=float(abs(a["E_sisa_J"]).max() / a["E_sumber_J"][-1]), massa_sel_kg=Vc * c["material"]["LFP_Cell_Effective"]["rho"], massa_tembaga_kg=Vk * c["material"]["Copper_Evaporator"]["rho"], luas_luar_m2=m.A_luar)
    return R, info, F, e


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("skenario"); p.add_argument("--level"); p.add_argument("--dt", type=float); p.add_argument("--tag"); p.add_argument("--ubah", nargs="*", default=[]); p.add_argument("--bidang", action="store_true"); p.add_argument("--utas", type=int, default=8); A = p.parse_args()
    import numba; numba.set_num_threads(min(A.utas, numba.config.NUMBA_NUM_THREADS)); SC = json.load(open(os.path.join(V2, "config", "scenarios.json"), encoding="utf-8"))["skenario"][A.skenario]
    if SC["status_data"] == "PENDING_DATA": sys.exit("%s: PENDING_DATA. %s" % (A.skenario, SC["catatan"]))
    ub = dict(SC.get("ubah", {})); [ub.__setitem__(*(lambda k, v: (k, json.loads(v)))(*q.split("=", 1))) for q in A.ubah]; c = konfigurasi(ub)
    if c.get("pendinginan") == "B": sys.exit("Kelompok B hanya tersedia pada FVM.")
    lv = A.level or c["numerik"]["level_baku"]; t0 = time.time(); m = ModelFEM(c, c["mesh"][lv]); print("%s: %d elemen, %d simpul, perakitan %.0f s" % (lv, m.elemen, m.n, time.time() - t0), flush=True)
    R, info, F, e = hitung(m, c, SC["masukan"], A.dt or c["numerik"]["dt_s"], bidang_=A.bidang, bicara=50); info.update(skenario=A.skenario, level=lv, perubahan=ub); D = os.path.join(V2, "results", A.skenario, "FEM", A.tag or lv); os.makedirs(D, exist_ok=True); np.savetxt(os.path.join(D, "riwayat_waktu.csv"), R, "%.8g", ",", header=",".join(KOLOM), comments=""); json.dump(info, open(os.path.join(D, "ringkasan.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    if A.bidang: np.savez_compressed(os.path.join(D, "_medan.npz"), X=m.X.astype(np.float32), P=m.P, Q=m.Q.astype(np.int32), x=m.x, benda=m.body.astype(np.int8), d1=m.d[1].astype(np.int32), d2=m.d[2].astype(np.int32), t=e, T0=info["T0_C"], **{k: v for k, v in F.items() if v is not None})
    print(json.dumps(info, indent=1, ensure_ascii=False))

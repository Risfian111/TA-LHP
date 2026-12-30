"""Jalankan satu kasus V2 dengan FVM.

  python jalankan_fvm.py S01_A [--level M03] [--dt 5] [--tag nama] [--ubah geometri.celah=16 kontak.sel_lantai_W_m2K=1000] [--bidang] [--utas 8]

Hasil: V2/results/<skenario>/FVM/<tag>/{riwayat_waktu.csv, ringkasan.json}. --bidang menyimpan medan suhu akhir dan puncak (_medan.npz)."""
import argparse, json, os, sys, time
import numpy as np
V2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(V2, "config"), os.path.dirname(os.path.abspath(__file__))]
from model_v2 import *
from fvm import Model, Langkah, rata_langkah, _stat

KOLOM = (["Time_s", "Current_A", "Q_pack_W"] + ["%s_Cell%d_C" % (a, i) for a in ("Tavg", "Tmaks", "Tmin", "Tpusat") for i in range(1, 7)] + ["Tavg_evaporator_C", "Tmaks_evaporator_C", "Tmin_evaporator_C"] + ["Tavg_%s_C" % NAMA[i] for i in CU]
         + ["Q_dasar_Cell%d_W" % i for i in range(1, 7)] + ["Q_sisi_x_sel_W", "Q_sisi_z_sel_W", "Q_atas_sel_W", "Q_lingkungan_W", "Q_pendingin_W", "E_sumber_J", "E_sel_J", "E_evaporator_J", "E_udara_J", "E_cairan_J", "E_lingkungan_J", "E_pendingin_J", "E_sisa_J", "iterasi"])


def bangun(c, lv, detail=False):
    G = Geo(c); r = lambda v: round(v, 4); ax, ay, az = ukuran_awal(G, lv); nw = lambda w: lv["dinding"] if w < G.t + 0.6 and w > 1.45 else max(1, lv["dinding"] // 2) if w <= 1.45 else 1
    py, pz = set(map(r, G.py)), set(map(r, G.pz)); px = set(map(r, G.px))
    for a, b in G.pipa:
        for s in (-1, 1): py |= {r(a + s * G.so / 2), r(a + s * G.si / 2)}; pz |= {r(b + s * G.so / 2), r(b + s * G.si / 2)}
    if G.lubang: py |= {r(G.lubang[0] - G.sl / 2), r(G.lubang[0] + G.sl / 2)}; pz |= {r(G.lubang[1] - G.sl / 2), r(G.lubang[1] + G.sl / 2)}
    cair = c.get("cairan", {}).get("tinggi_mm")
    if cair: py.add(r(cair))
    if detail:
        for b in detail_kotak(G): px |= {r(b[0]), r(b[1])}; py |= {r(b[2]), r(b[3])}; pz |= {r(b[4]), r(b[5])}
    x, y, z = [bidang(sorted(p), lv["h"], a, n_min=nw) for p, a in ((px, ax), (py, ay), (pz, az))]; X, Y, Z = [.5 * (a[1:] + a[:-1]) for a in (x, y, z)]
    q = tanda_pipa(G, Y[:, None], Z[None]); body = benda(G, X[:, None, None], Y[None, :, None], Z[None, None], q[None], detail, cair); K, RC = material(c, G); B = c["batas"]; lhp = c.get("pendinginan") == "B"; mati = (JEV, JEVE, LIQ) if lhp else ()
    m = Model(x * 1e-3, y * 1e-3, z * 1e-3, body, K, RC, kontak(c), mati); S = c["suhu"]; m.konveksi("luar", B["h_luar_W_m2K"], S["T_lingkungan_C"], [(a, m.tepi(a, s)) for a, s in ((0, -1), (0, 1), (2, -1), (2, 1), (1, 1))])
    if B.get("h_dasar_W_m2K"): m.konveksi("dasar", B["h_dasar_W_m2K"], S["T_lingkungan_C"], [(1, m.tepi(1, -1))])
    if lhp:                                             # muka tembaga yang menghadap ruang evaporator
        M = []; pad = np.pad(np.isin(body, (JEV, JEVE)), 1)
        for a in range(3):
            for s in (-1, 1): M.append((a, np.isin(body, CU) & np.roll(pad, -s, axis=a)[1:-1, 1:-1, 1:-1]))
        m.konveksi("pendingin", B["h_lhp_W_m2K"], S["T_fluida_C"], M)
    m.kotak = [tuple(slice(int(np.searchsorted(r_, lo - 1e-9)), int(np.searchsorted(r_, hi - 1e-9))) for r_, lo, hi in ((x, G.x0[i], G.x1[i]), (y, 0, G.hs), (z, -G.zs, G.zs))) for i in range(6)]
    for i, b in enumerate(m.kotak):
        if not (m.body[b] == i + 1).all() or abs(m.vol[b].sum() / G.v_sel - 1) > 1e-9: raise ValueError("Volume sel %d tidak sesuai" % (i + 1))
    m.geo = G; m.bidang = [np.array(sorted(v)) * 1e-3 for v in (G.px, G.py, G.pz)]; return m


def hitung(m, c, masukan, dt, tol=None, bidang_=False, bicara=0, multigrid=True):
    t, I, P = sumber(c, masukan); n = max(1, int(round(t[-1] / dt))); e = np.linspace(0, t[-1], n + 1); dt = e[1]; Pa, Ek = rata_langkah(t, P, e); s = Langkah(m, dt, c["suhu"]["T0_C"], tol or c["numerik"]["toleransi_pcg"], bidang=m.bidang if multigrid else None); T0 = s.T0; S = np.zeros(m.n); mask = m.body <= 6; mask &= m.body >= 1
    w = np.where(mask, m.vol / m.geo.v_sel, 0.0); Cb = np.bincount(m.body.ravel(), m.C.ravel(), m.nb); rows = []; Eo = Ec = 0.0; t0 = time.time(); F = {}; best = (-1, 0); cen = []
    for b in m.kotak:
        k = []
        for a, v in zip(range(3), (None, m.geo.hs / 2e3, 0.0)):
            ca = m.c[a]; v = .5 * (m.f[a][b[a].start] + m.f[a][b[a].stop]) if v is None else v; j = int(np.clip(np.searchsorted(ca, v) - 1, b[a].start, b[a].stop - 2)); u = (v - ca[j]) / (ca[j + 1] - ca[j]); k.append(((j, 1 - u), (j + 1, u)))
        cen.append([(i, j, l, p * q * r) for i, p in k[0] for j, q in k[1] for l, r in k[2]])
    amb = [k for k in m.bc if k != "pendingin"]; In = np.interp(e, t, I)

    def fluks(b):
        X, Y, Z = b; T = s.T; g = lambda a, i: m.G[a][tuple(slice(v.start + 1, v.stop + 1) if ax != a else i for ax, v in enumerate(b))]; pick = lambda a, i: T[tuple(v if ax != a else i for ax, v in enumerate(b))]; o = []
        for a, r in enumerate(b): o += [(g(a, r.start + 1) * (pick(a, r.start) - pick(a, r.start - 1))).sum(), (g(a, r.stop + 1) * (pick(a, r.stop - 1) - pick(a, r.stop))).sum()]
        return o                                         # x-, x+, y- (dasar), y+ (atas), z-, z+

    def catat(k):
        nonlocal best
        Sb, hi, lo, at = _stat(s.x, m.body, m.C, m.nb); av = np.divide(Sb, Cb, out=np.zeros(m.nb), where=Cb > 0); Q = np.array([fluks(b) for b in m.kotak]); cu = [i for i in CU if Cb[i] > 0]; Es, Ev, Eu, Eq = Sb[SEL].sum(), Sb[CU + [TERM, CABLE]].sum(), Sb[UDARA].sum(), Sb[LIQ]
        qo = sum(s.keluar(a) for a in amb); qc = s.keluar("pendingin") if "pendingin" in m.bc else 0.0; pus = [sum(w_ * s.T[i, j, l] for i, j, l, w_ in q) for q in cen]
        rows.append(np.r_[e[k], In[k], 6 * In[k] ** 2 * c["listrik"]["R_sel_ohm"], av[SEL] + T0, hi[SEL] + T0, lo[SEL] + T0, np.array(pus) + T0, Sb[cu].sum() / Cb[cu].sum() + T0, hi[cu].max() + T0, lo[cu].min() + T0, [av[i] + T0 if Cb[i] > 0 else np.nan for i in CU], Q[:, 2], Q[:, :2].sum(), Q[:, 4:].sum(), Q[:, 3].sum(), qo, qc, 6 * Ek[k], Es, Ev, Eu, Eq, Eo, Ec, 6 * Ek[k] - Es - Ev - Eu - Eq - Eo - Ec, s.iter])
        j = int(np.argmax(hi[SEL]))
        if hi[SEL][j] > best[0]: best = (hi[SEL][j], k); hitung.hot = (j + 1, np.unravel_index(at[j + 1], m.n)); F["puncak"] = s.T.astype(np.float32) if bidang_ else None

    catat(0)
    for k in range(1, n + 1):
        np.multiply(w, Pa[k - 1], out=S); s.maju(S); Eo += dt * sum(s.keluar(a) for a in amb); Ec += dt * s.keluar("pendingin") if "pendingin" in m.bc else 0.0; catat(k)
        if bidang_ and k % max(1, n // 60) == 0: F["%05d" % k] = s.T.astype(np.float16)
        if bicara and k % bicara == 0: print("  %d/%d t=%.0f s, iterasi %d, %.0f s" % (k, n, e[k], s.iter, time.time() - t0), flush=True)
    F["akhir"] = s.T.astype(np.float32); R = np.array(rows); a = dict(zip(KOLOM, R.T)); hs, ix = hitung.hot; k = best[1]; Tm = np.array([a["Tmaks_Cell%d_C" % i] for i in range(1, 7)]); Ta = np.array([a["Tavg_Cell%d_C" % i] for i in range(1, 7)])
    # Fluks maksimum dan rata-rata dasar sel pada waktu akhir
    b = m.kotak[hs - 1]; mk = [m.G[1][x.start + 1:x.stop + 1, y.start + 1, z.start + 1:z.stop + 1] * (s.T[x, y.start, z] - s.T[x, y.start - 1, z]) / m.luas[1][x, y.start, z] for x, y, z in m.kotak]
    info = dict(solver="FVM Python, bukan ANSYS", volume_kendali=int(m.aktif.sum()), titik_grid=int(np.prod([v + 1 for v in m.n])), grid=list(m.n), **m.mutu(), dt_s=float(dt), langkah=n, waktu_hitung_s=round(time.time() - t0, 1), iterasi_total=int(R[:, -1].sum()), T0_C=T0, durasi_s=float(e[-1]),
                kenaikan_maks_K=float(best[0]), T_maks_C=float(best[0] + T0), t_maks_s=float(e[k]), sel_terpanas=int(hs), hotspot_mm=[round(float(m.c[i][ix[i]] * 1e3), 2) for i in range(3)], kenaikan_maks_akhir_K=float(Tm[:, -1].max() - T0), kenaikan_rata_akhir_K=float(Ta[:, -1].mean() - T0), kenaikan_evaporator_akhir_K=float(a["Tavg_evaporator_C"][-1] - T0),
                beda_antarsel_akhir_K=float(np.ptp(Ta[:, -1])), beda_dalam_sel_maks_K=float((Tm - np.array([a["Tmin_Cell%d_C" % i] for i in range(1, 7)])).max()), fluks_dasar_rata_akhir_Wm2=float(sum(q.sum() * 0 + (q * m.luas[1][x, y.start, z]).sum() for q, (x, y, z) in zip(mk, m.kotak)) / (6 * m.geo.g["sel_x"] * m.geo.g["sel_z"] * 1e-6)), fluks_dasar_maks_akhir_Wm2=float(max(q.max() for q in mk)),
                E_sumber_J=float(a["E_sumber_J"][-1]), E_sel_J=float(a["E_sel_J"][-1]), E_evaporator_J=float(a["E_evaporator_J"][-1]), E_udara_J=float(a["E_udara_J"][-1]), E_lingkungan_J=float(a["E_lingkungan_J"][-1]), E_pendingin_J=float(a["E_pendingin_J"][-1]), sisa_energi_maks_relatif=float(abs(a["E_sisa_J"]).max() / a["E_sumber_J"][-1]),
                massa_sel_kg=float(m.vol[(m.body >= 1) & (m.body <= 6)].sum() * c["material"]["LFP_Cell_Effective"]["rho"]), massa_tembaga_kg=float(m.vol[np.isin(m.body, CU)].sum() * c["material"]["Copper_Evaporator"]["rho"]), luas_luar_m2=m.bc["luar"]["A"])
    return R, info, F, e


def nilai(s):
    try: return json.loads(s)
    except ValueError: return s


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("skenario"); p.add_argument("--level", default=None); p.add_argument("--dt", type=float); p.add_argument("--tag"); p.add_argument("--ubah", nargs="*", default=[]); p.add_argument("--bidang", action="store_true"); p.add_argument("--detail", action="store_true"); p.add_argument("--utas", type=int, default=8); p.add_argument("--hitung-grid", action="store_true"); p.add_argument("--diagonal", action="store_true", help="prasyarat diagonal, untuk memeriksa multigrid"); A = p.parse_args()
    import numba; numba.set_num_threads(min(A.utas, numba.config.NUMBA_NUM_THREADS)); SC = json.load(open(os.path.join(V2, "config", "scenarios.json"), encoding="utf-8"))["skenario"][A.skenario]
    if SC["status_data"] == "PENDING_DATA": sys.exit("%s: PENDING_DATA. %s" % (A.skenario, SC["catatan"]))
    ub = dict(SC.get("ubah", {})); ub.update({k: nilai(v) for k, v in (q.split("=", 1) for q in A.ubah)}); c = konfigurasi(ub); lv = A.level or c["numerik"]["level_baku"]; m = bangun(c, c["mesh"][lv], A.detail)
    if A.hitung_grid: print(lv, m.n, int(m.aktif.sum()), m.mutu()); sys.exit()
    R, info, F, e = hitung(m, c, SC["masukan"], A.dt or c["numerik"]["dt_s"], bidang_=A.bidang, bicara=50, multigrid=not A.diagonal); info.update(skenario=A.skenario, level=lv, perubahan=ub, detail_terminal_kabel=A.detail)
    D = os.path.join(V2, "results", A.skenario, "FVM", A.tag or lv); os.makedirs(D, exist_ok=True); np.savetxt(os.path.join(D, "riwayat_waktu.csv"), R, "%.8g", ",", header=",".join(KOLOM), comments=""); json.dump(info, open(os.path.join(D, "ringkasan.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    if A.bidang: np.savez_compressed(os.path.join(D, "_medan.npz"), x=m.f[0], y=m.f[1], z=m.f[2], benda=m.body.astype(np.int8), t=e, T0=info["T0_C"], **{k: v for k, v in F.items() if v is not None})
    print(json.dumps(info, indent=1, ensure_ascii=False))

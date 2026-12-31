"""Audit hasil ANSYS V1 langsung dari berkas solver (ds.dat, file.rth) dan berkas ekspor. Tidak mengubah berkas V1.

  python AUDIT_V1.py        butuh: numpy, scipy, numba, ansys-mapdl-reader (sumber terbuka, tidak memerlukan ANSYS)

Keluaran di V2/audit: hasil_audit_v1.json, BODY_REGISTER_V1.csv, kontak_v1.csv, berkas_v1.csv, energi_v1.csv, metrik_perbandingan_v1.csv."""
import csv, hashlib, json, os, re, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); V2 = os.path.dirname(HERE); BASE = os.path.dirname(V2); sys.path.insert(0, os.path.join(BASE, "18_Python_Solver"))
from fem_mesh_ansys import read_deck, Mesh, read_nlh, tcc_model
C = json.load(open(os.path.join(V2, "config", "thermal_v2.json"), encoding="utf-8")); PK = os.path.normpath(os.path.join(BASE, C["v1"]["paket"])); NM = C["v1"]["proyek"]
MECH = os.path.join(PK, "06_ANSYS_Workbench", NM + "_files", "dp0", "SYS", "MECH"); EXP = os.path.join(PK, "11_Simulation_Results", "Mechanical", NM, "S01_A"); T0 = 20.71
CELLS = ["Battery_Cell_%02d" % i for i in range(1, 7)]; CU = ["Evaporator_Wall_Lower", "Evaporator_Wall_Upper", "Evaporator_Floor", "Evaporator_Top"]


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


def baca_txt(p):
    L = open(p, encoding="cp1252").read().splitlines(); a = np.array([[float(v.replace(",", ".")) for v in l.split("\t")[:2]] for l in L[1:] if l.strip()])
    return L[0].split("\t")[1], a[:, 0].astype(int), a[:, 1]


def tulis(nama, kepala, baris):
    with open(os.path.join(HERE, nama), "w", newline="", encoding="utf-8-sig") as f: w = csv.writer(f); w.writerow(kepala); w.writerows(baris)


def metrik(a, b, t):
    """a = pembanding, b = ANSYS. Galat dalam K."""
    e = a - b; ia, ib = int(np.argmax(a)), int(np.argmax(b))
    return dict(RMSE_K=float(np.sqrt((e ** 2).mean())), MAE_K=float(abs(e).mean()), MBE_K=float(e.mean()), maks_abs_K=float(abs(e).max()), t_maks_abs_s=float(t[abs(e).argmax()]), beda_puncak_K=float(a[ia] - b[ib]), beda_waktu_puncak_s=float(t[ia] - t[ib]), galat_akhir_K=float(e[-1]))


if __name__ == "__main__":
    t0 = time.time(); H = dict(proyek=NM); U = []
    # 1. Berkas ekspor
    D = {}; rows = []
    for f in sorted(os.listdir(EXP)):
        p = os.path.join(EXP, f)
        if f.endswith(".txt"):
            u, n, v = baca_txt(p); D[f[:-4]] = (n, v); rows.append([f, os.path.getsize(p), u, len(n), n.min(), n.max(), len(np.unique(n)), "%.4f" % v.min(), "%.4f" % v.max(), "%.5f" % v.mean(), sha(p)])
        else: rows.append([f, os.path.getsize(p), "", "", "", "", "", "", "", "", sha(p)])
    tulis("berkas_v1.csv", ["Berkas", "Byte", "Besaran", "Baris_simpul", "Simpul_min", "Simpul_maks", "Simpul_unik", "Min", "Maks", "Rata_simpul", "SHA256"], rows)
    # 2. Pemetaan simpul ke benda dari ds.dat
    deck = read_deck(os.path.join(MECH, "ds.dat")); m = Mesh(deck, os.path.join(MECH, "solve.out")); used = np.flatnonzero(m.map >= 0); X = deck["xyz"]
    nod = {b: np.unique(e) for b, _, e in deck["bodies"]}; air = [b for b in nod if b not in CELLS + CU]; S = lambda L: np.unique(np.concatenate([nod[b] for b in L]))
    sel_n, cu_n, air_n = S(CELLS), S(CU), S(air); hanya = np.setdiff1d(air_n, np.union1d(sel_n, cu_n))
    H["simpul"] = dict(total=len(used), sel=len(sel_n), evaporator=len(cu_n), sel_dan_evaporator_bersama=len(np.intersect1d(sel_n, cu_n)), udara_semua=len(air_n), udara_saja=len(hanya), sisa_yang_ditanyakan=len(used) - len(sel_n) - len(cu_n))
    H["elemen"] = dict(padat=int(sum(len(e) for _, _, e in deck["bodies"])), konveksi=int(len(deck["surf"])), kontak=int(sum(len(q) for p in deck["pairs"] for *_, q in p["blok"])))
    U.append(("Simpul tak dikenal = simpul benda udara", H["simpul"]["sisa_yang_ditanyakan"] == H["simpul"]["udara_saja"], "%d simpul" % len(hanya)))
    for k, n in (("Temperatur_total", used), ("Temperatur_sel", sel_n), ("Temperatur_evaporator", cu_n)) + tuple(("Temperatur_" + c, nod[c]) for c in CELLS):
        U.append(("Nomor simpul %s sama dengan ds.dat" % k, np.array_equal(np.sort(D[k][0]), n), "%d simpul" % len(n)))
    # 3. file.rth: waktu tersimpan dan medan suhu
    from ansys.mapdl import reader as pr
    r = pr.read_binary(os.path.join(MECH, "file.rth")); ts = np.array(r.time_values); F = []
    for i in range(r.nsets):
        n, v = r.nodal_solution(i); q = np.full(len(X), np.nan); q[n] = v[:, 0]; F.append(q[used])
    F = np.array(F); full = lambda k: (lambda q: (q.__setitem__(used, F[k]), q)[1])(np.full(len(X), np.nan)); last = full(-1); H["set_hasil"] = dict(jumlah=int(r.nsets), pertama_s=float(ts[0]), terakhir_s=float(ts[-1]), selang_rata_s=float(np.diff(ts).mean()))
    for k in ["Temperatur_total", "Temperatur_sel", "Temperatur_evaporator"] + ["Temperatur_" + c for c in CELLS]:
        n, v = D[k]; e = abs(v - last[n]).max(); U.append(("%s = file.rth pada waktu akhir" % k, e < 6e-4, "beda terbesar %.1e K (pembulatan 3 desimal)" % e))
    # 4. Fluks: total terhadap komponen
    n, f = D["Fluks_panas_total_sel"]; o = np.argsort(n); K = []
    for a in "XYZ": nn, v = D["Fluks_panas_arah_" + a]; q = np.argsort(nn); assert np.array_equal(nn[q], n[o]); K.append(v[q])
    K = np.array(K); mag = np.sqrt((K ** 2).sum(0)); e = abs(mag - f[o]); H["fluks"] = dict(maks_total=float(f.max()), min_total=float(f.min()), rata_simpul=float(f.mean()), beda_maks_terhadap_komponen=float(e.max()), maks_abs_komponen={a: float(abs(K[i]).max()) for i, a in enumerate("XYZ")}, simpul_maks=int(n[f.argmax()]), posisi_maks_mm=[float(round(1e3 * v, 2)) for v in X[n[f.argmax()]]])
    # Ekspor Mechanical memuat 5 angka penting. Toleransi tiap simpul = setengah satuan terakhir dari total dan ketiga komponen.
    half = lambda v: 0.5 * 10.0 ** (np.floor(np.log10(np.maximum(abs(v), 1e-12))) - 4); tol = half(f[o]) + (abs(K) * half(K)).sum(0) / np.maximum(mag, 1e-12)
    H["fluks"]["rasio_maks_terhadap_toleransi_pembulatan"] = float((e / tol).max())
    U.append(("Fluks total = akar jumlah kuadrat komponen", bool((e <= tol * 1.001).all()), "beda terbesar %.1e W/m2, %.2f kali toleransi pembulatan ekspor" % (e.max(), (e / tol).max())))
    # 5. rekap.csv terhadap medan simpul
    R = np.array([[float(v) for v in x[:8]] for x in csv.reader(open(os.path.join(EXP, "rekap.csv"))) if len(x) >= 8 and "Time" not in x[0]]).reshape(-1, 7, 8); av = np.zeros((len(F), 7)); hi = av.copy(); lo = av.copy(); ns = av.copy()
    for j, grp in enumerate([[c] for c in CELLS] + [CU]):
        V = np.concatenate([m.body[b]["V"] for b in grp]); E = np.vstack([m.body[b]["e"] for b in grp]); N = np.unique(E)
        for i in range(len(F)): av[i, j] = V @ F[i][E].mean(1) / V.sum(); hi[i, j] = F[i][N].max(); lo[i, j] = F[i][N].min(); ns[i, j] = F[i][N].mean()
    H["rekap"] = dict(beda_maks_rata_volume_K=float(abs(av - R[:, :, 2]).max()), beda_maks_rata_simpul_K=float(abs(ns - R[:, :, 2]).max()), beda_maks_K=float(abs(hi - R[:, :, 3]).max()), beda_min_K=float(abs(lo - R[:, :, 4]).max()), waktu_sama=bool(np.allclose(ts, R[:, 0, 0], atol=1e-3)))
    U.append(("Tavg di rekap.csv = rata-rata volume", H["rekap"]["beda_maks_rata_volume_K"] < 1e-4, "beda terbesar %.1e K" % H["rekap"]["beda_maks_rata_volume_K"]))
    H["akhir_per_bagian"] = {b: dict(min=float(lo[-1, j]), rata_volume=float(av[-1, j]), rata_simpul=float(ns[-1, j]), maks=float(hi[-1, j])) for j, b in enumerate(CELLS + ["Evaporator"])}
    # 6. Puncak: set tersimpan terhadap semua langkah solver
    nl = read_nlh(os.path.join(MECH, "file.nlh")); k = int(nl[:, 1].argmax()); ks = int(hi[:, :6].max(1).argmax()); cm = int(hi[ks, :6].argmax()); nn = nod[CELLS[cm]]; hot = nn[np.argmax(full(ks)[nn])]; fin = nod[CELLS[int(hi[-1, :6].argmax())]]; hf = fin[np.argmax(last[fin])]
    H["puncak"] = dict(langkah_solver=len(nl), T_semua_langkah_C=float(nl[k, 1]), t_semua_langkah_s=float(nl[k, 0]), T_set_tersimpan_C=float(hi[ks].max()), t_set_tersimpan_s=float(ts[ks]), sel=cm + 1, posisi_mm=[float(round(1e3 * v, 2)) for v in X[hot]], T_akhir_C=float(hi[-1, :6].max()), sel_akhir=int(hi[-1, :6].argmax()) + 1, posisi_akhir_mm=[float(round(1e3 * v, 2)) for v in X[hf]], T_min_akhir_C=float(np.nanmin(last)))
    # 7. Neraca energi dari medan ANSYS. Sumber dan keluaran diintegralkan pada langkah solver (cara ANSYS: nilai akhir langkah).
    d = np.genfromtxt(os.path.join(BASE, "05_Thermal_Inputs", "Eksperimen", "S01_2_Wirewound_Thermal_Input.csv"), delimiter=",", names=True); tq, Pq = d["Time_s"], d["Q_Pack_W"]; cum = np.r_[0, np.cumsum(np.diff(tq) * .5 * (Pq[1:] + Pq[:-1]))]; tt = nl[:, 0]; Ea = np.cumsum(np.diff(np.r_[0, tt]) * np.interp(tt, tq, Pq))
    cap = lambda grp: np.array([sum(m.body[b]["C"] * (m.body[b]["V"] @ (F[i][m.body[b]["e"]].mean(1) - T0)) for b in grp) for i in range(len(F))])
    Es, Ec, Eu = cap(CELLS), cap(CU), cap(air); qo = np.array([8.0 * (m.hs @ (F[i] - T0)) for i in range(len(F))]); Eo = np.r_[0, np.cumsum(np.diff(np.r_[0, ts]) * .5 * (qo + np.r_[0, qo[:-1]]))][1:]; Eg = np.interp(ts, tt, Ea); sisa = Eg - Es - Ec - Eu - Eo
    tulis("energi_v1.csv", ["Time_s", "E_sumber_eksak_J", "E_sumber_langkah_ANSYS_J", "E_sel_J", "E_evaporator_J", "E_udara_J", "Q_keluar_W", "E_keluar_J", "Sisa_J", "Sisa_persen"], [["%.3f" % ts[i], "%.3f" % np.interp(ts[i], tq, cum)] + ["%.3f" % v for v in (Eg[i], Es[i], Ec[i], Eu[i], qo[i], Eo[i], sisa[i])] + ["%.3f" % (100 * sisa[i] / Eg[i]) if Eg[i] > 1 else ""] for i in range(len(ts))])
    H["energi_akhir"] = dict(sumber_eksak_J=float(cum[-1]), sumber_langkah_J=float(Eg[-1]), sel_J=float(Es[-1]), evaporator_J=float(Ec[-1]), udara_J=float(Eu[-1]), keluar_J=float(Eo[-1]), sisa_J=float(sisa[-1]), sisa_persen=float(100 * sisa[-1] / Eg[-1])); U.append(("Neraca energi V1 tertutup", abs(sisa[-1] / Eg[-1]) < 0.01, "sisa %.2f J dari %.1f J (%.2f%%), keluaran diintegralkan dari 40 set" % (sisa[-1], Eg[-1], 100 * sisa[-1] / Eg[-1])))
    I = d["Current_A"]; dt = tq[-1]; H["arus"] = dict(I_maks_A=float(I.max()), I_rms_A=float(np.sqrt((np.diff(tq) * (I[1:] ** 2 + I[1:] * I[:-1] + I[:-1] ** 2) / 3).sum() / dt)), Q_pack_maks_W=float(Pq.max()), durasi_s=float(dt), adiabatik_sel_K=float(cum[-1] / sum(m.body[b]["C"] * m.body[b]["V"].sum() for b in CELLS)))
    # 8. Register benda
    P = m.P["materials"]; reg = []; satu = {c["kontak"]: [] for c in m.con}
    for c in m.con:
        for a, b in ((c["kontak"], c["target"]), (c["target"], c["kontak"])): satu.setdefault(a, []).append("%s (%.0f W/m2K, %.0f mm2)" % (b, c["tcc"], c["luas"] * 1e6))
    luar = {b: 0.0 for b in nod}
    from fem_mesh_ansys import quad_gauss
    A = quad_gauss(X[deck["surf"]])[1].sum(1)
    for b in CU: luar[b] = float(A[np.isin(deck["surf"], nod[b]).all(1)].sum())
    fungsi = lambda b: "Sel baterai, sumber panas volumetrik I2R" if b in CELLS else "Evaporator tembaga" if b in CU else "Udara jaket evaporator (konduksi efektif)" if b.startswith("Jacket") else "Udara ruang baterai (konduksi efektif)"
    for i, (b, mid, e) in enumerate(deck["bodies"]):
        q = P["LFP_Cell_Effective" if b in CELLS else "Copper_Evaporator" if b in CU else "Air_Gap_Jacket" if b.startswith("Jacket") else "Air_Gap_Top" if b.startswith("Air_Above") or b == "Air_Chamber_Upper" else "Air_Gap_Chamber"]
        x = X[nod[b]] * 1e3; V = m.body[b]["V"].sum(); jj = CELLS.index(b) if b in CELLS else None
        cek = "Dimensi sesuai CAD V2 awal; celah 23 mm tidak sesuai CAD akhir 19 mm" if b in CELLS else "Pipa sumbu dihapus, port ditutup" if b.startswith("Evaporator_Wall") else "Tutup terpisah dimodelkan menyatu dengan cincin" if b == "Evaporator_Top" else "Kontak dengan sel 250 W/m2K (asumsi)" if b == "Evaporator_Floor" else "k efektif (asumsi terhitung), tanpa aliran"
        reg.append([i + 1, b, "sel" if b in CELLS else "tembaga" if b in CU else "udara", " x ".join("%.1f" % v for v in np.ptp(x, 0)), "%.1f" % (V * 1e9), "%.5f" % (V * q["rho"]), len(e), len(nod[b]), fungsi(b), "%.1f" % (H["energi_akhir"]["sumber_langkah_J"] / 6) if b in CELLS else 0, "; ".join(satu.get(b, [])) or "simpul bersama", "konveksi 8 W/m2K, %.0f mm2" % (luar[b] * 1e6) if luar.get(b) else "-", cek])
    tulis("BODY_REGISTER_V1.csv", ["ID", "Nama", "Material", "Dimensi_mm", "Volume_mm3", "Massa_kg", "Elemen", "Simpul", "Fungsi", "Energi_sumber_J", "Kontak", "Kondisi_batas", "Catatan_validitas"], reg)
    tulis("kontak_v1.csv", ["Pasangan", "Benda_kontak", "Benda_target", "y_mm", "Luas_mm2", "TCC_W_m2K", "Otomatis"], [[c["nama"], c["kontak"], c["target"], "%.1f" % c["y"], "%.1f" % (c["luas"] * 1e6), "%g" % c["tcc"], c["otomatis"]] for c in m.con])
    # Mutu mesh dengan rumus Element Quality ANSYS untuk heksahedral: 41,5692 V / (jumlah kuadrat 12 rusuk)^1,5
    R_ = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)]; mt, ra, baji = [], [], 0
    for b, _, e in deck["bodies"]:
        x = X[e]; L2 = np.stack([((x[:, i] - x[:, j]) ** 2).sum(1) for i, j in R_], 1); hx = L2.min(1) > 1e-16; baji += int((~hx).sum()); v = m.body[b]["V"]; v = v.reshape(len(e), -1).sum(1); mt.append((41.5692 * v / L2.sum(1) ** 1.5)[hx]); ra.append(np.sqrt(L2.max(1)[hx] / L2.min(1)[hx]))
    mt, ra = np.concatenate(mt), np.concatenate(ra); H["mutu_mesh"] = dict(heksahedral=len(mt), baji=baji, mutu_min=float(mt.min()), mutu_rata=float(mt.mean()), rasio_aspek_maks=float(ra.max()))
    H["benda"] = dict(jumlah=len(nod), sel=6, tembaga=4, udara=len(air), massa_sel_kg=float(sum(m.body[b]["V"].sum() for b in CELLS) * 2183), massa_tembaga_kg=float(sum(m.body[b]["V"].sum() for b in CU) * 8933)); U.append(("Semua TCC tertulis manual", not any(c["otomatis"] for c in m.con), "%d pasangan" % len(m.con)))
    # 9. Pembanding FEM dan FVM
    d = np.genfromtxt(os.path.join(EXP, "perbandingan.csv"), delimiter=",", names=True); t = d["Time_s"]; M = []
    for q, nm in (("dTmaks", "Maksimum sel"), ("dTrata", "Rata-rata sel"), ("dTevap", "Rata-rata evaporator")):
        for s in ("FEM", "FVM"): z = metrik(d["%s_%s_K" % (q, s)], d[q + "_ANSYS_K"], t); M.append([s, nm] + [z[c] for c in z]); H.setdefault("pembanding", {})["%s_%s" % (s, q)] = z
    tulis("metrik_perbandingan_v1.csv", ["Solver", "Besaran"] + list(z), [x[:2] + ["%.6g" % v for v in x[2:]] for x in M]); H["uji"] = [dict(uji=a, status="PASS" if b else "FAIL", bukti=c) for a, b, c in U]
    # Kendali waktu yang benar-benar tertulis pada input
    raw = open(os.path.join(MECH, "ds.dat"), encoding="latin-1").read(); H["kendali"] = {k: re.search(r"(?m)^%s,([^\n!]*)" % k, raw).group(1).strip() for k in ("deltim", "time", "thopt", "kbc", "autots", "tunif")}; H["luas_konveksi_m2"] = float(m.Aout)
    json.dump(H, open(os.path.join(HERE, "hasil_audit_v1.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    np.savez_compressed(os.path.join(V2, "audit", "_medan_v1.npz"), t=ts, rata=av, maks=hi, min=lo, akhir=F[-1].astype(np.float32), xyz=X[used].astype(np.float32))
    for a, b, c in U: print("%-6s %-55s %s" % ("PASS" if b else "FAIL", a, c))
    print(json.dumps({k: H[k] for k in H if k != "uji"}, indent=1, ensure_ascii=False)); print("%.0f s" % (time.time() - t0))

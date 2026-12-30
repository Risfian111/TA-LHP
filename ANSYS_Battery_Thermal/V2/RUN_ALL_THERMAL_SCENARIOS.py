"""Jalankan semua skenario V2 yang arus ukurnya tersedia. Skenario tanpa data ditandai PENDING_DATA dan tidak dihitung.

  python RUN_ALL_THERMAL_SCENARIOS.py [--level M01] [--status]      --status: hanya tulis tabel status, tanpa menghitung
Keluaran: results/STATUS_SKENARIO.csv. Grup B memakai koefisien pendinginan asumsi dan hanya punya solver FVM."""
import argparse, csv, glob, json, os, sys
V2 = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, V2); from RUN_S01_A import jalan, tunggu, ringkas, P
KOL = ["Skenario", "Judul", "R_beban_ohm", "Masukan_arus", "Data_arus", "FEM_Python", "FVM_Python", "ANSYS_V2", "Kenaikan_maks_K", "Catatan"]


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--level", default="M01"); p.add_argument("--status", action="store_true"); A = p.parse_args(); S = json.load(open(P("config", "scenarios.json"), encoding="utf-8"))["skenario"]; ada = [s for s, v in S.items() if v["status_data"] == "TERSEDIA" and os.path.exists(P("thermal_inputs", v["masukan"]))]; ok = True; u = str(max(1, (os.cpu_count() or 4) // 4))
    if not A.status:
        for s in ada: ok &= tunggu([jalan("jalan_%s_%s_%s" % (k, s, A.level), P("python_" + k, "jalankan_%s.py" % k), s, "--level", A.level, "--utas", u) for k in (["fvm"] if s.endswith("B") else ["fem", "fvm"])])
    R = []
    for s, v in S.items():
        d = lambda k: sorted(glob.glob(P("results", s, k, "*", "ringkasan.json"))); st = {k: "RUN" if d(k) else "NOT_RUN" for k in ("FEM", "FVM")}; an = glob.glob(P("results", s, "ANSYS", "*", "rekap.csv")); pend = s not in ada
        if s.endswith("B"): st["FEM"] = "TIDAK_TERSEDIA"
        m = ["M04", "M03", "M02", "M01", "h_500"]; k, t = next(((k, t) for k in ("FEM", "FVM") for t in m if os.path.exists(P("results", s, k, t, "ringkasan.json"))), (None, None)); R.append([s, v["judul"], v["R_beban_ohm"], v["masukan"], "PENDING_DATA" if pend else "TERSEDIA"] + (["PENDING_DATA"] * 3 + ["", v["catatan"]] if pend else [st["FEM"], st["FVM"], "REQUIRES_VERIFICATION" if an else "NOT_RUN", "%.4f (%s %s)" % (ringkas(s, k, t)[0], k, t) if k else "", v["catatan"]]))
    with open(P("results", "STATUS_SKENARIO.csv"), "w", newline="", encoding="utf-8-sig") as f: w = csv.writer(f); w.writerow(KOL); w.writerows(R)
    for r in R: print("%-6s %-13s FEM %-15s FVM %-13s ANSYS %-13s %s" % (r[0], r[4], r[5], r[6], r[7], r[8]))
    sys.exit(not ok)

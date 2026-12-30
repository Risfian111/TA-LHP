"""Jalankan S01-A V2 dengan FEM dan FVM Python serentak, lalu periksa energi dan bandingkan kedua solver.

  python RUN_S01_A.py [--level M01] [--dt 5]
M01 selesai kira-kira 1 menit di laptop 8 inti. M03 kira-kira 7 menit. Hasil ANSYS dibuat oleh JALANKAN_ANSYS_V2.bat."""
import argparse, csv, json, os, sys, time
V2 = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(V2, "mechanical")); from BUILD_MECHANICAL_V2 import jalan, tunggu, P


def ringkas(s, k, tag): d = json.load(open(P("results", s, k, tag, "ringkasan.json"), encoding="utf-8")); return [d["kenaikan_maks_K"], d["kenaikan_rata_akhir_K"], d["kenaikan_evaporator_akhir_K"]]


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--level", default="M01"); p.add_argument("--dt", default="5"); A = p.parse_args(); t0 = time.time(); u = str(max(1, (os.cpu_count() or 4) // 4)); a = ["S01_A", "--level", A.level, "--dt", A.dt, "--utas", u]
    if not tunggu([jalan("jalan_%s_S01_A_%s" % (k, A.level), P("python_" + k, "jalankan_%s.py" % k), *a) for k in ("fem", "fvm")]): sys.exit(1)
    ok = tunggu([jalan("neraca_energi", P("verification", "VERIFY_ENERGY_BALANCE.py")), jalan("lintas_solver", P("verification", "COMPARE_ANSYS_FEM_FVM.py"))]); print("\n%-6s %12s %12s %12s   (kenaikan, K)" % ("", "maks sel", "rata sel", "evaporator")); R = [ringkas("S01_A", k, A.level) for k in ("FEM", "FVM")]
    for n, r in zip(("FEM", "FVM", "selisih"), R + [[x - y for x, y in zip(*R)]]): print("%-7s" % n + "%12.4f %12.4f %12.4f" % tuple(r))
    print("%.0f s" % (time.time() - t0)); sys.exit(not ok)

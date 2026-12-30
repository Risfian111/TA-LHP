"""Mengapa NTC naik jauh lebih besar daripada simulasi? Uji hipotesis, BUKAN penyetelan model.
Kombinasi resistansi dan suhu ruang dihitung untuk X05 (20 Des) dan S01 (25 Des).
R 23,8 dan 7,3 mOhm/sel berasal dari jumlah enam kanal JK BMS dibagi 6, termasuk sambungan
(BTMS_Proteus_Final/07_Data_Validation/Parameter_Identification/hambatan_sel_antarsesi.csv).
Keluaran: 13_Validation/uji_hipotesis_NTC.csv"""
import numpy as np
import studies, validate

CASES = {"X05_A": [(4.0, None), (4.0, 25.0), (4.0, 30.0), (23.8, None), (23.8, 30.0), (12.0, 30.0)],
         "S01_A": [(4.0, None), (4.0, 25.0), (4.0, 30.0), (7.3, None), (7.3, 30.0)]}
rows = []
for sid, L in CASES.items():
    f, chs = validate.NTC[sid]; e = validate.read(validate.os.path.join(validate.R, "05_Thermal_Inputs", f)); t = e["Time_s"]; m = []
    for c in chs:
        x = validate.b3950(e["TT%02d_C" % c], c); m.append(x[t >= t[-1] - 30].mean() - x[t <= 30].mean())
    base = studies.cases()[sid]["Tamb"]
    for R, Ta in L:
        fn = (lambda g, P, s, Ta=Ta: s.update(Tamb=Ta)) if Ta else (lambda g, P, s: None)
        M, info, s = studies.run_variant(sid, fn, R / 4.0); rows.append([sid, R, Ta or base, M[1], min(m), max(m), float(np.mean(m)), "ya" if min(m) <= M[1] <= max(m) else "tidak"])
        print(sid, "R %.1f mOhm" % R, "Truang %.1f" % (Ta or base), "naik rata-rata %.2f K" % M[1], "| NTC %.2f sampai %.2f" % (min(m), max(m)), flush=True)
validate.write("uji_hipotesis_NTC.csv", ["Skenario", "R_mOhm_per_sel", "Suhu_ruang_C", "Kenaikan_rata_sel_simulasi_K", "Kenaikan_NTC_min_K", "Kenaikan_NTC_maks_K", "Kenaikan_NTC_rata_K", "Di_dalam_rentang_NTC"], rows)

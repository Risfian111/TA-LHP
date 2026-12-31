"""Audit dua sensor arus pada sesi S06 dan tulis masukan termal untuk masing-masing.
  python audit/AUDIT_ARUS.py -> audit/audit_arus.csv, thermal_inputs/*.csv, config/current_sources.json
Rekaman tidak diskala atau dihaluskan. Tidak ada sensor yang dinyatakan benar: alat acuan belum ada."""
import csv, json, os
import numpy as np
V3 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); V2 = os.path.join(os.path.dirname(V3), "V2"); R, VS, RB = .004, 22 * 146 * 65e-9, 3.3
d = np.genfromtxt(os.path.join(V2, "experimental_data", "S01_A_telemetri.csv"), delimiter=",", names=True, encoding="utf-8-sig"); t, J, A = d["Time_s"], d["Current_A"], d["I_INA226_A"]; b = J > .5; s = (t > 120) & (t < 1165); satu = (t > 72) & (t < 78); Vb, Vi = d["V_pack_BMS_V"], d["V_pack_INA226_V"]; B = []; S = {}
for n, I, f, v in (("CURRENT_JK_BMS", J, "S01_2WW_JK_BMS.csv", Vb), ("CURRENT_INA226", A, "S01_2WW_INA226.csv", Vi)):
    P = I ** 2 * R; T = np.c_[t, I, np.repeat(P[:, None], 6, 1), 6 * P, np.repeat(P[:, None] / VS, 6, 1)]; kol = ["Time_s", "Current_A"] + ["Q_Cell%d_W" % i for i in range(1, 7)] + ["Q_Pack_W"] + ["q_Cell%d_Wm3" % i for i in range(1, 7)]
    with open(os.path.join(V3, "thermal_inputs", f), "w", newline="") as q: w = csv.writer(q); w.writerow(kol); w.writerows([["%.12g" % x for x in r] for r in T])
    m = int(I.argmax()); S[n] = dict(maks_A=I[m], rms_A=(np.trapezoid(I ** 2, t) / t[-1]) ** .5, muatan_Ah=np.trapezoid(I, t) / 3600, panas_pack_maks_W=6 * P[m], energi_J=np.trapezoid(6 * P, t), V_per_I_dua_resistor_ohm=float(np.median(v[s] / I[s])), V_per_I_satu_resistor_ohm=float(np.median(v[satu] / I[satu])))
k = np.median(A[s] / J[s]); q = np.percentile(A[s] / J[s], [2.5, 97.5]); i = int(np.argmin(abs(J - 10.561) + abs(A - 6.7)))
B = [["Arus maksimum (A)", "maks_A"], ["Arus RMS seluruh durasi (A)", "rms_A"], ["Muatan keluar (Ah)", "muatan_Ah"], ["Panas pack maksimum, R 4 mOhm (W)", "panas_pack_maks_W"], ["Energi panas pack (J)", "energi_J"], ["V/I saat 1 resistor (ohm), nominal %.2f" % RB, "V_per_I_satu_resistor_ohm"], ["V/I saat 2 resistor (ohm), nominal %.2f" % (RB / 2), "V_per_I_dua_resistor_ohm"]]
with open(os.path.join(V3, "audit", "audit_arus.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["Besaran", "JK BMS", "INA226"]); [w.writerow([n] + ["%.4f" % S[x][z] for x in S]) for n, z in B]; w.writerow(["Rasio INA226/JK saat beban penuh, median (95%)", "1", "%.4f (%.4f sampai %.4f)" % (k, *q)]); w.writerow(["Titik contoh t = %.1f s (A)" % t[i], "%.3f" % J[i], "%.3f" % A[i]])
json.dump({"_catatan": "Pilihan arus V3. Kedua sensor belum dikalibrasi, jadi JK BMS dipakai sebagai acuan perhitungan karena sama dengan V1 dan V2, bukan karena terbukti lebih akurat.", "sumber": {
 "CURRENT_JK_BMS": dict(berkas="S01_2WW_JK_BMS.csv", status="REQUIRES_VERIFICATION", catatan="V/I lebih dekat ke nilai nominal resistor, tetapi resistor itu sendiri belum diukur."),
 "CURRENT_INA226": dict(berkas="S01_2WW_INA226.csv", status="REQUIRES_VERIFICATION", catatan="Rasio terhadap JK hampir konstan %.3f. Pola ini cocok dengan salah skala shunt, belum dibuktikan." % k),
 "CURRENT_VALIDATED_REFERENCE": dict(berkas=None, status="PENDING_DATA", catatan="Butuh rekaman clamp meter atau shunt terkalibrasi pada sesi yang sama.")}}, open(os.path.join(V3, "config", "current_sources.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(open(os.path.join(V3, "audit", "audit_arus.csv"), encoding="utf-8-sig").read())

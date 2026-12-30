"""Audit baca-saja snapshot Git dan rekaman BTMS. Python >= 3.10, tanpa paket tambahan.

Jalankan dengan python audit_sumber.py. TA-LHP dan BTMS harus berdampingan.
Keluaran CSV hanya ditulis di folder skrip. SHA-256 di tabel inventaris merujuk
isi objek Git asli, sehingga bebas dari pengaturan autocrlf saat checkout.
"""
from collections import Counter
import csv
from datetime import datetime, timedelta, timezone
import gzip
from hashlib import sha256
import io
import json
import math
from pathlib import Path, PurePosixPath
import statistics as st
import subprocess
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
TA = PROJECT.parent
BTMS = TA.parent / "BTMS"
MAIN = "e85152f13b8d68505365e4334649aad9d99c65fd"
V8 = "49fbd6a3a59c05d13669a29dcc25cbe17c2abe66"
MON = "9ae540b6076c62e7a45115c453a62156ceb7f485"
V8_DIR = "BTMS_Simulink_V8/"
FRAME_PATH = "tests/fixtures/raw/"
WIB = timezone(timedelta(hours=7))


def check(condition, msg):
    if not condition:
        raise ValueError(msg)


def write(name, rows):
    with (HERE / name).open("w", encoding="utf-8-sig", newline="") as f:
        out = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)
    print(name, len(rows))


def git(repo, *args):
    return ["git", "-c", "safe.directory=" + repo.resolve().as_posix(), "-C", str(repo), *args]


def tree(repo, rev):
    data = subprocess.check_output(git(repo, "ls-tree", "-rz", rev))
    items = {}
    for line in data.rstrip(b"\0").split(b"\0"):
        header, filename = line.decode("utf-8").split("\t", 1)
        _, typ, oid = header.split()
        check(typ == "blob", filename)
        items[filename] = oid
    return items


def blobs(repo, entries):
    # Satu respons per objek agar ZIP dan biner CAD tidak menumpuk di memori.
    with subprocess.Popen(git(repo, "cat-file", "--batch"), stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as proc:
        for path, oid in entries.items():
            proc.stdin.write((oid + "\n").encode())
            proc.stdin.flush()
            head = proc.stdout.readline().split()
            check(head[:2] == [oid.encode(), b"blob"], path)
            buf = proc.stdout.read(int(head[2]))
            check(len(buf) == int(head[2]) and proc.stdout.read(1) == b"\n", path)
            yield path, oid, buf
        proc.stdin.close()
        check(proc.wait() == 0, "git cat-file")


def csv_header(data):
    lines = data.decode("utf-8-sig", errors="replace").splitlines()
    useful = [s for s in lines if s.strip() and not s.startswith("#")]
    if not useful:
        return "Tanpa baris data"
    if lines[0].startswith("#!"):
        return "Data Streamer tanpa judul kolom"
    head = useful[0]
    delim = ";" if head.count(";") > head.count(",") else ","
    fields = next(csv.reader([head], delimiter=delim))
    return " | ".join(fields[:9]) + (f" … ({len(fields)} kolom)" if len(fields) > 9 else "")


def classify(path, data):
    p = PurePosixPath(path)
    n, ext = p.name, p.suffix.lower()
    name = p.stem.replace("_", " ")
    if ext in (".zip", ".slx", ".docx"):
        with ZipFile(io.BytesIO(data)) as z:
            check(z.testzip() is None, "CRC " + path)
            if ext == ".zip":
                check(all(x.lower().endswith(".step") for x in z.namelist()), path)
                return ("Rakitan STEP lengkap", " + ".join(z.namelist()), "Properti termal, ukuran lapangan",
                        "CRC arsip sesuai, interferensi rakitan dilaporkan", "Acuan tata letak V2")
            if ext == ".slx":
                return ("Model Simulink V8", name, "Model perpindahan panas",
                        "CRC arsip sesuai, belum dieksekusi saat audit", "Acuan listrik")
            if n.startswith("04_"):
                return ("Ringkasan revisi CAD 26 Des 2026", "Boks 344 × 198 × 209 mm, skala foto, 46 interferensi",
                        "Dimensi hasil ukur lapangan", "Dokumen desain sementara", "Periksa asumsi geometri")
            return ("Dokumen Proteus untuk Bab 3–4", "Rangkaian, proteksi, beban",
                    "Naskah TA lengkap, suhu evaporator", "Dokumen pendukung", "Acuan listrik")
    if n == "batrai.SLDPRT":
        return ("Badan sel", "Prisma termal X/Y/Z 22 × 146 × 65 mm", "Massa dan sifat efektif terukur",
                "Dimensi dari ekspor STEP subrakitan", "Acuan sementara")
    if n == "BOX BATERAI.SLDPRT":
        return ("Boks evaporator", "344 × 198 × 209 mm, dinding 2 mm", "Bahan dan tebal hasil ukur",
                "Dimensi dari ekspor STEP subrakitan", "Acuan sementara")
    if n == "BATERAI + EVAPORATOR.SLDASM":
        return ("Subrakitan SolidWorks V2", "Enam sel, boks berjaket, tutup, port", "Sifat kontak fisik, busbar terkonfirmasi",
                "Rujukan ekspor STEP", "Acuan sementara")
    if ext in (".sldasm", ".sldprt"):
        return ("Rakitan" if ext == ".sldasm" else "Komponen SolidWorks", name, "Verifikasi dimensi fisik dan termal",
                "Biner diinventarisasi", "Konteks CAD")
    if n.endswith("_raw_frames.jsonl.gz"):
        sid = n[:3].upper()
        return ("Payload MQTT " + sid, "uptime_ms, I JK dan INA, V pack dan 6 sel, alarm, TT01–06",
                "Kalibrasi independen, lokasi NTC, suhu ruang dan dinding",
                "Rekaman perangkat, lihat audit_frame.csv",
                {"S04": "X04 singkat", "S05": "X05 tambahan", "S06": "S01 bertahap"}[sid])
    if "/raw_experiments/" in path or ("/datasets/raw/" in path and ext == ".csv"):
        role = "Sesi M2" if "cell 2" in n else "Sesi M3" if "cell 3" in n else "Identitas CELL4 belum pasti"
        return ("Data Streamer", "ms, I INA, V pack, V1–6, alarm", "Jumlah resistor, suhu NTC terverifikasi",
                role + ", ada baris cacat", "Arsip terpisah dari S01–S03")
    if ext == ".gz" and n.endswith(".jsonl.gz"):
        return ("Fixture JSONL khusus", name, "Sesi lengkap tanpa tumpang tindih", "Cuplikan atau rentang diperluas", "Jangan integrasikan")
    if n.endswith("_events.csv"):
        return ("Log peristiwa lama", csv_header(data), "Konfirmasi trip oleh BMS", "Mencakup inferensi", "Konteks saja")
    if (path.startswith("tests/fixtures/legacy/") or "/datasets/raw/" in path) and ".csv" in n:
        reason = {"S01": "Simulator", "S02": "Simulator", "S03": "Tanpa beban", "S04": "Ekspor parsial", "S05": "Ekspor parsial"}
        return ("CSV dashboard lama", csv_header(gzip.decompress(data) if ext == ".gz" else data),
                "Jumlah resistor terkonfirmasi", reason[n[:3]], "Dikecualikan, cek payload asli")
    if n in ("sessions.json", "db_test_sessions.json", "db_protection_events_sessions.json"):
        return ("Metadata BTMS lama", "Sesi atau peristiwa", "Profil arus lengkap", "Sebagian angka sesi keliru", "Cek silang waktu saja")
    if path == "config/system.json":
        return ("Konfigurasi BTMS", "R100, NTC, 30/22 Ah, 3,3 Ω", "Kalibrasi independen",
                "verified=false untuk R100 dan suhu", "Pemeriksaan mutu")
    if path == "config/calibration.json":
        return ("Konfigurasi lama", "Gains, offset, ketidakpastian bawaan", "Waktu dan pelaksana kalibrasi",
                "calibratedAt=null", "Jangan kutip sebagai hasil ukur")
    if n.startswith("skenario_S") and n.endswith("_TEORI.csv"):
        return ("Profil arus Simulink V8", "t_s, I_A, V1–6, setelah_indikasi_UVP",
                "Data sensor", "Teoretis", "T0" + n[11] + " saja")
    if ext == ".csv":
        columns = csv_header(data)
        if n in ("hambatan_sel_antarsesi.csv", "parameter_sel_M4.csv", "pembagian_hambatan_multimeter.csv"):
            return ("Identifikasi hambatan kanal", columns, "Pemisahan sambungan dari sel pada 6 kanal",
                    "Memuat sambungan atau polarisasi", "Pembanding sensitivitas")
        if n in ("tabel_ocv_semu_M4.csv", "ocv_ilustratif_V3.csv", "OCV_used.csv", "lut_empiris_V6.csv"):
            return ("Kurva listrik", columns, "OCV(T,SOC) dan koefisien entropi terukur",
                    "Model ilustratif atau empiris", "Tidak cukup untuk Bernardi")
        if "Parameter_Identification" in path or "Comparison" in path or "validation/" in path or "processed/" in path:
            return ("Hasil olah " + name, columns, "Bukti kalibrasi absolut", "Turunan", "Pemeriksaan silang")
        return ("Tabel " + name, columns, "Profil arus asli terverifikasi",
                "Turunan atau parameter model", "Dokumentasi listrik")
    if ext == ".m":
        return ("Skrip MATLAB", name, "Input termal lengkap", "Kode sumber", "Telusuri metode V1–V8")
    if ext in (".pdsprj", ".mat", ".hex", ".cpp", ".c") and path.startswith("BTMS_"):
        return ("Proyek atau keluaran listrik", name, "Kalibrasi termal", "Simulasi, firmware atau emulator", "Konteks listrik")
    if ext in (".png", ".webp") and path.startswith(("TA_CAHYO_", "BTMS_")):
        return ("Gambar CAD" if "AS_BUILT" in path else "Grafik arsip", name, "Pengukuran termal lengkap",
                "Visual pendukung", "Pembanding visual")
    if ext in (".md", ".txt"):
        return ("Dokumentasi", name, "Profil I(t) terverifikasi", "Sumber pendukung", "Cek silang deskripsi")
    if path.startswith("arduino/") and "secrets" not in n:
        return ("Firmware dan konfigurasi", name, "Bukti versi terpasang", "Arsip atau revisi kandidat", "Acuan instrumentasi")
    if path.startswith(("server/", "config/", "tests/", "tools/")):
        return ("Pengolahan atau pengujian BTMS", name, "Rekaman discharge lengkap",
                "Perangkat lunak", "Konteks akuisisi")
    if path.startswith("BTMS_Proteus_Final/08_Outputs/"):
        return ("Keluaran Proteus", name, "Pengukuran termal", "Turunan", "Konteks listrik")
    return ("Pelengkap repositori", ext or n, "Masukan termal langsung", "Inventaris", "Tidak dipakai")


def inventory():
    base, v8, btms = tree(TA, MAIN), tree(TA, V8), tree(BTMS, MON)
    check(all(v8.get(p) == oid for p, oid in base.items()), "Berkas bersama V8 berbeda dari main")
    extra = {p: o for p, o in v8.items() if p not in base}
    check(all(p.startswith(V8_DIR) for p in extra), "Ada tambahan di luar V8")
    rows, hashes = [], {}
    for repo, source, rev, files in ((TA, "TA-LHP main + revision/simulink-v8", MAIN, base),
                                      (TA, "TA-LHP revision/simulink-v8", V8, extra),
                                      (BTMS, "BTMS main", MON, btms)):
        for path, oid, data in blobs(repo, files):
            function, available, missing, status, use = classify(path, data)
            digest = sha256(data).hexdigest()
            hashes[repo.name, path] = digest
            rows.append(dict(Berkas=path, Sumber=source, Fungsi=function, Tersedia=available,
                             Tidak_tersedia=missing, Validitas=status, Kelayakan=use,
                             Commit=rev, Object_ID=oid, Bytes=len(data), SHA256=digest))
    write("inventaris_sumber.csv", rows)
    return hashes


def resolve(hashes, name):
    rel = V8_DIR + ("results/skenario_" + name[9:12] + "_TEORI.csv" if name.startswith("V8_TEORI")
                    else "datasets/raw/" + name)
    return hashes["TA-LHP", rel], rel


def provenance(hashes):
    rows = []
    for p in sorted((PROJECT / "03_Raw_Experimental_Data").iterdir(), key=lambda f: f.name.lower()):
        if p.suffix not in (".csv", ".gz"):
            continue
        expected, rel = resolve(hashes, p.name)
        raw = p.read_bytes()
        same = sha256(raw).hexdigest() == expected
        if not same and p.suffix == ".csv":
            same = sha256(raw.replace(b"\r\n", b"\n")).hexdigest() == expected
        check(same, "Salinan berbeda dari V8 " + p.name)
        other = ""
        if not p.name.startswith("V8_TEORI"):
            key = ("BTMS", FRAME_PATH + p.name) if p.suffix == ".gz" else ("TA-LHP", "BTMS_Simulink_V1_V7/raw_experiments/" + p.name)
            check(hashes[key] == expected, "Sumber berbeda " + p.name)
            other = "/".join(key)
        rows.append(dict(Salinan=p.name, Sumber_V8=rel, Sumber_lain=other, SHA256_git=expected,
                         Status="Cocok dengan sumber setelah normalisasi CRLF jika perlu"))
    check(len(rows) == 9, "Jumlah profil sumber berubah")
    write("asal_input.csv", rows)


def git_csv(rel):
    content = subprocess.check_output(git(TA, "show", V8 + ":" + V8_DIR + rel))
    return list(csv.DictReader(io.StringIO(content.decode("utf-8-sig"))))


def increment(t, y):
    return [(b - a) * (v + w) * 0.5 for a, b, v, w in zip(t, t[1:], y, y[1:])]


def energy(t, amps):
    return math.fsum(increment(t, [6 * .004 * a**2 for a in amps]))


def phases(t, amps):
    # Kelompokkan tingkat arus, tanpa menyimpulkan jumlah resistor dari arus.
    state = [int(x > .5) + int(x > 7.5) for x in amps]
    start = [0] + [i for i in range(1, len(state)) if state[i] != state[i-1]]
    check([state[i] for i in start] == [0, 1, 2, 1, 0], "Tingkat arus S06")
    spans, labels = [], ["Diam", "Rendah", "Tinggi", "Rendah", "Diam"]
    for i, j, label in zip(start, start[1:] + [len(t) - 1], labels):
        spans.append(dict(Fase=label, Mulai_s=t[i], Akhir_s=t[j], Durasi_s=round(t[j]-t[i], 3),
                          I_median_A=st.median(amps[i:j]), E_pack_4mOhm_per_sel_J=round(energy(t[i:j+1], amps[i:j+1]), 8)))
    check(abs(math.fsum(s["E_pack_4mOhm_per_sel_J"] for s in spans)-energy(t, amps)) < 1e-6, "Fase S06")
    write("fase_S06.csv", spans)


def audit_frames(raw):
    configs = json.loads(subprocess.check_output(git(BTMS, "show", MON + ":config/system.json")))
    r100 = configs["current"]["r100"]
    check(not r100["verified"] and not configs["temperature"]["calibration"]["verified"], "Kalibrasi berubah")
    frames, temp = [], []
    for path in sorted(raw.glob("*_raw_frames.jsonl.gz")):
        sid = path.name[:3].upper()
        records = [json.loads(line) for line in gzip.decompress(path.read_bytes()).splitlines()]
        samples = [json.loads(rec["payload"]) for rec in records]
        check(all(rec["session_id"] == sid for rec in records), sid)
        check(all(s["source"] == "esp32_can" for s in samples), sid + " sumber")
        n = len(samples)
        t = [(s["uptime_ms"] - samples[0]["uptime_ms"]) / 1000 for s in samples]
        dt = [round(b-a, 3) for a, b in zip(t, t[1:])]
        seq_gaps = sum((b["seq"]-a["seq"]) % 256 != 1 for a, b in zip(samples, samples[1:]))
        check(min(dt) > 0 and max(dt) < 5 and not seq_gaps, "Urutan waktu " + sid)
        ina = [s["pack_current_a"] for s in samples]
        check(all(s["ina_shunt_valid"] and math.isfinite(s["pack_current_a"]) for s in samples), sid)
        missing = [i for i, s in enumerate(samples) if not s["bms_current_valid"]]
        check(all(abs(ina[i]) < 0.05 for i in missing), "JK hilang saat berbeban " + sid)
        jk = [-s["bms_current_a"] if s["bms_current_valid"] else 0 for s in samples]
        active = [i for i, a in enumerate(jk) if a > .5]
        check(st.median(ina[i] for i in active) < 0 and st.median(jk) >= 0, "Polaritas " + sid)
        delta = [abs(jk[i]+ina[i]) for i in active]
        estimate = [abs(jk[i]+(ina[i]-r100["offsetA"])*r100["gain"]) for i in active]
        bad_cells = [s for s in samples if not s["cell_voltage_valid"] or
                     not all(1.5 < (v or 0) < 4.3 for v in s["cell_voltages"]) or
                     abs(sum(s["cell_voltages"]) - s["total_cell_voltage"]) > .02]
        bad_bus = [s for s in samples if not s["ina_pack_valid"] or not 9 < s["pack_voltage_v"] < 25.8]
        start = datetime.fromtimestamp(records[0]["ts_ms"]/1000, WIB).isoformat(timespec="milliseconds")
        frames.append(dict(Sesi=sid, Terima_awal_WIB=start, Sampel=n, Durasi_uptime_s=t[-1],
                           Durasi_server_s=(records[-1]["ts_ms"]-records[0]["ts_ms"])/1000,
                           dt_median_s=st.median(dt), dt_maks_s=max(dt),
                           Duplikat=n-len(set(t)), Mundur=sum(d < 0 for d in dt), Urutan_putus=seq_gaps,
                           CAN_putus=sum(not s["can_connected"] for s in samples),
                           I_JK_kosong=len(missing), INA_abs_maks_saat_JK_kosong_A=max((abs(ina[i]) for i in missing), default=""),
                           V_sel_rusak=len(bad_cells), V_sel_rusak_flag_sah=sum(s["cell_voltage_valid"] for s in bad_cells),
                           V_INA_rusak=len(bad_bus), Alarm_tidak_tersedia=sum(not s["alarm_valid"] for s in samples),
                           Alarm_aktif=sum(s["alarm_valid"] and s["alarm_bits"] != 0 for s in samples),
                           JK_mulai_aktif_s=t[active[0]], JK_kembali_diam_s=t[active[-1]+1] if active[-1]+1<n else "",
                           I_puncak_JK_discharge_A=max(jk), I_akhir_JK_discharge_A=jk[-1],
                           Med_abs_INA_raw_JK_A=round(st.median(delta), 6),
                           Med_abs_INA_est_JK_A=round(st.median(estimate), 6),
                           Maks_abs_INA_est_JK_A=round(max(estimate), 6),
                           Ah_JK=round(math.fsum(increment(t, jk))/3600, 9),
                           E_JK_pack_4mOhm_per_sel_J=round(energy(t, jk), 9)))
        for j in range(6):
            observed = [s["temperatures_c"][j] for s in samples if s["temperature_valid"][j]]
            reject = j == 0 or (j == 3 and sid != "S05")
            temp.append(dict(Sesi=sid, Kanal=f"TT0{j+1}", Sampel=n, Flag_sah=len(observed),
                             Min_flag_sah_C=min(observed), Median_flag_sah_C=st.median(observed),
                             Maks_flag_sah_C=max(observed), Di_luar_19p5_29_C=sum(not 19.5 <= x <= 29 for x in observed),
                             Status="Keluarkan" if reject else "Diagnostik saja"))
        if sid == "S06":
            phases(t, jk)
    check(len(frames) == 3, "Jumlah rekaman")
    write("audit_frame.csv", frames)
    write("audit_ntc.csv", temp)


def audit_streamer(raw):
    expected = git_csv("datasets/processed/baris_ditolak.csv")
    overview = []
    for file in sorted(raw.glob("*.csv"), key=lambda p: p.name.lower()):
        if file.name.startswith("V8_"):
            continue
        sid = "CELL" + next(c for c in file.name if c.isdigit())
        records = [(i, s.split(",")) for i, s in enumerate(file.read_text(encoding="utf-8-sig").splitlines(), 1)
                   if s and not s.startswith("#!")]
        width = Counter(len(row) for _, row in records).most_common(1)[0][0]
        good, bad, noalarm = [], [], []
        for i, row in records:
            try:
                if len(row) != width or row[1] not in ("OK", "ERROR") or row[22] != "OK":
                    raise ValueError
                stamp = int(row[0])
                if good and stamp <= good[-1][0]:
                    raise ValueError
                if row[1] == "OK":
                    v = list(map(float, row[2:8]))
                    alarm = int(row[21]) if row[14] == "OK" else None
                    if not 1.5 < min(v) <= max(v) < 4.3 or abs(sum(v) - float(row[8])) > .02:
                        raise ValueError
                else:
                    alarm = None
                current = float(row[25])
                if not abs(current - float(row[24])/.75) < .02:
                    raise ValueError
                if row[1] == "OK" and alarm is None:
                    noalarm.append(i)
                good.append((stamp, current, alarm, row[1] == "OK"))
            except ValueError:
                bad.append(i)
        # V8 juga menolak baris dengan tegangan JK sah, tetapi kode alarm kosong.
        check(sorted(bad + noalarm) == [int(r["baris"]) for r in expected if r["sesi"] == sid], "Perbedaan filter " + sid)
        dt = [(b[0]-a[0])/1000 for a, b in zip(good, good[1:])]
        overview.append(dict(Sesi=sid, Baris=len(records), Lolos=len(good), Ditolak=len(bad),
                             Nomor_ditolak=" ".join(map(str, bad)), Durasi_s=(good[-1][0]-good[0][0])/1000,
                             dt_median_s=st.median(dt), dt_maks_s=max(dt),
                             V_JK_kosong=sum(not g[3] for g in good),
                             Alarm_kosong=sum(g[2] is None for g in good),
                             Ditolak_tambahan_V8=" ".join(map(str, noalarm)),
                             Alarm_aktif=sum(g[2] not in (0, None) for g in good),
                             I_INA_raw_median_aktif_A=st.median(g[1] for g in good if g[1] > .5)))
    write("audit_streamer.csv", overview)


def audit_theory(raw):
    ref = git_csv("results/ringkasan_skenario.csv")
    summary = []
    for p in sorted(raw.glob("V8_TEORI*.csv")):
        sid = p.stem[-3:]
        item = next(r for r in ref if r["skenario"] == sid and r["set_parameter"] == "TEORI")
        values = list(csv.DictReader(io.StringIO(p.read_text(encoding="utf-8-sig"))))
        pre = [float(v["t_s"]) for v in values if v["setelah_indikasi_UVP"] == "0"]
        cut = float(item["t_indikasi_UVP_s"])
        summary.append(dict(Skenario="T"+sid[1:], Resistor=item["n_resistor"], Arus_awal_A=item["I_awal_A"],
                            dt_median_s=st.median(b-a for a, b in zip(pre, pre[1:])),
                            UVP_ringkasan_s=cut, Akhir_flag_nol_s=pre[-1], Selisih_s=pre[-1]-cut))
    write("audit_teori.csv", summary)


if __name__ == "__main__":
    provenance(inventory())
    source = PROJECT / "03_Raw_Experimental_Data"
    audit_frames(source)
    audit_streamer(source)
    audit_theory(source)

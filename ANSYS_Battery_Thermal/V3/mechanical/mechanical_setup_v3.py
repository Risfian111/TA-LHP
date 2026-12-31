# encoding: utf-8
# Mechanical V3 (IronPython), dijalankan build_project_v3.wbjn. V3, MODE (mesh | solve | lanjut), SKENARIO, NAME diisi di sana.
# Dasarnya mechanical_setup_v2.py yang sudah menyelesaikan S01_A di 2024 R1. Yang baru di V3:
#   - benda KOTAK sudah dipotong jadi balok dan prisma, jadi metode Automatic menyapunya menjadi heksahedral tanpa MultiZone
#   - ukuran lokal per kelompok benda, batas simpul menurut profil, pemeriksaan RAM dan ruang simpan sebelum solve
#   - langkah awal 0,5 s, catatan mesh per benda, mode mesh saja dan lanjut solve
import os, json, time, traceback, csv, System, shutil, math
LOG = open(os.path.join(V3, 'logs', 'mechanical_%s.log' % NAME), 'a' if MODE == 'lanjut' else 'w')
def say(s):
    LOG.write('%s %s\n' % (time.strftime('%H:%M:%S'), s)); LOG.flush()
P = json.load(open(os.path.join(V3, 'materials', 'material_parameters_v3.json'))); S = P['skenario'][SKENARIO]
SIZE = float(os.environ.get('BT_SIZE', '6')); DT = float(os.environ.get('BT_DT', '5')); NOUT = int(os.environ.get('BT_NOUT', '50')); LAPIS = int(os.environ.get('BT_LAPIS', '2')); LIMIT = float(os.environ.get('BT_LIMIT_K', '0.02'))
PROFIL = {'STANDARD': 400000, 'HIGH': 1500000, 'ULTRA': 4000000, 'EXTREME': 15000000}; NP = os.environ.get('BT_PROFIL', 'STANDARD').upper(); MAKS_SIMPUL = int(os.environ.get('BT_MAKS_SIMPUL') or PROFIL.get(NP, 400000)); METODE = os.environ.get('BT_METODE', 'AUTO').upper()
# Batas di atas dibuat proyek ini supaya komputer tidak kehabisan memori. Batas simpul dari lisensi ANSYS terpisah dan tidak disentuh.
TAB = json.load(open(os.path.join(V3, 'geometry', 'BODY_TABLE_V3.json')))['benda']; KON = json.load(open(os.path.join(V3, 'geometry', 'CONTACT_TABLE_V3.json')))['kontak']
MAT = dict((t['nama'], t['material']) for t in TAB); JENIS = dict((t['nama'], t['jenis']) for t in TAB); CELLS = ['Battery_Cell_%02d' % i for i in range(1, 7)]; CU = [n for n in sorted(MAT) if n.startswith('Cu_')]; MATI = [n for n in MAT if n.startswith('Air_Evap')] if S['pendinginan'] == 'B' else []
B, T, MUKA, ISI = {}, {}, {}, {}; TCC_SET = []

def Q(v, u): return Quantity('%.10g [%s]' % (v, u))
def near(a, b): return abs(a - b) < 2e-5
def sel(ids):
    s = ExtAPI.SelectionManager.CreateSelectionInfo(SelectionTypeEnum.GeometryEntities); s.Ids = [int(i) for i in ids]; return s
def ns(name, ids):
    if not ids: raise ValueError('Seleksi kosong ' + name)
    n = Model.AddNamedSelection(); n.Location = sel(ids); n.Name = name; say('NS %s: %d entitas' % (name, len(ids)))

def setup_model():
    ExtAPI.Application.ActiveUnitSystem = MechanicalUnitSystem.StandardMKS
    for a in DataModel.GeoData.Assemblies:
        for p in a.Parts:
            for b in p.Bodies: B[b.Name.split('\\')[-1]] = b
    for t in Model.Geometry.GetChildren(DataModelObjectCategory.Body, True): T[t.Name.split('\\')[-1]] = t
    if set(B) != set(MAT) or set(T) != set(MAT): raise ValueError('Benda tidak sama dengan BODY_TABLE_V3: kurang %s, lebih %s' % (sorted(set(MAT) - set(B)), sorted(set(B) - set(MAT))))
    for n in T: T[n].Material = MAT[n]
    for n in MATI: T[n].Suppressed = True
    for n in B:
        for f in B[n].Faces: MUKA.setdefault(f.Id, set()).add(n)
    say('%d benda, material terpasang, %d benda dimatikan' % (len(B), len(MATI)))
    for n in CELLS: ns(n, [B[n].Id])
    ns('Evaporator_01', [B[n].Id for n in CU])
    ns('Terminal', [B[n].Id for n in sorted(B) if n.startswith('Terminal')])
    ns('Thermal_Contact_Surface', [f.Id for n in CELLS for f in B[n].Faces if near(f.Centroid[1], 0.0)])
    ext = {}
    for n in CU + ['Air_Lid_Slot']:
        for f in B[n].Faces:
            c = f.Centroid
            if near(abs(c[0]), P['luar_x_m']) or near(abs(c[2]), P['luar_z_m']) or near(c[1], P['atas_y_m']): ext[f.Id] = f
    try: A = sum(float(f.Area) for f in ext.values())
    except Exception as e: A = None; say('PERINGATAN: luas muka tidak dapat dibaca (%s)' % e)
    if A is not None:
        if A > 1e5 * P['luas_luar_m2']: A = A * 1e-6
        say('Luas muka luar %.6f m2, acuan %.6f' % (A, P['luas_luar_m2']))
        if abs(A - P['luas_luar_m2']) > 1e-3 * P['luas_luar_m2']: raise ValueError('Luas muka luar tidak sesuai')
    ns('Ambient_Exposed_Surface', list(ext))
    ev = [i for i in MUKA if [n for n in MUKA[i] if n.startswith('Air_Evap')] and [n for n in MUKA[i] if n.startswith('Cu_')]]
    ns('Cooling_Interface', ev)
    kontak()

def kontak():
    """Setiap pasangan pada CONTACT_TABLE_V3 harus punya kontak. Pasangan lain dimatikan. TCC diisi manual."""
    acu = dict((tuple(sorted((k['a'], k['b']))), k['tcc_W_m2K']) for k in KON if k['a'] not in MATI and k['b'] not in MATI); ada = {}
    for g in Model.Connections.Children:
        for c in g.Children:
            try: a = set(n for i in c.SourceLocation.Ids for n in MUKA[i]); b = set(n for i in c.TargetLocation.Ids for n in MUKA[i])
            except: continue
            p = [k for k in acu if (k[0] in a and k[1] in b) or (k[0] in b and k[1] in a)]
            if not p or len(set(acu[k] for k in p)) != 1: c.Suppressed = True; say('kontak %s dimatikan: %s - %s' % (c.Name, sorted(a), sorted(b))); continue
            v = acu[p[0]]; c.ContactType = ContactType.Bonded; c.AutomaticThermalConductance = False; c.ThermalConductanceValue = Q(v, 'W m^-1 m^-1 C^-1'); TCC_SET.append(float(v)); [ada.__setitem__(k, ada.get(k, 0) + 1) for k in p]
            say('kontak %s | %s - %s%s | %g' % (c.Name, p[0][0], p[0][1], ' dan %d pasangan lain' % (len(p) - 1) if len(p) > 1 else '', v))
    kurang = [k for k in acu if k not in ada]
    if kurang: raise ValueError('Kontak belum terdeteksi: %s. Tambahkan manual sesuai geometry/CONTACT_TABLE_V3.json.' % kurang)
    say('kontak aktif %d untuk %d pasangan' % (len(TCC_SET), len(acu)))

def check_deck(path):
    """Nilai kontak manual harus benar-benar tertulis pada input solver, bukan nilai otomatis."""
    vals = []; f = open(path)
    try:
        for line in f:
            if line.startswith('rmod,cid,14,'):
                t = line.split(',')[3].split('!')[0].strip()
                try: vals.append(float(t))
                except ValueError: raise ValueError('Kontak masih memakai konduktansi otomatis (%s). Solve dibatalkan.' % t)
    finally: f.close()
    a, b = sorted(vals), sorted(TCC_SET)
    if not a: say('PERINGATAN: baris TCC tidak ditemukan pada input solver. Periksa kontak secara manual.'); return
    if len(a) != len(b) or any(abs(x - y) > 1e-4 * y for x, y in zip(a, b)): raise ValueError('TCC pada input solver tidak sama dengan yang diminta (%d dan %d nilai)' % (len(a), len(b)))
    say('CEK KONTAK LULUS: %d nilai manual tertulis pada input solver' % len(a))

def kelompok(n):
    if n.startswith('Battery'): return 'sel'
    if n.startswith('Terminal'): return 'terminal'
    if n.startswith('Cu_Wick') or n.startswith('Air_Tube') or n.startswith('Air_Partition'): return 'pipa'
    return 'tembaga' if n.startswith('Cu_') else 'udara'

def sumber_daya(simpul):
    """RAM kosong dan ruang simpan terhadap perkiraan kasar. Koefisien dari konfigurasi, bukan angka resmi ANSYS."""
    r = P['perkiraan']; ram = simpul * r['ram_byte_per_simpul'] / 1e9; simpan = simpul * (r['disk_byte_per_simpul_tetap'] + NOUT * r['disk_byte_per_simpul_per_set']) / 1e9
    try:
        from System.IO import DriveInfo; bebas = DriveInfo(os.path.splitdrive(V3)[0]).AvailableFreeSpace / 1e9
    except Exception as e: bebas = None; say('PERINGATAN: ruang simpan tidak terbaca (%s)' % e)
    ada = float(os.environ.get('BT_RAM_BEBAS_GB') or 0)
    say('SUMBER DAYA: %d simpul, perkiraan RAM %.1f GB (kosong %s), simpan %.1f GB (kosong %s)' % (simpul, ram, '%.1f GB' % ada if ada else 'tidak diketahui', simpan, '%.1f GB' % bebas if bebas is not None else 'tidak diketahui'))
    if (ada and ram > ada) or (bebas is not None and simpan + 2 > bebas):
        if os.environ.get('BT_PAKSA') == '1': say('PERINGATAN: sumber daya kurang, tetap dilanjutkan atas permintaan pengguna (BT_PAKSA=1)')
        else: raise ValueError('PENDING_RESOURCES: RAM atau ruang simpan kurang untuk mesh ini. Mesh sudah tersimpan, solve tidak dijalankan.')

def set_mesh():
    m = Model.Mesh; m.ElementOrder = ElementOrder.Linear; m.ElementSize = Q(SIZE * 1e-3, 'm'); aktif = [n for n in B if n not in MATI]; bebas = [n for n in aktif if JENIS[n] == 'bebas']; sapu = [n for n in aktif if JENIS[n] != 'bebas']
    a = m.AddAutomaticMethod(); a.Location = sel([B[n].Id for n in sapu]); a.Method = MethodType.MultiZone if METODE == 'MULTIZONE' else MethodType.Automatic
    if bebas: c = m.AddAutomaticMethod(); c.Location = sel([B[n].Id for n in bebas]); c.Method = MethodType.Automatic
    say('metode %s untuk %d benda yang bisa disapu, Automatic untuk %d benda bebas: %s' % (METODE, len(sapu), len(bebas), bebas))
    def ukuran(nama, ids, isi):
        z = None
        try: z = m.AddSizing(); z.Location = sel(ids); isi(z); say('ukuran %s: %d entitas' % (nama, len(ids)))
        except Exception as e:
            say('PERINGATAN: ukuran %s tidak dipasang (%s)' % (nama, e))
            if z is not None: z.Delete()
    def tebal(z): z.Type = SizingType.NumberOfDivisions; z.NumberOfDivisions = LAPIS
    if LAPIS > 1:
        tipis = {}
        for n in aktif:
            if n.startswith('Cu_') and not n.startswith('Cu_Wick'):
                for e in B[n].Edges:
                    if near(e.Length, P['tebal_m']): tipis[e.Id] = 1
        if tipis: ukuran('tebal pelat, %d lapis' % LAPIS, list(tipis), tebal)
        else: say('PERINGATAN: rusuk setebal pelat tidak ditemukan')
    for k, f in sorted(P['ukuran_lokal'].items()):
        ids = [B[n].Id for n in aktif if kelompok(n) == k]
        def isi(z, h=max(SIZE * f, 0.3)): z.Type = SizingType.ElementSize; z.ElementSize = Q(h * 1e-3, 'm')
        if ids: ukuran('%s %.3g mm' % (k, max(SIZE * f, 0.3)), ids, isi)
    def buat(cara):
        t = time.time(); m.GenerateMesh(); m.MeshMetric = MeshMetricType.ElementQuality; say('MESH %s %g mm | node %d | elemen %d | mutu min %s rata %s | %.0f s' % (cara, SIZE, m.Nodes, m.Elements, m.Minimum, m.Average, time.time() - t)); ISI.clear()
        for n in aktif: ISI[n] = (int(T[n].Nodes), int(T[n].Elements))
        kosong = [n for n in aktif if ISI[n][1] == 0]
        if kosong: say('Benda tanpa elemen: %s' % kosong)
        return kosong if m.Elements > 0 else list(aktif)
    kosong = list(aktif)
    try: kosong = buat(METODE)
    except Exception as e: say('Mesh %s gagal: %s' % (METODE, e))
    if kosong and METODE == 'MULTIZONE': say('PERINGATAN: MultiZone tidak menutup %d benda, dikembalikan ke Automatic' % len(kosong)); a.Method = MethodType.Automatic; kosong = buat('AUTO')
    if kosong: raise ValueError('Mesh gagal: %d benda tanpa elemen, %s' % (len(kosong), kosong[:6]))
    tet = [n for n in sapu if ISI[n][1] > 1.6 * ISI[n][0]]; hexa = sum(ISI[n][1] for n in aktif if n not in tet and n not in bebas); say('Elemen dari benda yang tersapu: %.1f persen. Perkiraan dari rasio elemen/simpul; benda bertetrahedral: %s' % (100.0 * hexa / m.Elements, tet[:10] or 'tidak ada'))
    mutu = {}
    for nm in ('ElementQuality', 'AspectRatio', 'JacobianRatioCornerNodes', 'Skewness', 'WarpingFactor', 'OrthogonalAngle'):
        try: m.MeshMetric = getattr(MeshMetricType, nm); mutu[nm] = (float(m.Minimum), float(m.Maximum), float(m.Average)); say('MUTU %-26s min %.4g maks %.4g rata %.4g' % ((nm,) + mutu[nm]))
        except Exception as e: say('PERINGATAN: metrik %s tidak terbaca (%s)' % (nm, e))
    dst = os.path.join(V3, 'mesh_independence', 'ansys', NAME)
    if not os.path.isdir(dst): os.makedirs(dst)
    f = open(os.path.join(dst, 'mesh_per_benda.csv'), 'w'); f.write('Benda,Induk,Material,Bentuk,Metode,Orde,Ukuran_mm,Simpul,Elemen,Status\n')
    for n in sorted(ISI): f.write('%s,%s,%s,%s,%s,Linear,%.3g,%d,%d,%s\n' % (n, n.split('__')[0], MAT[n], JENIS[n], 'Automatic' if n in bebas else METODE, max(SIZE * P['ukuran_lokal'].get(kelompok(n), 1.0), 0.3), ISI[n][0], ISI[n][1], 'PASS' if ISI[n][1] else 'FAIL'))
    f.close(); f = open(os.path.join(dst, 'mutu.csv'), 'w'); f.write('Metrik,Min,Maks,Rata\n'); [f.write('%s,%.6g,%.6g,%.6g\n' % ((k,) + mutu[k])) for k in sorted(mutu)]; f.close()
    if 'ElementQuality' in mutu and mutu['ElementQuality'][0] <= 0: raise ValueError('Ada elemen bermutu nol atau bervolume negatif')
    m.MeshMetric = MeshMetricType.ElementQuality
    if m.Nodes > MAKS_SIMPUL: raise ValueError('PENDING_RESOURCES: mesh %d simpul melebihi batas profil %s (%d). Pilih profil lebih tinggi bila komputer memadai.' % (m.Nodes, NP, MAKS_SIMPUL))

def add_analysis():
    a = Model.Analyses[0]; a.Name = SKENARIO + ' V3'; rows = [r for r in csv.reader(open(os.path.join(V3, 'thermal_inputs', P['arus'][os.environ.get('BT_ARUS', 'CURRENT_JK_BMS')])))]
    rows[0][0] = 'Time_s'; col = rows[0]; data = [[float(x) for x in r] for r in rows[1:]]
    if data[0][0] != 0 or any(r[0] <= l[0] for l, r in zip(data, data[1:])): raise ValueError('Waktu tidak sah')
    if any(len(r) != 15 or any(math.isnan(v) or math.isinf(v) for v in r) for r in data): raise ValueError('Kolom termal tidak sah')
    if any(abs(r[i + 2] - r[i + 9] * P['volume_sel_m3']) > 1e-8 for r in data for i in range(6)): raise ValueError('Periksa volume sel dan satuan q')
    end = data[-1][0]; st = a.AnalysisSettings; st.NumberOfSteps = 1; st.SetStepEndTime(1, Q(end, 's')); st.SetAutomaticTimeStepping(1, AutomaticTimeStepping.On); st.SetDefineBy(1, TimeStepDefineByType.Time)
    st.SetInitialTimeStep(1, Q(min(0.5, DT), 's')); st.SetMinimumTimeStep(1, Q(min(0.25, DT), 's')); st.SetMaximumTimeStep(1, Q(DT, 's')); st.SetStoreResultsAt(1, TimePointsOptions.EquallySpacedPoints); st.SetStoreResulsAtValue(1, NOUT)
    ic = [c for c in a.Children if 'InitialTemperature' in c.GetType().Name or c.Name == 'Initial Temperature'][0]; ic.InitialTemperatureValue = Q(P['T0_C'], 'C')
    for i, n in enumerate(CELLS):
        j = col.index('q_Cell%d_Wm3' % (i + 1)); h = a.AddInternalHeatGeneration(); h.Location = sel([B[n].Id]); h.Name = 'q_' + n
        h.Magnitude.Inputs[0].DiscreteValues = [Q(r[0], 's') for r in data]; h.Magnitude.Output.DiscreteValues = [Q(r[j], 'W m^-1 m^-1 m^-1') for r in data]
    def conv(name, nsname, h, tf):
        c = a.AddConvection(); c.Name = name; c.Location = [x for x in Model.NamedSelections.Children if x.Name == nsname][0]
        c.FilmCoefficient.Output.DiscreteValues = [Q(h, 'W m^-1 m^-1 C^-1')]; c.AmbientTemperature.Output.DiscreteValues = [Q(tf, 'C')]
    conv('Konveksi_luar', 'Ambient_Exposed_Surface', P['h_luar_W_m2K'], P['T_lingkungan_C'])
    if S['pendinginan'] == 'B': conv('Pendinginan_parametrik', 'Cooling_Interface', P['h_lhp_W_m2K'], P['T_fluida_C'])
    snip = a.Solution.AddCommandSnippet(); snip.Name = 'Rekap_termal'; snip.Input = open(os.path.join(V3, 'mechanical', 'post_summary_v3.inp')).read(); say('analisis %s: %d titik, akhir %.1f s' % (a.Name, len(data), end)); return a

def add_results(a):
    sol = a.Solution; R = {}; cid = [B[n].Id for n in CELLS]
    def one(key, obj, loc=None):
        obj.Name = key; R[key] = obj
        if loc: obj.Location = loc
    one('Temperatur_total', sol.AddTemperature()); one('Temperatur_sel', sol.AddTemperature(), sel(cid))
    for n in CELLS: one('Temperatur_' + n, sol.AddTemperature(), sel([B[n].Id]))
    one('Temperatur_evaporator', sol.AddTemperature(), sel([B[n].Id for n in CU])); one('Fluks_panas_total_sel', sol.AddTotalHeatFlux(), sel(cid))
    for ax, e in (('X', NormalOrientationType.XAxis), ('Y', NormalOrientationType.YAxis), ('Z', NormalOrientationType.ZAxis)): d = sol.AddDirectionalHeatFlux(); d.NormalOrientation = e; one('Fluks_panas_arah_' + ax, d, sel(cid))
    return R

def check_result(path):
    """Bandingkan rekap.csv dengan acuan Python V3 pada waktu yang sama."""
    ref = os.path.join(V3, *(P['acuan_ina226'] if SKENARIO == 'S01_A' and os.environ.get('BT_ARUS') == 'CURRENT_INA226' else P['acuan'][SKENARIO]).split('/'))
    if not os.path.isfile(ref): say('CEK HASIL dilewati: acuan tidak ada'); return
    f = open(ref); r = [x for x in csv.reader(f) if x]; f.close(); col = r[0]; r = [[float(v) for v in x] for x in r[1:]]; T0 = P['T0_C']
    hi = [col.index('Tmaks_Cell%d_C' % i) for i in range(1, 7)]; av = [col.index('Tavg_Cell%d_C' % i) for i in range(1, 7)]; ev = col.index('Tavg_evaporator_C')
    def at(t, js, f):
        k = 1
        while k < len(r) - 1 and r[k][0] < t: k += 1
        a, b = r[k - 1], r[k]; w = min(1.0, max(0.0, (t - a[0]) / (b[0] - a[0]))); return f([a[j] + w * (b[j] - a[j]) for j in js]) - T0
    f = open(path); d = [[float(v) for v in x[:8]] for x in csv.reader(f) if len(x) >= 8 and 'Time' not in x[0]]; f.close()
    if not d or len(d) % 7 or [int(x[1]) for x in d] != list(range(1, 8)) * (len(d) // 7): raise ValueError('rekap.csv tidak lengkap')
    ts = [x[0] for x in d[::7]]; mean = lambda v: sum(v) / len(v); cells = [x for x in d if x[1] < 7]; top = max(cells, key=lambda x: x[3]); ok = True
    if ts[-1] < r[-1][0] - 1: raise ValueError('hasil baru sampai %.1f s' % ts[-1])
    for n, x, y in (('kenaikan maksimum sel', top[3] - T0, max(at(t, hi, max) for t in ts)), ('kenaikan rata-rata sel, akhir', mean([c[2] for c in cells[-6:]]) - T0, at(ts[-1], av, mean)), ('kenaikan rata-rata evaporator, akhir', d[-1][2] - T0, at(ts[-1], [ev], mean))):
        ok = ok and abs(x - y) <= LIMIT; say('CEK HASIL %-37s ANSYS %.4f K | acuan %.4f K | beda %+.4f K (%+.1f%%)' % (n, x, y, x - y, 100.0 * (x / y - 1)))
    say('CEK HASIL sel terpanas: sel %d, %.2f C, %.0f s' % (int(top[1]), top[3], top[0])); say('CEK HASIL %s (batas %g K)' % ('LULUS' if ok else 'TIDAK LULUS', LIMIT))

def messages(): return [(str(m.Severity), str(m.DisplayString)[:300]) for m in ExtAPI.Application.Messages]

def catat_gagal(a, before):
    """Simpan pesan Mechanical dan akhir solve.out sebelum folder kerja solver dihapus."""
    try:
        for x in messages():
            if x not in before: say('MSG [%s] %s' % x)
    except Exception as e: say('Pesan Mechanical tidak terbaca: %s' % e)
    try:
        for f in ('solve.out', 'file0.err', 'file.err'):
            p = os.path.join(a.WorkingDir, f)
            if os.path.isfile(p): h = open(p); L = h.read().splitlines()[-60:]; h.close(); say('--- %s, akhir' % f); [say('  ' + x[:200]) for x in L if x.strip()]
    except Exception as e: say('solve.out tidak terbaca: %s' % e)

def main():
    lama = MODE == 'lanjut'
    if lama:
        for d in DataModel.GeoData.Assemblies:
            for p in d.Parts:
                for b in p.Bodies: B[b.Name.split('\\')[-1]] = b
        for t in Model.Geometry.GetChildren(DataModelObjectCategory.Body, True): T[t.Name.split('\\')[-1]] = t
        for n in T: ISI[n] = (int(T[n].Nodes), int(T[n].Elements))
        if Model.Mesh.Elements < 1 or not Model.Analyses[0].Name.endswith('V3'): raise ValueError('Proyek ini belum bermesh V3')
        for g in Model.Connections.Children:
            for c in g.Children:
                if not c.Suppressed: TCC_SET.append(float(str(c.ThermalConductanceValue).split(' ')[0]))
        a = Model.Analyses[0]; say('Melanjutkan proyek: %d simpul, %d elemen' % (Model.Mesh.Nodes, Model.Mesh.Elements))
    else: setup_model(); set_mesh(); a = add_analysis()
    if MODE == 'mesh': say('Mesh dan model siap, solve tidak diminta'); return
    sumber_daya(Model.Mesh.Nodes); cek = os.path.join(System.IO.Path.GetTempPath(), 'cek_%s.dat' % NAME); a.WriteInputFile(cek); check_deck(cek); os.remove(cek)
    before = messages(); res = dict((r.Name, r) for r in a.Solution.Children if hasattr(r, 'ExportToTextFile')) if lama and len(a.Solution.Children) > 5 else add_results(a); t = time.time(); a.Solution.Solve(True); say('SOLVE %s status %s | %.0f s' % (SKENARIO, a.Solution.Status, time.time() - t))
    if 'Done' not in str(a.Solution.Status) and 'Solved' not in str(a.Solution.Status): catat_gagal(a, before); raise RuntimeError('Gagal solve')
    dst = os.path.join(V3, 'results', SKENARIO, 'ANSYS', NAME)
    if not os.path.isdir(dst): os.makedirs(dst)
    rekap = os.path.join(a.WorkingDir, 'rekap.csv')
    if not os.path.isfile(rekap): raise ValueError('Keluaran POST1 tidak ada')
    shutil.copyfile(rekap, os.path.join(dst, 'rekap.csv'))
    for key, r in res.items(): r.ExportToTextFile(os.path.join(dst, key + '.txt'))
    for r in a.Solution.Children:
        if hasattr(r, 'Maximum'): say('  %s maks %s min %s' % (r.Name, r.Maximum, r.Minimum))
    try: check_result(rekap)
    except Exception as e: say('CEK HASIL tidak dapat dihitung: %s' % e)
    errors = []
    for m in messages():
        old = m in before
        if old: before.remove(m)
        say('MSG [%s]%s %s' % (m[0], ' (sebelum solve)' if old else '', m[1]))
        if 'Error' in m[0] and not old: errors.append(m[0])
    if errors: raise RuntimeError('Mechanical melaporkan %d galat' % len(errors))
try:
    main(); say('DONE')
except:
    say(traceback.format_exc()); say('FAILED')
LOG.close()

# encoding: utf-8
# Dijalankan di dalam ANSYS Mechanical (IronPython) oleh build_project_v2.wbjn. V2, MODE, SKENARIO, NAME diisi di sana.
# Panggilan API sama dengan mechanical_setup.py V1 yang sudah menyelesaikan S01_A di 2024 R1. Panggilan yang baru pada V2
# (pembagian tebal pelat, luas muka) dibungkus try dan hanya memberi peringatan bila gagal. Namanya dicocokkan ke
# ansys-mechanical-stubs 0.1.5 untuk v241.
import os, json, time, traceback, csv, System, shutil, math
LOG = open(os.path.join(V2, 'logs', 'mechanical_%s.log' % NAME), 'w')
def say(s):
    LOG.write('%s %s\n' % (time.strftime('%H:%M:%S'), s)); LOG.flush()
P = json.load(open(os.path.join(V2, 'materials', 'material_parameters_v2.json'))); S = P['skenario'][SKENARIO]
SIZE = float(os.environ.get('BT_SIZE', '6')); DT = float(os.environ.get('BT_DT', '5')); NOUT = int(os.environ.get('BT_NOUT', '50')); LAPIS = int(os.environ.get('BT_LAPIS', '2')); LIMIT = float(os.environ.get('BT_LIMIT_K', '0.02')); MAKS_SIMPUL = int(os.environ.get('BT_MAKS_SIMPUL', '400000'))
TAB = json.load(open(os.path.join(V2, 'geometry', 'simplified', 'BODY_TABLE_V2.json')))['benda']; KON = json.load(open(os.path.join(V2, 'geometry', 'simplified', 'CONTACT_TABLE_V2.json')))['kontak']
MAT = dict((t['nama'], t['material']) for t in TAB); CELLS = ['Battery_Cell_%02d' % i for i in range(1, 7)]; CU = [n for n in sorted(MAT) if n.startswith('Cu_')]; MATI = [n for n in MAT if n.startswith('Air_Evap')] if S['pendinginan'] == 'B' else []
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
    if set(B) != set(MAT) or set(T) != set(MAT): raise ValueError('Benda tidak sama dengan BODY_TABLE_V2: kurang %s, lebih %s' % (sorted(set(MAT) - set(B)), sorted(set(B) - set(MAT))))
    for n in T: T[n].Material = MAT[n]
    for n in MATI: T[n].Suppressed = True
    for n in B:
        for f in B[n].Faces: MUKA.setdefault(f.Id, set()).add(n)
    say('%d benda, material terpasang, %d benda dimatikan' % (len(B), len(MATI)))
    for n in CELLS: ns(n, [B[n].Id])
    ns('Evaporator_01', [B[n].Id for n in CU])
    ns('Battery_Terminals', [f.Id for n in CELLS for f in B[n].Faces if near(f.Centroid[1], P['tinggi_sel_m'])])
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
    """Setiap pasangan pada CONTACT_TABLE_V2 harus punya kontak. Pasangan lain dimatikan. TCC diisi manual."""
    acu = dict((tuple(sorted((k['a'], k['b']))), k['tcc_W_m2K']) for k in KON if k['a'] not in MATI and k['b'] not in MATI); ada = {}
    for g in Model.Connections.Children:
        for c in g.Children:
            try: a = set(n for i in c.SourceLocation.Ids for n in MUKA[i]); b = set(n for i in c.TargetLocation.Ids for n in MUKA[i])
            except: continue
            p = [k for k in acu if (k[0] in a and k[1] in b) or (k[0] in b and k[1] in a)]
            if len(p) != 1: c.Suppressed = True; say('kontak %s dimatikan: %s - %s' % (c.Name, sorted(a), sorted(b))); continue
            v = acu[p[0]]; c.ContactType = ContactType.Bonded; c.AutomaticThermalConductance = False; c.ThermalConductanceValue = Q(v, 'W m^-1 m^-1 C^-1'); TCC_SET.append(float(v)); ada[p[0]] = ada.get(p[0], 0) + 1
            say('kontak %s | %s - %s | %g' % (c.Name, p[0][0], p[0][1], v))
    kurang = [k for k in acu if k not in ada]
    if kurang: raise ValueError('Kontak belum terdeteksi: %s. Tambahkan manual sesuai audit/kontak_v2.csv.' % kurang)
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

def set_mesh():
    m = Model.Mesh; m.ElementOrder = ElementOrder.Linear; m.ElementSize = Q(SIZE * 1e-3, 'm')
    aktif = [n for n in B if n not in MATI]; a = m.AddAutomaticMethod(); a.Location = sel([B[n].Id for n in aktif]); a.Method = MethodType.MultiZone
    if LAPIS > 1:
        z = None
        try:
            tipis = {}
            for n in aktif:
                if n.startswith('Cu_') and not n.startswith('Cu_Wick'):
                    for e in B[n].Edges:
                        if near(e.Length, P['tebal_m']): tipis[e.Id] = 1
            if not tipis: raise ValueError('rusuk setebal pelat tidak ditemukan')
            z = m.AddSizing(); z.Location = sel(list(tipis)); z.Type = SizingType.NumberOfDivisions; z.NumberOfDivisions = LAPIS; say('pembagian tebal pelat: %d rusuk x %d lapis' % (len(tipis), LAPIS))
        except Exception as e:
            say('PERINGATAN: pembagian tebal pelat tidak dipasang (%s)' % e)
            if z is not None: z.Delete()
    def buat(cara):
        t = time.time(); m.GenerateMesh(); m.MeshMetric = MeshMetricType.ElementQuality
        say('MESH %s %g mm | node %d | elemen %d | mutu min %s rata %s | %.0f s' % (cara, SIZE, m.Nodes, m.Elements, m.Minimum, m.Average, time.time() - t))
        ISI.clear()
        for n in aktif: ISI[n] = (int(T[n].Nodes), int(T[n].Elements))
        kosong = [n for n in aktif if ISI[n][1] == 0]
        if kosong: say('Benda tanpa elemen: %s' % kosong)
        return kosong if m.Elements > 0 else list(aktif)
    kosong = list(aktif)
    try: kosong = buat('MultiZone')
    except Exception as e: say('MultiZone gagal: %s' % e)
    if kosong:
        # Orde tetap linear: tetrahedral kuadratik menghasilkan 735 ribu simpul pada 6 mm dan menghabiskan memori.
        say('PERINGATAN: MultiZone tidak menutup %d benda. Benda itu memakai Automatic linear, sisanya tetap MultiZone.' % len(kosong))
        baik = [n for n in aktif if n not in kosong]
        if baik: a.Location = sel([B[n].Id for n in baik]); c = m.AddAutomaticMethod(); c.Location = sel([B[n].Id for n in kosong]); c.Method = MethodType.Automatic
        else: a.Method = MethodType.Automatic
        if buat('campuran' if baik else 'Automatic'): raise ValueError('Mesh gagal: masih ada benda tanpa elemen')
    if m.Nodes > MAKS_SIMPUL: raise ValueError('Mesh %d simpul melebihi batas %d. Solve dibatalkan supaya memori tidak habis.' % (m.Nodes, MAKS_SIMPUL))

def add_analysis():
    a = Model.Analyses[0]; a.Name = SKENARIO + ' V2'; rows = [r for r in csv.reader(open(os.path.join(V2, 'thermal_inputs', S['masukan'])))]
    rows[0][0] = 'Time_s'; col = rows[0]; data = [[float(x) for x in r] for r in rows[1:]]
    if data[0][0] != 0 or any(r[0] <= l[0] for l, r in zip(data, data[1:])): raise ValueError('Waktu tidak sah')
    if any(len(r) != 15 or any(math.isnan(v) or math.isinf(v) for v in r) for r in data): raise ValueError('Kolom termal tidak sah')
    if any(abs(r[i + 2] - r[i + 9] * P['volume_sel_m3']) > 1e-8 for r in data for i in range(6)): raise ValueError('Periksa volume sel dan satuan q')
    end = data[-1][0]; st = a.AnalysisSettings; st.NumberOfSteps = 1; st.SetStepEndTime(1, Q(end, 's')); st.SetAutomaticTimeStepping(1, AutomaticTimeStepping.On); st.SetDefineBy(1, TimeStepDefineByType.Time)
    st.SetInitialTimeStep(1, Q(DT, 's')); st.SetMinimumTimeStep(1, Q(min(1.0, DT), 's')); st.SetMaximumTimeStep(1, Q(DT, 's')); st.SetStoreResultsAt(1, TimePointsOptions.EquallySpacedPoints); st.SetStoreResulsAtValue(1, NOUT)
    ic = [c for c in a.Children if 'InitialTemperature' in c.GetType().Name or c.Name == 'Initial Temperature'][0]; ic.InitialTemperatureValue = Q(P['T0_C'], 'C')
    for i, n in enumerate(CELLS):
        j = col.index('q_Cell%d_Wm3' % (i + 1)); h = a.AddInternalHeatGeneration(); h.Location = sel([B[n].Id]); h.Name = 'q_' + n
        h.Magnitude.Inputs[0].DiscreteValues = [Q(r[0], 's') for r in data]; h.Magnitude.Output.DiscreteValues = [Q(r[j], 'W m^-1 m^-1 m^-1') for r in data]
    def conv(name, nsname, h, tf):
        c = a.AddConvection(); c.Name = name; c.Location = [x for x in Model.NamedSelections.Children if x.Name == nsname][0]
        c.FilmCoefficient.Output.DiscreteValues = [Q(h, 'W m^-1 m^-1 C^-1')]; c.AmbientTemperature.Output.DiscreteValues = [Q(tf, 'C')]
    conv('Konveksi_luar', 'Ambient_Exposed_Surface', P['h_luar_W_m2K'], P['T_lingkungan_C'])
    if S['pendinginan'] == 'B': conv('Pendinginan_parametrik', 'Cooling_Interface', P['h_lhp_W_m2K'], P['T_fluida_C'])
    snip = a.Solution.AddCommandSnippet(); snip.Name = 'Rekap_termal'; snip.Input = open(os.path.join(V2, 'mechanical', 'post_summary_v2.inp')).read(); say('analisis %s: %d titik, akhir %.1f s' % (a.Name, len(data), end)); return a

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
    """Bandingkan rekap.csv dengan acuan Python V2 pada waktu yang sama."""
    ref = os.path.join(V2, *P['acuan'][SKENARIO].split('/'))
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
    setup_model(); set_mesh(); a = add_analysis()
    if 'solve' not in MODE.split(','): say('Model siap, solve tidak diminta'); return
    cek = os.path.join(System.IO.Path.GetTempPath(), 'cek_%s.dat' % NAME); a.WriteInputFile(cek); check_deck(cek); os.remove(cek)
    before = messages(); res = add_results(a); t = time.time(); a.Solution.Solve(True); say('SOLVE %s status %s | %.0f s' % (SKENARIO, a.Solution.Status, time.time() - t))
    if 'Done' not in str(a.Solution.Status) and 'Solved' not in str(a.Solution.Status): catat_gagal(a, before); raise RuntimeError('Gagal solve')
    dst = os.path.join(V2, 'results', SKENARIO, 'ANSYS', NAME)
    if not os.path.isdir(dst): os.makedirs(dst)
    rekap = os.path.join(a.WorkingDir, 'rekap.csv')
    if not os.path.isfile(rekap): raise ValueError('Keluaran POST1 tidak ada')
    shutil.copyfile(rekap, os.path.join(dst, 'rekap.csv'))
    for key, r in res.items(): r.ExportToTextFile(os.path.join(dst, key + '.txt'))
    f = open(os.path.join(dst, 'mesh_per_benda.csv'), 'w'); f.write('Benda,Material,Simpul,Elemen\n'); [f.write('%s,%s,%d,%d\n' % (n, MAT[n], ISI[n][0], ISI[n][1])) for n in sorted(ISI)]; f.close()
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

# encoding: utf-8
# Dijalankan di dalam ANSYS Mechanical (IronPython). ROOT, MODE, SIZE, GROUP, NAME
# diisi oleh build_project.wbjn. MODE: input | solve | images (dipisah koma).
import os, json, time, traceback, csv, System, shutil, math
LOG = open(os.path.join(ROOT, '17_Test_Logs', 'mechanical_%s_%s.log' % (NAME, GROUP)), 'w')
def say(s):
    LOG.write('%s %s\n' % (time.strftime('%H:%M:%S'), s)); LOG.flush()
modes = MODE.split(',')
DT = float(os.environ.get('BT_DT', '1')); NOUT = int(os.environ.get('BT_NOUT', '40'))
P = json.load(open(os.path.join(ROOT, '02_Material_Properties', 'material_parameters.json')))
SC = json.load(open(os.path.join(ROOT, '07_ANSYS_Mechanical', 'scenarios.json')))[GROUP]
only = os.environ.get('BT_ONLY', '')
if only: SC = [s for s in SC if s['id'] in only.split('+')]
CELLS = ['Battery_Cell_%02d' % i for i in range(1, 7)]
WALLS = ['Evaporator_Wall_Lower', 'Evaporator_Wall_Upper', 'Evaporator_Floor', 'Evaporator_Top']
B, T = {}, {}
# Kontak udara-lantai. 100.000 W/m2K membuat fluks di tepi dasar sel bergantung ukuran mesh, sehingga
# suhu sel terlalu rendah pada mesh 6 mm. Nilai sama dengan kontak sel-lantai menghilangkan artefak itu;
# pengaruhnya pada solusi FVM 0,02-0,04%. Lihat 13_Validation/LAPORAN_VERIFIKASI_NUMERIK.md.
TCC_AIR = float(os.environ.get('BT_TCC_AIR_FLOOR', P.get('tcc_air_floor_W_m2K', P['tcc_cell_floor_W_m2K'])))
TCC_SET = []

def sel(ids):
    s = ExtAPI.SelectionManager.CreateSelectionInfo(SelectionTypeEnum.GeometryEntities)
    s.Ids = [int(i) for i in ids]; return s
def ns(name, ids):
    if not ids: raise ValueError('Seleksi kosong ' + name)
    n = Model.AddNamedSelection(); n.Location = sel(ids); n.Name = name
    say('NS %s: %d entitas' % (name, len(ids))); return n
def near(a, b): return abs(a - b) < 2e-5
def Q(v, u): return Quantity('%.10g [%s]' % (v, u))

def collect():
    for a in DataModel.GeoData.Assemblies:
        for p in a.Parts:
            for b in p.Bodies: B[b.Name.split('\\')[-1]] = b
    for t in Model.Geometry.GetChildren(DataModelObjectCategory.Body, True): T[t.Name.split('\\')[-1]] = t

def setup_model():
    ExtAPI.Application.ActiveUnitSystem = MechanicalUnitSystem.StandardMKS
    collect()
    if not set(CELLS+WALLS).issubset(B) or len(B)!=22:
        raise ValueError('Geometri bukan model termal V2 dengan 22 benda')
    for n in T:
        if n in CELLS: m = 'LFP_Cell_Effective'
        elif n in WALLS: m = 'Copper_Evaporator'
        elif n.startswith('Jacket'): m = 'Air_Gap_Jacket'
        elif n.startswith('Air_Above') or n == 'Air_Chamber_Upper': m = 'Air_Gap_Top'
        else: m = 'Air_Gap_Chamber'
        T[n].Material = m
    if GROUP == 'B':
        for n in T:
            if n.startswith('Jacket'): T[n].Suppressed = True
    for n in CELLS: ns(n, [B[n].Id])
    ns('Evaporator_01', [B[n].Id for n in WALLS])
    ns('Intercell_Air_Gap', [B['Air_Chamber_Lower'].Id])
    ns('Battery_Terminals', [f.Id for n in CELLS for f in B[n].Faces if near(f.Centroid[1], 0.146)])
    ns('Thermal_Contact_Surface', [f.Id for n in CELLS for f in B[n].Faces if near(f.Centroid[1], 0.0)])
    ext = [f.Id for n in WALLS for f in B[n].Faces
           if near(abs(f.Centroid[0]), 0.172) or near(abs(f.Centroid[2]), 0.1045) or near(f.Centroid[1], 0.196)]
    ns('Ambient_Exposed_Surface', ext)
    jac = set(f.Id for n in B if n.startswith('Jacket') for f in B[n].Faces)
    ns('Cooling_Interface', [f.Id for n in WALLS[:2] for f in B[n].Faces if f.Id in jac])
    k = 0
    feet = 0
    airs = 0
    for g in Model.Connections.Children:
        for c in g.Children:
            try:
                ids = set(list(c.SourceLocation.Ids) + list(c.TargetLocation.Ids))
            except: continue
            if GROUP == 'B' and any(f.Id in ids for n in B if n.startswith('Jacket') for f in B[n].Faces):
                c.Suppressed = True
                continue
            cell = any(f.Id in ids for n in CELLS for f in B[n].Faces if near(f.Centroid[1],0.0))
            if cell: feet += 1
            air = not cell and any(f.Id in ids for f in B['Air_Chamber_Lower'].Faces if near(f.Centroid[1],0.0))
            if air: airs += 1
            v = P['tcc_cell_floor_W_m2K'] if cell else TCC_AIR if air else P['tcc_bonded_W_m2K']
            c.ContactType = ContactType.Bonded
            c.AutomaticThermalConductance = False
            c.ThermalConductanceValue = Q(v, 'W m^-1 m^-1 C^-1'); TCC_SET.append(float(v))
            k += 1; say('kontak %s | sel-lantai=%s | udara-lantai=%s | %s' % (c.Name, cell, air, c.ThermalConductanceValue))
    say('jumlah kontak %d' % k)
    if feet != 6: raise ValueError('Kontak dasar sel harus enam')
    if airs != 1: raise ValueError('Kontak udara-lantai harus satu, ditemukan %d' % airs)

def check_deck(path):
    """Pastikan nilai kontak manual benar-benar tertulis pada input solver, bukan nilai otomatis."""
    vals = []
    f = open(path)
    try:
        for line in f:
            if line.startswith('rmod,cid,14,'):
                t = line.split(',')[3].split('!')[0].strip()
                try: vals.append(float(t))
                except ValueError: raise ValueError('Kontak masih memakai konduktansi otomatis (%s). Solve dibatalkan.' % t)
    finally:
        f.close()
    if not vals:
        say('PERINGATAN: baris TCC tidak ditemukan pada input solver. Periksa kontak secara manual.'); return
    a, b = sorted(vals), sorted(TCC_SET)
    if len(a) != len(b) or any(abs(x - y) > 1e-4 * y for x, y in zip(a, b)):
        raise ValueError('TCC pada input solver %s tidak sama dengan yang diminta %s' % (a, b))
    say('CEK KONTAK LULUS: %d nilai manual tertulis pada input solver' % len(a))

def check_result(path, sid):
    """Bandingkan rekap.csv dengan acuan FEM Python pada waktu yang sama. Tanpa numpy, jadi komputer lab tidak perlu Python."""
    ref = os.path.join(ROOT, '11_Simulation_Results', 'Python_FEM_mesh_ANSYS', sid + '_udara_lantai_250.csv')
    if not os.path.isfile(ref) or TCC_AIR != 250:
        say('CEK HASIL dilewati: tidak ada acuan untuk pengaturan ini'); return
    lim = float(os.environ.get('BT_LIMIT', '2'))
    f = open(ref); r = [x for x in csv.reader(f) if x]; f.close()
    col = r[0]; r = [[float(v) for v in x] for x in r[1:]]; T0 = 20.71
    hi = [col.index('Tmaks_Cell%d_C' % i) for i in range(1, 7)]; av = [col.index('Tavg_Cell%d_C' % i) for i in range(1, 7)]; ev = col.index('Tavg_evaporator_C')
    def at(t, js, f):
        k = 1
        while k < len(r) - 1 and r[k][0] < t: k += 1
        a, b = r[k - 1], r[k]; w = min(1.0, max(0.0, (t - a[0]) / (b[0] - a[0])))
        return f([a[j] + w * (b[j] - a[j]) for j in js]) - T0
    f = open(path); d = [[float(v) for v in x[:8]] for x in csv.reader(f) if len(x) >= 8 and 'Time' not in x[0]]; f.close()
    if not d or len(d) % 7 or [int(x[1]) for x in d] != list(range(1, 8)) * (len(d) // 7): raise ValueError('rekap.csv tidak lengkap')
    ts = [x[0] for x in d[::7]]; mean = lambda v: sum(v) / len(v)
    if ts[-1] < r[-1][0] - 1: raise ValueError('hasil baru sampai %.1f s' % ts[-1])
    cells = [x for x in d if x[1] < 7]; top = max(cells, key=lambda x: x[3]); ok = True
    for n, x, y in (('kenaikan maksimum sel', top[3] - T0, max(at(t, hi, max) for t in ts)),
                    ('kenaikan rata-rata sel, akhir', mean([c[2] for c in cells[-6:]]) - T0, at(ts[-1], av, mean)),
                    ('kenaikan rata-rata evaporator, akhir', d[-1][2] - T0, at(ts[-1], [ev], mean))):
        e = 100.0 * (x / y - 1); ok = ok and abs(e) <= lim
        say('CEK HASIL %-37s ANSYS %.4f K | acuan %.4f K | beda %+.1f%%' % (n, x, y, e))
    say('CEK HASIL sel terpanas: sel %d, %.2f C, %.0f s' % (int(top[1]), top[3], top[0]))
    say('CEK HASIL %s (batas %g%%)' % ('LULUS' if ok else 'TIDAK LULUS', lim))

def messages():
    return [(str(m.Severity), str(m.DisplayString)[:300]) for m in ExtAPI.Application.Messages]

def set_mesh(size):
    m = Model.Mesh
    m.ElementOrder = ElementOrder.Linear
    m.ElementSize = Q(size * 1e-3, 'm')
    if not [c for c in m.Children if 'Method' in c.GetType().Name]:
        a = m.AddAutomaticMethod()
        a.Location = sel([B[n].Id for n in B if not (GROUP == 'B' and n.startswith('Jacket'))])
        a.Method = MethodType.MultiZone
    t = time.time(); m.GenerateMesh()
    m.MeshMetric = MeshMetricType.ElementQuality
    say('MESH ukuran %g mm | node %d | elemen %d | mutu min %s rata %s | %.1f s' % (
        size, m.Nodes, m.Elements, m.Minimum, m.Average, time.time() - t))

def add_analysis(s):
    a = Model.AddTransientThermalAnalysis() if s['_new'] else Model.Analyses[0]
    a.Name = s['id'] + ' (' + s['jenis'] + ')'
    rows = [r for r in csv.reader(open(os.path.join(ROOT, '05_Thermal_Inputs', *s['input'].split('/'))))]
    col = rows[0]; data = [[float(x) for x in r] for r in rows[1:]]
    if not data or data[0][0] != 0 or any(r[0] <= l[0] for l,r in zip(data,data[1:])):
        raise ValueError('Waktu tidak sah')
    if any(len(r)!=15 or any(math.isnan(v) or math.isinf(v) for v in r) for r in data):
        raise ValueError('Kolom termal tidak sah')
    if any(abs(r[i+2]-r[i+9]*0.00020878)>1e-8 for r in data for i in range(6)):
        raise ValueError('Periksa volume badan sel dan satuan q')
    end = data[-1][0]
    st = a.AnalysisSettings
    st.NumberOfSteps = 1
    st.SetStepEndTime(1, Q(end, 's'))
    st.SetAutomaticTimeStepping(1, AutomaticTimeStepping.On)
    st.SetDefineBy(1, TimeStepDefineByType.Time)
    st.SetInitialTimeStep(1, Q(DT, 's')); st.SetMinimumTimeStep(1, Q(min(0.1, DT), 's')); st.SetMaximumTimeStep(1, Q(DT, 's'))
    st.SetStoreResultsAt(1, TimePointsOptions.EquallySpacedPoints); st.SetStoreResulsAtValue(1, NOUT)
    ic = [c for c in a.Children if 'InitialTemperature' in c.GetType().Name or c.Name == 'Initial Temperature'][0]
    ic.InitialTemperatureValue = Q(s['T0'], 'C')
    for i, n in enumerate(CELLS):
        j = col.index('q_Cell%d_Wm3' % (i + 1))
        h = a.AddInternalHeatGeneration(); h.Location = sel([B[n].Id]); h.Name = 'q_' + n
        h.Magnitude.Inputs[0].DiscreteValues = [Q(r[0], 's') for r in data]
        h.Magnitude.Output.DiscreteValues = [Q(r[j], 'W m^-1 m^-1 m^-1') for r in data]
    def conv(name, nsname, h, tf):
        c = a.AddConvection(); c.Name = name
        c.Location = [x for x in Model.NamedSelections.Children if x.Name == nsname][0]
        c.FilmCoefficient.Output.DiscreteValues = [Q(h, 'W m^-1 m^-1 C^-1')]
        c.AmbientTemperature.Output.DiscreteValues = [Q(tf, 'C')]
    conv('Konveksi_luar', 'Ambient_Exposed_Surface', P['h_external_W_m2K'], s['Tamb'])
    if GROUP == 'B': conv('Pendinginan_parametrik', 'Cooling_Interface', P['h_lhp_W_m2K'], s.get('Tfluid', P['T_fluid_C']))
    snip = a.Solution.AddCommandSnippet(); snip.Name = 'Rekap_termal'
    snip.Input = open(os.path.join(ROOT, '07_ANSYS_Mechanical', 'post_summary.inp')).read()
    say('analisis %s: %d titik, akhir %.1f s' % (a.Name, len(data), end))
    return a

def add_results(a):
    sol = a.Solution; R = {}
    def one(key, obj, loc=None):
        obj.Name = key
        if loc: obj.Location = loc
        R[key] = obj
    one('Temperatur_total', sol.AddTemperature())
    one('Temperatur_sel', sol.AddTemperature(), sel([B[n].Id for n in CELLS]))
    for n in CELLS: one('Temperatur_' + n, sol.AddTemperature(), sel([B[n].Id]))
    one('Temperatur_evaporator', sol.AddTemperature(), sel([B[n].Id for n in WALLS]))
    one('Fluks_panas_total_sel', sol.AddTotalHeatFlux(), sel([B[n].Id for n in CELLS]))
    for ax, e in (('X', NormalOrientationType.XAxis), ('Y', NormalOrientationType.YAxis), ('Z', NormalOrientationType.ZAxis)):
        d = sol.AddDirectionalHeatFlux(); d.NormalOrientation = e
        one('Fluks_panas_arah_' + ax, d, sel([B[n].Id for n in CELLS]))
    return R

def main():
    if not SC: raise ValueError('Tidak ada profil untuk grup ' + GROUP)
    setup_model(); before = []
    if 'input' in modes:
        s = SC[0]; s['_new'] = False; a = None
        for z in [float(x) for x in os.environ.get('BT_SIZES', str(SIZE)).split('+')]:
            set_mesh(z)
            if a is None: a = add_analysis(s)
            f = os.path.join(os.environ['BT_WORK'], 'ds_%s_%g.dat' % (s['id'], z))
            a.WriteInputFile(f); say('INPUT %s' % f)
    if 'solve' in modes:
        set_mesh(float(SIZE))
        for i, s in enumerate(SC):
            s['_new'] = i > 0; a = add_analysis(s)
            cek = os.path.join(System.IO.Path.GetTempPath(), 'cek_%s_%s.dat' % (NAME, s['id']))
            a.WriteInputFile(cek); check_deck(cek); os.remove(cek)
            # Penulisan berkas input dapat meninggalkan pesan galat kosong. Pesan sebelum solve dicatat, tidak menggagalkan.
            before[:] = messages()
            res = add_results(a)
            t = time.time(); a.Solution.Solve(True)
            say('SOLVE %s status %s | %.0f s | folder %s' % (s['id'], a.Solution.Status, time.time() - t, a.WorkingDir))
            if 'Done' not in str(a.Solution.Status) and 'Solved' not in str(a.Solution.Status):
                raise RuntimeError('Gagal solve ' + s['id'])
            dst = os.path.join(ROOT,'11_Simulation_Results','Mechanical',NAME,s['id'])
            if not os.path.isdir(dst): os.makedirs(dst)
            rekap = os.path.join(a.WorkingDir,'rekap.csv')
            if not os.path.isfile(rekap): raise ValueError('Keluaran POST1 tidak ada')
            shutil.copyfile(rekap, os.path.join(dst,'rekap.csv'))
            for key, r in res.items():
                r.ExportToTextFile(os.path.join(dst,key+'.txt'))
            for m in a.Solution.GetMessages() if hasattr(a.Solution, 'GetMessages') else []: say('  pesan ' + str(m))
            for r in a.Solution.Children:
                if hasattr(r, 'Maximum'): say('  %s maks %s min %s' % (r.Name, r.Maximum, r.Minimum))
            try: check_result(rekap, s['id'])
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

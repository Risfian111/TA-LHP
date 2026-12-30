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
            c.ContactType = ContactType.Bonded
            c.AutomaticThermalConductance = False
            c.ThermalConductanceValue = Q(P['tcc_cell_floor_W_m2K'] if cell else P['tcc_bonded_W_m2K'], 'W m^-1 m^-1 C^-1')
            k += 1; say('kontak %s | sel-lantai=%s | %s' % (c.Name, cell, c.ThermalConductanceValue))
    say('jumlah kontak %d' % k)
    if feet != 6: raise ValueError('Kontak dasar sel harus enam')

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
    setup_model()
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
            s['_new'] = i > 0; a = add_analysis(s); res = add_results(a)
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
    errors = []
    for m in ExtAPI.Application.Messages:
        say('MSG [%s] %s' % (m.Severity, str(m.DisplayString)[:300]))
        if 'Error' in str(m.Severity): errors.append(str(m.Severity))
    if errors: raise RuntimeError('Mechanical melaporkan %d galat' % len(errors))
try:
    main(); say('DONE')
except:
    say(traceback.format_exc()); say('FAILED')
LOG.close()

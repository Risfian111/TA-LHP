# Workbench dan Mechanical tiruan di atas IronPython 2.7. Menjalankan build_project_v2.wbjn dan mechanical_setup_v2.py yang asli, tanpa ANSYS.
# UJI_GEO = keluaran geo_tiruan.py, UJI_REKAP = rekap.csv yang dikembalikan "solver", UJI_MODE = jenis gangguan yang ditirukan.
import sys, os, json, time, shutil
UJI = os.environ.get('UJI_MODE', ''); G = json.load(open(os.environ['UJI_GEO'])); TMP = os.environ['UJI_T']; JEJAK = open(os.path.join(TMP, 'jejak.txt'), 'a')
def jejak(s): JEJAK.write(s + '\n'); JEJAK.flush()
class Fake(object):
    def __init__(self, **k): self.__dict__.update(k)
    def __getattr__(self, n):
        if n.startswith('__'): raise AttributeError(n)
        v = Fake(); self.__dict__[n] = v; return v
    def __call__(self, *a, **k): return Fake()
    def __getitem__(self, i): return self.__dict__.setdefault('_i', {}).setdefault(i, Fake())
class Enum(object):
    def __init__(self, n, ada): self.n, self.ada = n, ada
    def __getattr__(self, x):
        if x not in self.ada: raise AttributeError('%s.%s tidak ada di v241' % (self.n, x))
        return self.n + '.' + x
class Muka(object):
    def __init__(self, f):
        self.Id = f[0]; self.Centroid = f[1:4]
        if UJI != 'luas': self.Area = f[4]
class Rusuk(object):
    def __init__(self, e): self.Id, self.Length = e
def mechanical(perintah):
    B = {}; T = {}
    for i, b in enumerate(sorted(G['benda'])): g = G['benda'][b]; B[b] = Fake(Name='KOTAK\\' + b, Id=1000 + i, Faces=[Muka(f) for f in g['muka']], Edges=[Rusuk(e) for e in g['rusuk']]); T[b] = Fake(Name='KOTAK\\' + b, Suppressed=False, Nodes=0, Elements=0)
    kon = [Fake(Name=n, Suppressed=False, AutomaticThermalConductance=True, SourceLocation=Fake(Ids=ia), TargetLocation=Fake(Ids=ib)) for n, a, ia, b, ib in G['kontak']]
    if UJI == 'kontak_hilang': kon.pop(3)
    if UJI == 'kontak_lebih': kon.append(Fake(Name='Contact Region 99', Suppressed=False, AutomaticThermalConductance=True, SourceLocation=Fake(Ids=[B['Battery_Cell_01'].Faces[0].Id]), TargetLocation=Fake(Ids=[B['Cu_Lid'].Faces[0].Id])))
    seleksi, pesan, wd, panas, konv, ukur, dt = [], [], os.path.join(TMP, 'wd_%d' % os.getpid()), [], [], [], {}
    if not os.path.isdir(wd): os.makedirs(wd)
    def tambah(): s = Fake(); seleksi.append(s); return s
    def pilih(jenis): s = Fake(Ids=None); return s
    def tulis(p):
        f = open(p, 'w')
        for c in kon:
            if not c.Suppressed: f.write('rmod,cid,14,%s   ! TCC\n' % ('_maxkxx/_ASMDIAG' if c.AutomaticThermalConductance or UJI == 'otomatis' else c.ThermalConductanceValue.split(' ')[0] + '.'))
        f.close(); pesan.extend(Fake(Severity='Error', DisplayString='') for _ in range(3))
    def buat_mesh():
        for n in T: mt = [c.Method for c in metode if B[n].Id in c.Location.Ids]; assert len(mt) == 1 or T[n].Suppressed, (n, mt); k = not T[n].Suppressed and not (UJI == 'multizone' and mt[0].endswith('MultiZone') and n[:3] in ('Cu_', 'Air')) and not (UJI == 'multizone_total' and mt[0].endswith('MultiZone')); T[n].Nodes, T[n].Elements = (50000 if UJI == 'mesh_besar' else 500, 300) if k else (0, 0)
        mesh.Nodes, mesh.Elements = sum(t.Nodes for t in T.values()), sum(t.Elements for t in T.values()); jejak('mesh %s %s %s lapis=%s' % (mesh.ElementSize, [(str(c.Method), len(c.Location.Ids)) for c in metode], mesh.ElementOrder, [(z.NumberOfDivisions, len(z.Location.Ids)) for z in ukur if not z.__dict__.get('hapus')]))
    def solve(tunggu):
        q = panas; jejak('solve langkah=%s panas=%d titik=%d konveksi=%s aktif=%d kontak=%s' % (dt['maks'], len(q), len(q[0].Magnitude.Output.DiscreteValues), [(c.Name, len(c.Location.Location.Ids)) for c in konv], sum(not t.Suppressed for t in T.values()), sorted(set((c.ThermalConductanceValue, sum(1 for d in kon if not d.Suppressed and d.ThermalConductanceValue == c.ThermalConductanceValue)) for c in kon if not c.Suppressed))))
        assert len(q) == 6 and len(q[0].Magnitude.Output.DiscreteValues) == len(q[0].Magnitude.Inputs[0].DiscreteValues) == 1242 and q[0].Magnitude.Output.DiscreteValues[600].endswith(' [W m^-1 m^-1 m^-1]')
        if UJI == 'solve_gagal': open(os.path.join(wd, 'solve.out'), 'w').write('*** ERROR *** memori tidak cukup\n'); pesan.append(Fake(Severity='Error', DisplayString='solver berhenti')); return
        L = open(os.environ['UJI_REKAP']).read().splitlines(); L = L[:len(L) // 14 * 7 + 1] if UJI == 'putus' else L; f = open(os.path.join(wd, 'rekap.csv'), 'w')
        for i, l in enumerate(L):
            if UJI == 'hasil_salah' and i: p = l.split(','); p[2:5] = ['%15.8E' % (20.71 + 1.3 * (float(v) - 20.71)) for v in p[2:5]]; l = ','.join(p)
            f.write(l + '\n')
        f.close()
    def hasil(*a): return Fake(Location=None, Maximum='21.4', Minimum='20.7', ExportToTextFile=lambda p: open(p, 'w').write('x'))
    sol = Fake(Status='SolveFailed' if UJI == 'solve_gagal' else 'Done', Children=[hasil()], Solve=solve, AddTemperature=hasil, AddTotalHeatFlux=hasil, AddDirectionalHeatFlux=hasil)
    def qgen(): h = Fake(); panas.append(h); return h
    def konveksi(): c = Fake(); konv.append(c); return c
    an = Fake(WorkingDir=wd, Solution=sol, WriteInputFile=tulis, AddInternalHeatGeneration=qgen, AddConvection=konveksi, Children=[Fake(Name='Initial Temperature', GetType=lambda: Fake(Name='InitialTemperature'))])
    an.AnalysisSettings = Fake(SetMaximumTimeStep=lambda i, v: dt.__setitem__('maks', v)); metode = []
    def tambah_metode(): c = Fake(Method=''); metode.append(c); return c
    def sizing():
        if UJI == 'sizing': raise Exception('AddSizing ditolak')
        z = Fake(); z.Delete = lambda: z.__dict__.__setitem__('hapus', True); ukur.append(z); return z
    mesh = Fake(Children=[], Nodes=0, Elements=0, Minimum='0.219', Average='0.867', AddAutomaticMethod=tambah_metode, AddSizing=sizing, GenerateMesh=buat_mesh)
    model = Fake(Analyses=[an], Mesh=mesh, AddNamedSelection=tambah, NamedSelections=Fake(Children=seleksi), Connections=Fake(Children=[Fake(Children=kon)]), Geometry=Fake(GetChildren=lambda *a: list(T.values())))
    ns = dict(Model=model, ExtAPI=Fake(Application=Fake(Messages=pesan), SelectionManager=Fake(CreateSelectionInfo=pilih)), DataModel=Fake(GeoData=Fake(Assemblies=[Fake(Parts=[Fake(Bodies=list(B.values()))])])), Quantity=lambda s: s, __name__='__main__')
    E = dict(DataModelObjectCategory=['Body'], MechanicalUnitSystem=['StandardMKS'], SelectionTypeEnum=['GeometryEntities'], ContactType=['Bonded'], ElementOrder=['Linear', 'Quadratic'], MethodType=['MultiZone', 'Automatic'], MeshMetricType=['ElementQuality'], AutomaticTimeStepping=['On'], TimeStepDefineByType=['Time'], TimePointsOptions=['EquallySpacedPoints'], NormalOrientationType=['XAxis', 'YAxis', 'ZAxis'], SizingType=['ElementSize', 'NumberOfDivisions'])
    for n in E: ns[n] = Enum(n, E[n])
    berkas = os.path.join(TMP, 'perintah_%d.py' % os.getpid()); f = open(berkas, 'w'); f.write(perintah); f.close()
    try: exec compile(open(berkas).read(), berkas, 'exec') in ns
    finally:
        for s in seleksi: jejak('NS %s %d' % (s.Name, len(s.Location.Ids)))
        os.remove(berkas); shutil.rmtree(wd)
class Wadah(Fake):
    def SetFile(self, FilePath): assert os.path.isfile(FilePath), FilePath; jejak('geometri ' + os.path.basename(FilePath))
    def SendCommand(self, Language, Command): mechanical(Command)
def segar():
    if UJI == 'lisensi': raise Exception('Mechanical failed to open the database: The Mechanical editor does not have a valid license.')
def simpan(FilePath, Overwrite): open(FilePath, 'w').write('proyek tiruan')
def arsip(FilePath, IncludeSkippedFiles, IncludeUserFiles, IncludeExternalImportedFiles): open(FilePath, 'w').write('arsip')
assert sys.argv[1:3] == ['-B', '-R'], sys.argv
if UJI == 'mati': sys.exit(1)
wb = dict(SetScriptVersion=lambda Version: jejak('versi ' + Version), Save=simpan, Archive=arsip, GetTemplate=lambda TemplateName, Solver: Fake(CreateSystem=lambda: Fake(GetContainer=lambda ComponentName: Wadah(), GetComponent=lambda Name: Fake(Refresh=segar))))
exec compile(open(sys.argv[3]).read(), sys.argv[3], 'exec') in wb

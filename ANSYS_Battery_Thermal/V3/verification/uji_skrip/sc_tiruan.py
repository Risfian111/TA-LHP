# SpaceClaim tiruan di atas IronPython 2.7. Menjalankan BUILD_SPACECLAIM_V3.py yang asli, tanpa ANSYS.
# UJI_MODE: '' normal, longgar = kotak batas dilebihkan 0,4 mm, kurang = satu benda hilang, volume = satu volume bergeser 0,1%.
import sys, os, json, types
UJI = os.environ.get('UJI_MODE', ''); G = json.load(open(os.environ['UJI_GEO']))['benda']; JEJAK = open(os.path.join(os.environ['UJI_T'], 'jejak.txt'), 'a')
skrip = [a for a in sys.argv[1:] if a.startswith('/RunScript=')][0].split('=', 1)[1].strip('"')
assert '/Headless=True' in sys.argv and '/ExitAfterScript=True' in sys.argv, sys.argv
class O(object):
    def __init__(self, **k): self.__dict__.update(k)
for m in ('SpaceClaim', 'SpaceClaim.Api', 'SpaceClaim.Api.V18', 'SpaceClaim.Api.V18.Modeler'): sys.modules[m] = types.ModuleType(m)
sys.modules['SpaceClaim.Api.V18.Modeler'].Body = object
class Bentuk(object):
    def __init__(self, v, k): self.Volume = v * 1e-9; self.k = k
    def Copy(self): return Bentuk(self.Volume * 1e9, self.k)
    def Transform(self, m): pass
    def GetBoundingBox(self, m): p = lambda q: O(X=q[0] * 1e-3, Y=q[1] * 1e-3, Z=q[2] * 1e-3); return O(MinCorner=p(self.k[:3]), MaxCorner=p(self.k[3:]))
B = []
for i, n in enumerate(sorted(G)):
    v, k = G[n]['volume_mm3'], list(G[n]['kotak'])
    if UJI == 'kurang' and i == 7: continue
    if UJI == 'volume' and i == 7: v *= 1.001
    if UJI == 'longgar' and i % 2: k[3] += 0.4
    B.append(O(Master=O(Shape=Bentuk(v, k)), TransformToMaster=O(Inverse=None)))
jumlah = {}
class PartKelas(object):
    def __init__(self, n): self.n = n; self.isi = []; self.ShareTopology = 'None'
    @staticmethod
    def Create(doc, n): p = PartKelas(n); doc.parts.append(p); return p
class Dok(object):
    def __init__(self): self.parts = []; self.MainPart = PartKelas('akar'); self.komponen = []
    def SaveAs(self, p): open(p, 'w').write('scdoc tiruan'); JEJAK.write('scdoc %s\n' % [(q.n, len(q.isi), str(q.ShareTopology)) for q in self.parts]); JEJAK.flush()
class Enumku(object):
    @staticmethod
    def Parse(t, s): assert s == 'Share'; return s
import System, clr
def buka(p): assert os.path.isfile(p), p
class ClrTiruan(object):
    def GetClrType(self, t): return O(GetProperty=lambda n: O(PropertyType=n))
    def __getattr__(self, n): return getattr(clr, n)
sys.modules['clr'] = ClrTiruan(); sys.modules['System'] = O(Enum=Enumku)
ns = dict(DocumentOpen=O(Execute=buka), GetRootPart=lambda: O(GetAllBodies=lambda: B), Matrix=O(Identity=None), Document=O(Create=lambda: Dok()), Part=PartKelas, DesignBody=O(Create=lambda p, n, s: p.isi.append(n)), Component=O(Create=lambda top, p: top.isi.append(p.n)), __name__='__main__')
if UJI == 'sc_mati': sys.exit(1)
exec compile(open(skrip).read(), skrip, 'exec') in ns

"""Geometri tiruan untuk menguji skrip SpaceClaim dan Mechanical tanpa ANSYS. Muka, rusuk, luas, dan muka bersama dihitung OpenCASCADE dari STEP termal V3.

  python verification/uji_skrip/geo_tiruan.py keluaran.json      (venv dengan cadquery-ocp-novtk)"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); V3 = os.path.dirname(os.path.dirname(HERE)); sys.path[:0] = [os.path.join(V3, "config")]; import model_v3; sys.path.insert(0, os.path.join(model_v3.V2, "geometry"))
from OCP.BOPAlgo import BOPAlgo_Builder
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_EDGE
from OCP.TopoDS import TopoDS
from OCP.TopTools import TopTools_IndexedMapOfShape
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from cad_io import baca_step
from DAFTAR_KONTAK import muka
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
S = baca_step(os.path.join(V3, "geometry", "BTMS_LHP_Thermal_Geometry_V3.step")); KT = json.load(open(os.path.join(V3, "geometry", "CONTACT_TABLE_V3.json"))); bag = {t["nama"]: t["bagian"] for t in json.load(open(os.path.join(V3, "geometry", "BODY_TABLE_V3.json")))["benda"]}
PETA = TopTools_IndexedMapOfShape()
def ident(s): return PETA.Add(s)
def sifat(s, cara): g = GProp_GProps(); getattr(BRepGProp, cara + "Properties_s")(s, g); c = g.CentreOfMass(); return g.Mass(), [c.X() / 1e3, c.Y() / 1e3, c.Z() / 1e3]
def iris(s, jenis):
    e = TopExp_Explorer(s, jenis); r = []
    while e.More(): r.append(e.Current()); e.Next()
    return r
hasil, F = {}, {}
for k in ("KOTAK", "RUANG", "TUTUP"):
    isi = [(n, s) for n, s in S if bag[n] == k]; B = BOPAlgo_Builder(); [B.AddArgument(s) for _, s in isi]
    if len(isi) > 1: B.Perform(); assert not B.HasErrors()
    for n, s in isi:
        q = list(B.Modified(s)) if len(isi) > 1 else []; q = q[0] if q else s; F[n] = q; v, c = sifat(q, "Volume"); v0, _ = sifat(s, "Volume"); assert abs(v - v0) < 1e-6 * v0
        b = Bnd_Box(); BRepBndLib.AddOptimal_s(s, b, False, False); m, x = b.CornerMin(), b.CornerMax()
        hasil[n] = dict(volume_mm3=v0, kotak=[m.X(), m.Y(), m.Z(), x.X(), x.Y(), x.Z()], muka=[], rusuk=[])
        for f in iris(q, TopAbs_FACE): a, c = sifat(f, "Surface"); hasil[n]["muka"].append([ident(f), *c, a / 1e6])
        d = {}
        for e in iris(q, TopAbs_EDGE): d[ident(e)] = sifat(e, "Linear")[0] / 1e3
        hasil[n]["rusuk"] = [[i, l] for i, l in d.items()]
kon = []
for i, t in enumerate(KT["kontak"], 1):
    a, b = {}, {}
    for ka, f in muka(F[t["a"]]):
        for kb, g in muka(F[t["b"]]):
            if ka == kb and sifat(BRepAlgoAPI_Common(f, g).Shape(), "Surface")[0] > 1e-3: a[ident(f)] = b[ident(g)] = 1
    kon.append(["Contact Region" + (" %d" % i if i > 1 else ""), t["a"], sorted(a), t["b"], sorted(b)])
json.dump(dict(benda=hasil, kontak=kon), open(sys.argv[1], "w")); nf = {}
for n in hasil:
    for f in hasil[n]["muka"]: nf.setdefault(f[0], []).append(n)
print("%d benda, %d muka (%d dipakai dua benda), %d kontak" % (len(hasil), len(nf), sum(len(v) == 2 for v in nf.values()), len(kon))); assert all(len(v) <= 2 for v in nf.values()) and all(k[2] and k[4] for k in kon)

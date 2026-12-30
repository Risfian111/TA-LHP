"""Ambil subrakitan BATERAI + EVAPORATOR dari STEP rakitan penuh, simpan sebagai STEP kecil bernama.

  python EXTRACT_SUBASSEMBLY.py "<TA_CAHYO_AS_BUILT_V2_TANPA_KABEL.STEP>"

Butuh OpenCASCADE untuk Python (pip install cadquery-ocp-novtk). Bentuk CAD tidak diubah. Koordinat keluaran
adalah koordinat lokal subrakitan (mm, y ke atas), sama dengan V1. SHA-256 berkas sumber dicatat."""
import hashlib, json, os, sys, time
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDF import TDF_LabelSequence, TDF_Label, TDF_Tool
from OCP.TCollection import TCollection_AsciiString
from OCP.TDataStd import TDataStd_Name
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.TopLoc import TopLoc_Location
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopoDS import TopoDS
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))


def nama(l):
    a = TDataStd_Name()
    return a.Get().ToExtString() if l.FindAttribute(TDataStd_Name.GetID_s(), a) else ""


def ukur(s):
    b = Bnd_Box(); BRepBndLib.AddOptimal_s(s, b, True, False); x = b.Get(); g = GProp_GProps(); BRepGProp.VolumeProperties_s(s, g); c = g.CentreOfMass()
    return dict(volume_mm3=g.Mass(), kotak_mm=[round(v, 4) for v in x], pusat_mm=[round(v, 4) for v in (c.X(), c.Y(), c.Z())])


def telusur(T, l, loc, jalur, out):
    ref = TDF_Label(); d = l
    if T.IsReference_s(l): T.GetReferredShape_s(l, ref); d = ref; loc = loc.Multiplied(T.GetLocation_s(l))
    n = nama(d) or nama(l); j = jalur + [n]
    if T.IsAssembly_s(d):
        out["rakitan"].append((j, loc, d)); q = TDF_LabelSequence(); T.GetComponents_s(d, q)
        for i in range(1, q.Length() + 1): telusur(T, q.Value(i), loc, j, out)
    else: out["bagian"].append((j, loc, d))


def padat(T, d, loc):
    s = T.GetShape_s(d); e = TopExp_Explorer(s, TopAbs_SOLID); r = []
    while e.More(): r.append(e.Current().Moved(loc)); e.Next()
    return r


if __name__ == "__main__":
    src = sys.argv[1]; t0 = time.time(); doc = TDocStd_Document(TCollection_ExtendedString("XmlXCAF")); r = STEPCAFControl_Reader(); r.SetNameMode(True); r.SetColorMode(True)
    if r.ReadFile(src) != IFSelect_RetDone: sys.exit("STEP tidak terbaca")
    r.Transfer(doc); print("terbaca %.0f s" % (time.time() - t0), flush=True)
    T = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); f = TDF_LabelSequence(); T.GetFreeShapes(f); out = dict(rakitan=[], bagian=[])
    for i in range(1, f.Length() + 1): telusur(T, f.Value(i), TopLoc_Location(), [], out)
    print("rakitan", len(out["rakitan"]), "bagian", len(out["bagian"])); sub = [x for x in out["rakitan"] if "BATERAI" in x[0][-1].upper() and "EVAP" in x[0][-1].upper()]
    for j, loc, d in out["rakitan"][:40]: print("  R", " / ".join(j))
    if not sub:
        for j, loc, d in out["bagian"]: print("  B", " / ".join(j))
        sys.exit("Subrakitan tidak ditemukan")
    j0, loc0, d0 = sub[0]; inv = loc0.Inverted(); rows = []; shapes = []
    for j, loc, d in out["bagian"]:
        if j[:len(j0)] != j0: continue
        for k, s in enumerate(padat(T, d, inv.Multiplied(loc))): rows.append(dict(komponen=j[-1], jalur=" / ".join(j[len(j0):]), solid=k + 1, **ukur(s))); shapes.append(s)
    h = hashlib.sha256(); [h.update(b) for b in iter(lambda f=open(src, "rb"): f.read(1 << 20), b"")]
    from cad_io import tulis_step
    sel = sorted([i for i, r in enumerate(rows) if abs(r["volume_mm3"] - 208823.58) < 1], key=lambda i: rows[i]["kotak_mm"][0])
    for n, i in enumerate(sel): rows[i]["nama"] = "CAD_Battery_Cell_%02d" % (n + 1)
    pakai = {}
    for i, r in enumerate(rows):
        if "nama" not in r: b = "CAD_" + "".join(c if c.isalnum() else "_" for c in r["komponen"]).strip("_"); pakai[b] = pakai.get(b, 0) + 1; r["nama"] = "%s_%02d" % (b, pakai[b])
    dst = os.path.join(HERE, "BATERAI_EVAPORATOR_CAD_CELAH19.step"); tulis_step([(r["nama"], s, None) for r, s in zip(rows, shapes)], dst, "BATERAI_EVAPORATOR_CAD_CELAH19")
    gp = loc0.Transformation(); M = [[gp.Value(a, b) for b in range(1, 5)] for a in range(1, 4)]
    json.dump(dict(sumber=os.path.basename(src), sha256=h.hexdigest(), subrakitan=j0[-1], transformasi_subrakitan=M, solid=rows), open(os.path.join(HERE, "daftar_solid_cad.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("solid subrakitan", len(rows), "selesai %.0f s" % (time.time() - t0))
    for r in rows: print("%-38s V %12.2f  %s" % (r["nama"], r["volume_mm3"], r["kotak_mm"]))

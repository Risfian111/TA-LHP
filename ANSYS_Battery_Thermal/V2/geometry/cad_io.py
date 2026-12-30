"""Tulis dan baca STEP dengan nama dan warna per solid (OpenCASCADE XCAF)."""
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDF import TDF_LabelSequence, TDF_Label
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorSurf
from OCP.STEPCAFControl import STEPCAFControl_Writer, STEPCAFControl_Reader
from OCP.STEPControl import STEPControl_AsIs
from OCP.IFSelect import IFSelect_RetDone
from OCP.Interface import Interface_Static
from OCP.Quantity import Quantity_Color, Quantity_TOC_sRGB
from OCP.TopLoc import TopLoc_Location
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform


def mandiri(s):
    """Salinan dengan posisi menyatu ke geometrinya. Tanpa ini, komponen kembar (misalnya enam sel) berbagi satu label dan namanya saling menimpa."""
    return BRepBuilderAPI_Transform(s.Located(TopLoc_Location()), s.Location().Transformation(), True).Shape()


def tulis_step(items, path, nama_rakitan="RAKITAN"):
    """items: [(nama, TopoDS_Shape, warna '#rrggbb' atau None)]. Tiap solid menjadi satu produk bernama."""
    doc = TDocStd_Document(TCollection_ExtendedString("XmlXCAF")); T = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); C = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    top = T.NewShape(); TDataStd_Name.Set_s(top, TCollection_ExtendedString(nama_rakitan))
    for n, s, w in items:
        l = T.AddShape(mandiri(s), False); TDataStd_Name.Set_s(l, TCollection_ExtendedString(n))
        if w: v = [int(w[i:i + 2], 16) / 255 for i in (1, 3, 5)]; C.SetColor(l, Quantity_Color(*v, Quantity_TOC_sRGB), XCAFDoc_ColorSurf)
        c = T.AddComponent(top, l, TopLoc_Location()); TDataStd_Name.Set_s(c, TCollection_ExtendedString(n))
    T.UpdateAssemblies(); Interface_Static.SetCVal_s("write.step.schema", "AP214IS"); Interface_Static.SetCVal_s("write.step.unit", "MM")
    w = STEPCAFControl_Writer(); w.SetNameMode(True); w.SetColorMode(True); w.Transfer(doc, STEPControl_AsIs)
    if w.Write(str(path)) != IFSelect_RetDone: raise IOError("gagal menulis " + str(path))


def baca_step(path):
    """-> [(nama, TopoDS_Shape)] tiap komponen daun."""
    doc = TDocStd_Document(TCollection_ExtendedString("XmlXCAF")); r = STEPCAFControl_Reader(); r.SetNameMode(True)
    if r.ReadFile(str(path)) != IFSelect_RetDone: raise IOError("gagal membaca " + str(path))
    r.Transfer(doc); T = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); f = TDF_LabelSequence(); T.GetFreeShapes(f); out = []

    def nm(l):
        a = TDataStd_Name()
        return a.Get().ToExtString() if l.FindAttribute(TDataStd_Name.GetID_s(), a) else ""

    def go(l, loc):
        ref = TDF_Label(); d = l
        if T.IsReference_s(l): T.GetReferredShape_s(l, ref); d = ref; loc = loc.Multiplied(T.GetLocation_s(l))
        if T.IsAssembly_s(d):
            q = TDF_LabelSequence(); T.GetComponents_s(d, q)
            for i in range(1, q.Length() + 1): go(q.Value(i), loc)
        else: out.append((nm(d), T.GetShape_s(d).Moved(loc)))
    for i in range(1, f.Length() + 1): go(f.Value(i), TopLoc_Location())
    return out

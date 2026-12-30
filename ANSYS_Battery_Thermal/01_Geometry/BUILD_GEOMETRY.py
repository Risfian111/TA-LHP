# Python Script, API Version = V18
# Defeaturing CAD asli (STEP dari TA_CAHYO_AS_BUILT_V2) menjadi geometri termal.
# Dijalankan oleh SpaceClaim 2024 R1. Folder kerja dibaca dari variabel BT_ROOT.
# Koordinat rakitan SolidWorks, mm. Sumbu y tegak.
import os, traceback, clr, System
from System.Collections.Generic import List
root = os.environ['BT_ROOT']
geo = os.path.join(root, '01_Geometry')
log = open(os.path.join(root, '17_Test_Logs', 'spaceclaim_geometry.log'), 'w')
def say(s):
    log.write(str(s) + '\n'); log.flush()
mm = 1e-3
def block(x0, x1, y0, y1, z0, z1):
    f = Frame.Create(Point.Create(0.5*(x0+x1)*mm, y1*mm, 0.5*(z0+z1)*mm), Direction.DirX, Direction.DirZ)
    return Body.ExtrudeProfile(RectangleProfile(Plane.Create(f), (x1-x0)*mm, (z1-z0)*mm, PointUV.Origin, 0), (y1-y0)*mm)
def lst(items):
    L = List[Body]()
    for i in items: L.Add(i)
    return L
def cut(a, tools): a.Subtract(lst(tools)); return a
def common(a, b): a.Intersect(lst([b])); return a
def join(a, tools): a.Unite(lst(tools)); return a
def vol(b): return b.Volume * 1e9
def extent(b):
    e = b.GetBoundingBox(Matrix.Identity); p, q = e.MinCorner, e.MaxCorner
    return [round(1e3*v, 3) for v in (p.X, p.Y, p.Z, q.X, q.Y, q.Z)]
try:
    from SpaceClaim.Api.V18.Modeler import Body
    from SpaceClaim.Api.V18.Geometry import RectangleProfile, PointUV
    DocumentOpen.Execute(os.path.join(geo, 'BATERAI_EVAPORATOR_CAD_ASLI.STEP'))
    cells, box, lid = [], None, None
    for b in GetRootPart().GetAllBodies():
        s = b.Master.Shape.Copy(); s.Transform(b.TransformToMaster.Inverse)
        v = vol(s)
        if abs(v - 208823.579) < 1: cells.append(s)
        elif abs(v - 1044456.455) < 5: box = s
        elif abs(v - 60630.354) < 5: lid = s
    cells.sort(key=lambda s: extent(s)[0])
    say('CAD: %d sel, boks %.1f mm3, tutup %.1f mm3' % (len(cells), vol(box), vol(lid)))
    for i, s in enumerate(cells): say('  Cell_%02d CAD %s' % (i+1, extent(s)))
    say('  Boks CAD %s | Tutup CAD %s' % (extent(box), extent(lid)))
    H, YU, XP0, XP1 = 146.0, 194.0, 87.3194, 89.3194
    # Rongga jaket (kiri dan kanan sekat) dan ruang baterai, dari bidang CAD.
    def jacket(side, y0, y1):
        a = block(-170, XP0, y0, y1, -102.5, 102.5) if side == 'L' else block(XP1, 170, y0, y1, -102.5, 102.5)
        return cut(a, [block(-154, 154, y0, y1, -54.5, 54.5)])
    # Dinding: solid CAD, pipa internal dibuang, lubang port ditutup.
    def wall(y0, y1):
        w = common(box.Copy(), block(-172, 172, y0, y1, -104.5, 104.5))
        vc = vol(w)
        w = cut(w, [block(-170, XP0, y0, y1, 54.5, 102.5), block(-170, XP0, y0, y1, -102.5, -54.5),
                    block(XP1, 170, y0, y1, 54.5, 102.5), block(XP1, 170, y0, y1, -102.5, -54.5)])
        w = join(w, [block(170, 172, y0, y1, -104.5, 104.5), block(-172, -170, y0, y1, -104.5, 104.5)])
        w = join(w, [block(-172, 172, y0, y1, 102.5, 104.5), block(-172, 172, y0, y1, -104.5, -102.5)])
        w = join(w, [block(XP0, XP1, y0, y1, 54.5, 102.5), block(XP0, XP1, y0, y1, -102.5, -54.5)])
        say('Dinding y=%g..%g: CAD %.1f mm3, termal %.1f mm3' % (y0, y1, vc, vol(w)))
        return w
    shared, plates = [], []
    solidCells = []
    for i, s in enumerate(cells):
        c = common(s.Copy(), block(-172, 172, 0, H, -104.5, 104.5))
        solidCells.append(c); shared.append(('Battery_Cell_%02d' % (i+1), c))
        say('Cell_%02d termal %.1f mm3 (CAD %.1f) %s' % (i+1, vol(c), vol(s), extent(c)))
    shared.append(('Evaporator_Wall_Lower', wall(0, H)))
    shared.append(('Evaporator_Wall_Upper', wall(H, YU)))
    air = cut(block(-152, 152, 0, H, -52.5, 52.5), [c.Copy() for c in solidCells])
    shared.append(('Air_Chamber_Lower', air))
    up = block(-152, 152, H, YU, -52.5, 52.5); cols = []
    for i, c in enumerate(solidCells):
        e = extent(c); k = block(e[0], e[3], H, YU, e[2], e[5])
        cols.append(k); shared.append(('Air_Above_Cell_%02d' % (i+1), k))
    shared.append(('Air_Chamber_Upper', cut(up, [k.Copy() for k in cols])))
    for side in 'LR':
        shared.append(('Jacket_%s_Lower' % side, jacket(side, 0, H)))
        shared.append(('Jacket_%s_Upper' % side, jacket(side, H, YU)))
    fl = common(box.Copy(), block(-172, 172, -2, 0, -104.5, 104.5))
    say('Lantai CAD %.1f mm3' % vol(fl)); plates.append(('Evaporator_Floor', fl))
    tp = common(box.Copy(), block(-172, 172, YU, 196, -104.5, 104.5))
    say('Atap CAD %.1f mm3 + tutup %.1f mm3' % (vol(tp), vol(lid)))
    tp = join(tp, [block(-172, 172, YU, 196, -104.5, 104.5)])
    plates.append(('Evaporator_Top', tp))
    # Dokumen baru dengan dua komponen: bagian bersama (mesh konformal) dan pelat.
    doc = Document.Create(); top = doc.MainPart
    P1 = Part.Create(doc, 'PACK'); P2 = Part.Create(doc, 'LANTAI'); P3 = Part.Create(doc, 'ATAP')
    for n, s in shared: DesignBody.Create(P1, n, s)
    DesignBody.Create(P2, *plates[0]); DesignBody.Create(P3, *plates[1])
    for p in (P1, P2, P3): Component.Create(top, p)
    try:
        t = clr.GetClrType(Part).GetProperty('ShareTopology').PropertyType
        say('Tipe %s: %s' % (t.FullName, list(System.Enum.GetNames(t)) if t.IsEnum else ''))
        P1.ShareTopology = System.Enum.Parse(t, 'Share') if t.IsEnum else True; say('ShareTopology PACK = %s' % P1.ShareTopology)
    except:
        say('ShareTopology gagal: ' + traceback.format_exc())
    tot = sum(vol(s) for n, s in shared + plates)
    say('Jumlah volume %.3f mm3, amplop %.3f mm3, selisih %.4f' % (tot, 344*198*209.0, tot-344*198*209.0))
    for n, s in shared + plates: say('BODY %s | %.3f mm3 | %s' % (n, vol(s), extent(s)))
    out = os.path.join(geo, 'BATTERY_PACK_THERMAL.scdoc')
    doc.SaveAs(out); say('Tersimpan ' + out)
    say('DONE')
except:
    say(traceback.format_exc()); say('FAILED')
log.close()

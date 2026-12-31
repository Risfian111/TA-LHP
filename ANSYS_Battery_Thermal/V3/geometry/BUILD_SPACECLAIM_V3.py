# Python Script, API Version = V18
# Membuka STEP termal V3 dan menyusunnya menjadi komponen KOTAK, RUANG, TUTUP bertopologi bersama. Panggilan API sama dengan V2 yang sudah jalan di 2024 R1.
import os, json, traceback, clr, System
V3 = os.environ['BT_V3']
log = open(os.path.join(V3, 'logs', 'spaceclaim_v3.log'), 'w')
def say(s):
    log.write(str(s) + '\n'); log.flush()
def extent(b):
    e = b.GetBoundingBox(Matrix.Identity); p, q = e.MinCorner, e.MaxCorner
    return [1e3 * v for v in (p.X, p.Y, p.Z, q.X, q.Y, q.Z)]
def cocok(vol, box, T):
    """Potongan kembar bervolume sama dibedakan dari pusat kotak batasnya. Calon kedua harus jelas lebih jauh."""
    c = [0.5 * (box[i] + box[i + 3]) for i in range(3)]; r = []
    for t in T:
        k = t['kotak_mm']
        if abs(vol - t['volume_mm3']) < 2e-4 * t['volume_mm3'] + 1e-3: r.append((max(abs(c[i] - 0.5 * (k[i] + k[i + 3])) for i in range(3)), t['nama']))
    r.sort()
    if not r or r[0][0] > 0.5 or (len(r) > 1 and r[1][0] < 3 * max(r[0][0], 0.05)): return []
    return [r[0][1]]
try:
    from SpaceClaim.Api.V18.Modeler import Body
    T = json.load(open(os.path.join(V3, 'geometry', 'BODY_TABLE_V3.json')))['benda']
    DocumentOpen.Execute(os.path.join(V3, 'geometry', 'BTMS_LHP_Thermal_Geometry_V3.step'))
    hasil = {}
    for b in GetRootPart().GetAllBodies():
        s = b.Master.Shape.Copy(); s.Transform(b.TransformToMaster.Inverse); v = s.Volume * 1e9; n = cocok(v, extent(s), T)
        if len(n) != 1: raise ValueError('Benda %.3f mm3 %s cocok dengan %s' % (v, extent(s), n))
        if n[0] in hasil: raise ValueError('Dua benda cocok dengan ' + n[0])
        hasil[n[0]] = s
    if len(hasil) != len(T): raise ValueError('Terbaca %d dari %d benda. Kurang: %s' % (len(hasil), len(T), sorted(set(t['nama'] for t in T) - set(hasil))[:8]))
    say('STEP terbaca: %d benda' % len(hasil))
    doc = Document.Create(); top = doc.MainPart; t = clr.GetClrType(Part).GetProperty('ShareTopology').PropertyType
    for k in ('KOTAK', 'RUANG', 'TUTUP'):
        p = Part.Create(doc, k); isi = [x['nama'] for x in T if x['bagian'] == k]
        for n in isi: DesignBody.Create(p, n, hasil[n])
        Component.Create(top, p)
        if len(isi) > 1: p.ShareTopology = System.Enum.Parse(t, 'Share')
        say('Komponen %s: %d benda, ShareTopology %s' % (k, len(isi), p.ShareTopology))
    tot = sum(s.Volume * 1e9 for s in hasil.values()); acu = sum(x['volume_mm3'] for x in T)
    say('Jumlah volume %.3f mm3, tabel %.3f mm3' % (tot, acu))
    if abs(tot - acu) > 1e-5 * acu: raise ValueError('Volume tidak cocok')
    doc.SaveAs(os.path.join(V3, 'geometry', 'BTMS_LHP_Thermal_Geometry_V3.scdoc')); say('Tersimpan'); say('DONE')
except:
    say(traceback.format_exc()); say('FAILED')
log.close()

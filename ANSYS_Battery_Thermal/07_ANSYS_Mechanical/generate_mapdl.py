"""Bangun input MAPDL lengkap dari bidang STEP, tanpa memerlukan proses Mechanical.
Mesh terstruktur ini terpisah dari MultiZone Workbench. SI (m, s, W, kg, C).
"""
from pathlib import Path
from collections import defaultdict
import argparse, hashlib, json, sys
import numpy as np

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "18_Python_Solver"))
import pack
import studies

NAMES = {**{i: "Battery_Cell_%02d" % i for i in range(1, 7)}, 7: "Evaporator_01",
         10: "Intercell_Air_Gap", 11: "Air_Top", 12: "Air_Jacket"}
MATS = {**dict.fromkeys(range(1, 7), "LFP_Cell_Effective"), 7: "Copper_Evaporator",
        10: "Air_Gap_Chamber", 11: "Air_Gap_Top", 12: "Air_Gap_Jacket"}
VTX = ((0,0,0),(1,0,0),(1,1,0),(0,1,0),(0,0,1),(1,0,1),(1,1,1),(0,1,1))
FACES = ((5,3),(2,4),(1,6)) # SOLID278, min & max x,y,z
def fmt(v):
    return "%.14g" % v

def grid(g, p, h, group, dest):
    m = pack.build(g, p, h, group)
    x, y, z = m.f
    j0 = int(np.argmin(abs(y)))
    j1 = int(np.argmin(abs(y - g["chamber_y"] * 1e-3)))
    assert min(a.min() for a in m.d) > 0
    assert np.isclose(y[j0], 0) and np.isclose(y[j1], g["chamber_y"] * 1e-3)
    assert np.isclose(m.vol.sum(), (g["chamber_y"]+2*g["wall"])*g["outer_x"]*g["outer_z"]*1e-9)
    ns, parts, rhs, link = {}, defaultdict(list), defaultdict(list), defaultdict(float)
    areas = defaultdict(float)
    def node(i,j,k,region):
        key = i,j,k,region
        return ns.setdefault(key, len(ns)+1)
    for i,j,k in np.argwhere(m.active).tolist():
        b = int(m.body[i,j,k])
        r = -1 if j<j0 else 1 if j>=j1 else 0
        conn = tuple(node(i+a,j+d,k+c,r) for a,d,c in VTX)
        mat = 7 if b in (7,8,9) else b
        parts[mat].append(conn)
        # Batang termal ekuivalen pada simpul rangkap. Setiap muka menyumbang A/4 per simpul.
        if r == 0 and j in (j0,j1-1):
            bottom = j == j0
            side, jj = (-1, j0) if bottom else (1, j1)
            tcc = 21 if bottom and b<=6 else 22
            for a,c in ((0,0),(1,0),(1,1),(0,1)):
                u,v = node(i+a,jj,k+c,0),node(i+a,jj,k+c,side)
                link[tcc,u,v] += float(m.area[1][i,j,k])/4
        for ax, idx in enumerate((i,j,k)):
            for side in (0,1):
                pos = idx + 2*side-1
                if pos < 0 or pos >= m.n[ax]:
                    if ax == 1 and side == 0: continue
                    tag = "luar"
                elif group == "B" and ax != 1:
                    q = [i,j,k]
                    q[ax] = pos
                    if m.active[tuple(q)]: continue
                    assert mat == 7
                    tag = "pendingin"
                else: continue
                rhs[mat].append((len(parts[mat]),FACES[ax][side],tag))
                areas[tag] += m.area[ax][i,j,k]
    assert sum(len(v) for v in parts.values()) == int(m.active.sum())
    assert set(areas)==set(m.bc)
    for key,a in areas.items(): assert np.isclose(a,m.bc[key]["A"],atol=1e-11)
    assert np.isclose(sum(a for (t,u,v),a in link.items() if t==21),6*g["cell_x"]*g["cell_z"]*1e-6)
    vol = [float(m.vol[m.body==i].sum()) for i in range(1,7)]
    assert np.allclose(vol,g["cell_x"]*g["cell_y"]*g["cell_z"]*1e-9,rtol=1e-10,atol=0)
    out = ["! SI | model turunan bidang STEP | grup "+group, "/PREP7","ET,1,278","ET,2,34"]
    for mat in sorted(parts):
        a = p["materials"][MATS[mat]]
        for lbl,val in (("DENS",a["rho"]),("C",a["cp"])) + tuple(("K"+d+d,a.get("k",a.get("k"+d.lower()))) for d in "XYZ"):
            out.append("MP,%s,%d,%s"%(lbl,mat,fmt(val)))
    for i,key in [(21,"tcc_cell_floor_W_m2K"),(22,"tcc_bonded_W_m2K")]:
        out.append("MP,HF,%d,%s"%(i,fmt(p[key])))
    for (i,j,k,r), n in ns.items():
        out.append("N,%d,%s,%s,%s"%(n,fmt(x[i]),fmt(y[j]),fmt(z[k])))
    out.append("TYPE,1")
    first = 1
    for mat, elems in sorted(parts.items()):
        out.append("MAT,%d"%mat)
        out.extend("E,"+",".join(map(str,e)) for e in elems)
        out.extend(["ESEL,S,ELEM,,%d,%d"%(first,first+len(elems)-1),"CM,%s,ELEM"%NAMES[mat],"ALLSEL,ALL"])
        for rel,f,tag in rhs[mat]:
            htc = p["h_external_W_m2K"] if tag=="luar" else p["h_lhp_W_m2K"]
            out.extend(["SFE,%d,%d,CONV,0,%s"%(first+rel-1,f,fmt(htc)),
                        "SFE,%d,%d,CONV,2,%s"%(first+rel-1,f,"TROOM" if tag=="luar" else "TCOOL")])
        first += len(elems)
    out.append("TYPE,2")
    constants = {}
    for (t,u,v),area in sorted(link.items()):
        a = fmt(area)
        if a not in constants:
            constants[a] = len(constants)+1
            out.append("R,%d,%s,0,0"%(constants[a],a))
        out.extend(["MAT,%d"%t,"REAL,%d"%constants[a],"E,%d,%d"%(u,v)])
    out.extend(["ESEL,S,MAT,,21","CM,Thermal_Contact_Surface,ELEM","ALLSEL,ALL","FINISH"])
    f = dest / ("Grid_%s.inp"%group)
    f.write_text("\n".join(out)+"\n",encoding="ascii")
    return dict(ukuran_mm=h, node=len(ns), SOLID278=first-1, LINK34=len(link), volume_sel_m3=vol,
                luas_konveksi_m2=dict(areas), luas_kontak_sel_m2=sum(a for (t,u,v),a in link.items() if t==21),
                sha256=hashlib.sha256(f.read_bytes()).hexdigest())

def case(s, p, geo, dest):
    sid = s["id"]
    path = BASE / "05_Thermal_Inputs" / s["input"]
    d = np.genfromtxt(path,delimiter=",",names=True)
    t = d["Time_s"]
    q = np.array([d["q_Cell%d_Wm3"%i] for i in range(1,7)])
    W = np.array([d["Q_Cell%d_W"%i] for i in range(1,7)])
    assert t[0]==0 and np.all(np.diff(t)>0) and np.isfinite(q).all() and np.all(q>=0)
    assert np.allclose(q*np.array(geo["volume_sel_m3"])[:,None], W,rtol=1e-9,atol=1e-12)
    assert np.allclose(W.sum(0),d["Q_Pack_W"],rtol=1e-9,atol=1e-12)
    E = np.sum(np.diff(t)*(W.sum(0)[1:]+W.sum(0)[:-1])/2)
    dt = min(1.,float(np.median(np.diff(t))))
    out = ["/BATCH","/TITLE,LiFePO4 6S "+sid,"/UNITS,SI","/NOPR","TROOM="+fmt(s["Tamb"]),
           "TCOOL="+fmt(s.get("Tfluid",p["T_fluid_C"])),"/INPUT,Grid_%s,inp"%s["group"],
           "/SOLU","ANTYPE,TRANS","TRNOPT,FULL","TUNIF,"+fmt(s["T0"]), "AUTOTS,ON",
           "DELTIM,%s,%s,%s"%(fmt(dt),fmt(dt/10),fmt(dt)),"TIME,"+fmt(t[-1]),"OUTRES,ALL,-40"]
    for i,a in enumerate(q,1):
        name = "BTQ%d"%i
        out.append("*DIM,%s,TABLE,%d,1,1,TIME"%(name,len(t)))
        for j,(tt,v) in enumerate(zip(t,a),1):
            out.extend(["%s(%d,0)=%s"%(name,j,fmt(tt)),"%s(%d,1)=%s"%(name,j,fmt(v))])
        out.extend(["CMSEL,S,Battery_Cell_%02d"%i, "BFE,ALL,HGEN,1,%"+name+"%","ALLSEL,ALL"])
    out.extend(["/GOPR","SOLVE","FINISH","/INPUT,post_summary,inp","FINISH","/EXIT,NOSAVE"])
    f=dest/(sid+".inp")
    f.write_text("\n".join(out)+"\n",encoding="ascii")
    return dict(jenis=s["jenis"],profil=s["input"],sampel=len(t),durasi_s=t[-1],dt_max_s=dt,
                panas_trapesium_J=E,sha256=hashlib.sha256(f.read_bytes()).hexdigest())

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--mm",type=float,default=12)
    parser.add_argument("--out",type=Path,default=Path(__file__).parent/"MAPDL")
    args=parser.parse_args()
    if args.mm <= 0: parser.error("Ukuran mesh harus positif.")
    g,p=pack.defaults()
    args.out.mkdir(exist_ok=True,parents=True)
    (args.out/"post_summary.inp").write_bytes(Path(__file__).with_name("post_summary.inp").read_bytes())
    info={"status":"Input MAPDL. Perhitungan solver belum dikonfirmasi.","mesh":{},"skenario":{}}
    for group in "AB":
        geo=grid(g,p,args.mm,group,args.out)
        info["mesh"][group]=geo
        for sid,s in studies.cases().items():
            if s["group"]==group:
                info["skenario"][sid]=case(s,p,geo,args.out)
                print(sid, geo["SOLID278"],"elemen",round(info["skenario"][sid]["panas_trapesium_J"],5),"J")
    (args.out/"manifest.json").write_text(json.dumps(info,indent=2)+"\n",encoding="utf8")

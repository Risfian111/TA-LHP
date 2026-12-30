"""Uji posisi pada gambar kerja 29 Des vs STEP. Masukan termal dan properti tetap."""
from pathlib import Path
import sys, csv, json
import numpy as np
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/"18_Python_Solver"))
import pack, studies

def simulate(sid,wall,output):
    s=studies.cases()[sid]
    g,P=pack.defaults()
    g.update(cell_x0=-122.,pitch=41.,wall=wall)
    length=5*g["pitch"]+g["cell_x"]
    assert length==227 and g["chamber_x"]/2+g["cell_x0"]==30 and g["chamber_x"]/2-g["cell_x0"]-length==47
    m=studies.setup(s,P,g,h=5)
    t,I,Q=pack.read_input(s["input"])
    names,vals,info,_=pack.solve(m,t,I,Q,s["T0"],dt=5)
    assert info["selisih_energi_relatif"]<1e-6
    tag=sid+"_gap19_t"+str(wall).replace(".","p")
    studies.table(str(output/(tag+".csv")),names,vals)
    return info

def main():
    output=R/"12_Sensitivity_Analysis"/"Lampiran_C"
    output.mkdir(exist_ok=True)
    head=["Kasus","Posisi","Jarak_bersih_mm","Pitch_mm","Kiri_mm","Kanan_mm","Tebal_mm","Tmax_C","Tmax_minus_STEP_K","Rata_akhir_C","Selisih_antarsel_maks_K","Fluks_maks_Wm2","Hotspot_sel","T_hotspot_s","E_J","Residu_relatif"]
    rows=[]
    for sid in ("S01_A","X05_A","S01_B"):
        original=json.loads((Path(studies.RES)/sid/"ringkasan.json").read_text(encoding="utf-8"))
        for tag,wall in (("STEP",2.),("Gambar",2.),("Gambar+tebal_awal",1.5)):
            if wall==1.5 and sid!="S01_A": continue
            a=original if tag=="STEP" else simulate(sid,wall,output)
            row=[sid,tag,*([23,45,30,27] if tag=="STEP" else [19,41,30,47]),wall,a["Tmaks_sel_C"],
                 a["Tmaks_sel_C"]-original["Tmaks_sel_C"],a["Tavg_pack_akhir_C"],a["dT_antarsel_maks_K"],
                 a["fluks_maks_sel_Wm2"],a["hotspot"]["sel"],a["hotspot"]["waktu_s"],a["E_bangkit_J"],a["selisih_energi_relatif"]]
            print(*row,flush=True)
            rows.append(row)
            studies.table(str(output/"perbandingan.csv"),head,rows)

if __name__=="__main__": main()

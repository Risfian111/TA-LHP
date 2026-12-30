"""Baca dimensi langsung dari STEP CAD (tanpa perangkat lunak CAD/CAE).

Setiap solid dipetakan ke koordinat rakitan, lalu bidang-bidang datarnya
dicocokkan dengan geometry_parameters.json yang dipakai solver.
Keluaran: 01_Geometry/audit_cad_step.json
"""
import json, os, re, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STEP = os.path.join(HERE, "BATERAI_EVAPORATOR_CAD_ASLI.STEP")


def load(path):
    txt = open(path, encoding="latin-1").read().replace("\r", "").replace("\n", "")
    ent = {}
    for m in re.finditer(r"#(\d+)\s*=\s*(.*?);(?=\s*(?:#|ENDSEC))", txt):
        ent[int(m.group(1))] = m.group(2).strip()
    return ent


def refs(s):
    return [int(x) for x in re.findall(r"#(\d+)", s)]


def kind(s):
    m = re.match(r"([A-Z0-9_]+)\s*\(", s)
    return m.group(1) if m else ("KOMPLEKS" if s.startswith("(") else "")


def main():
    E = load(STEP)
    vec = lambda i: np.array([float(x) for x in re.search(r"\(\s*([^()]*)\)\s*\)\s*$", E[i]).group(1).split(",")])

    def placement(i):
        p, z, x = refs(E[i])[:3]
        o, z, x = vec(p), vec(z), vec(x)
        z = z / np.linalg.norm(z); x = x - z * (x @ z); x /= np.linalg.norm(x)
        M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, np.cross(z, x), z, o
        return M

    def reach(root, stop=()):
        seen, st = set(), [root]
        while st:
            i = st.pop()
            if i in seen or i not in E: continue
            seen.add(i)
            if kind(E[i]) in stop: continue
            st += refs(E[i])
        return seen

    # Transformasi rakitan: ITEM_DEFINED_TRANSFORMATION di dalam relasi representasi.
    parent = {}
    for i, s in E.items():
        if s.startswith("(") and "REPRESENTATION_RELATIONSHIP_WITH_TRANSFORMATION" in s:
            a, b = refs(re.search(r"REPRESENTATION_RELATIONSHIP\s*\(([^)]*)\)", s).group(1))[:2]
            t = refs(re.search(r"WITH_TRANSFORMATION\s*\(\s*(#\d+)", s).group(1))[0]
            in_parent, in_child = refs(E[t])[:2]   # SolidWorks: representasi induk ditulis lebih dulu
            parent.setdefault(b, []).append((a, placement(in_parent) @ np.linalg.inv(placement(in_child)), i))
    # SHAPE_REPRESENTATION <-> ADVANCED_BREP_SHAPE_REPRESENTATION
    same = {}
    for i, s in E.items():
        if kind(s) == "SHAPE_REPRESENTATION_RELATIONSHIP":
            a, b = refs(s)[-2:]; same.setdefault(b, []).append(a); same.setdefault(a, []).append(b)

    def to_root(rep, seen=()):
        out = []
        for r in [rep] + [x for x in same.get(rep, []) if x not in seen]:
            for (p, M, _) in parent.get(r, []):
                up = to_root(p, seen + (rep, r))
                out += [U @ M for U in up] if up else [M]
        return out

    solids = []
    for i, s in E.items():
        if kind(s) == "ADVANCED_BREP_SHAPE_REPRESENTATION":
            for b in [r for r in refs(s) if kind(E.get(r, "")) == "MANIFOLD_SOLID_BREP"]:
                name = re.search(r"'([^']*)'", E[b]).group(1)
                ids = reach(b)
                P = np.array([vec(refs(E[v])[0]) for v in ids if kind(E[v]) == "VERTEX_POINT"])
                planes = []
                for f in ids:
                    if kind(E[f]) == "PLANE":
                        planes.append(placement(refs(E[f])[0]))
                for M in to_root(i) or [np.eye(4)]:
                    Q = P @ M[:3, :3].T + M[:3, 3]
                    pl = {"x": set(), "y": set(), "z": set()}
                    for A in planes:
                        B = M @ A
                        for a, n in enumerate("xyz"):
                            if abs(abs(B[a, 2]) - 1) < 1e-6: pl[n].add(round(float(B[a, 3]), 4) + 0.0)
                    solids.append({"nama": name, "min": Q.min(0).round(4).tolist(), "maks": Q.max(0).round(4).tolist(),
                                   "bidang": {k: sorted(v) for k, v in pl.items()}})
    solids.sort(key=lambda s: s["min"][0])
    g = json.load(open(os.path.join(HERE, "geometry_parameters.json")))
    size = lambda s: np.array(s["maks"]) - np.array(s["min"])
    cells = [s for s in solids if abs(size(s)[0] - g["cell_x"]) < 0.01 and abs(size(s)[2] - g["cell_z"]) < 0.01]
    box = max(solids, key=lambda s: np.prod(size(s)))
    has = lambda ax, v: min(abs(p - v) for p in box["bidang"][ax]) < 0.01
    t, X, Z = g["wall"], g["outer_x"] / 2, g["outer_z"] / 2
    cx, cz = g["chamber_x"] / 2, g["chamber_z"] / 2
    checks = {
        "jumlah sel = 6": len(cells) == 6,
        "sisi kiri sel sesuai": len(cells) == 6 and np.allclose([c["min"][0] for c in cells], [g["cell_x0"] + g["pitch"] * i for i in range(6)], atol=0.01),
        "badan sel berakhir di y = %g" % g["cell_y"]: all(min(abs(p - g["cell_y"]) for p in c["bidang"]["y"]) < 0.01 for c in cells),
        "sel terpusat pada z = 0": all(abs(c["min"][2] + c["maks"][2]) < 0.01 for c in cells),
        "dasar sel pada y = 0": all(abs(c["min"][1]) < 0.01 for c in cells),
        "ukuran luar boks": np.allclose(size(box), [2 * X, g["chamber_y"] + 2 * t, 2 * Z], atol=0.01),
        "bidang dinding luar": all(has("x", s * (X - t)) for s in (1, -1)) and all(has("z", s * (Z - t)) for s in (1, -1)),
        "bidang dinding dalam (sisi jaket)": all(has("x", s * (cx + t)) for s in (1, -1)) and all(has("z", s * (cz + t)) for s in (1, -1)),
        "bidang dinding dalam (sisi baterai)": all(has("x", s * cx) for s in (1, -1)) and all(has("z", s * cz) for s in (1, -1)),
        "bidang lantai dan atap": has("y", 0.0) and has("y", g["chamber_y"]),
        "bidang sekat jaket": has("x", g["partition_x"] - t / 2) and has("x", g["partition_x"] + t / 2),
    }
    out = {"sumber": os.path.basename(STEP), "pemeriksaan": {k: bool(v) for k, v in checks.items()},
           "jumlah_solid": len(solids), "solid": solids}
    json.dump(out, open(os.path.join(HERE, "audit_cad_step.json"), "w"), indent=1)
    for k, v in checks.items(): print("LULUS" if v else "GAGAL", "|", k)
    if "-v" in sys.argv:
        for s in solids: print(s["nama"], s["min"], s["maks"]); print("   ", s["bidang"])
    return all(checks.values())


if __name__ == "__main__":
    sys.exit(0 if main() else 1)

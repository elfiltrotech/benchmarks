#!/usr/bin/env python3
import json, struct, hashlib, math, zipfile, re, sys
from pathlib import Path
from collections import Counter, defaultdict
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def glb(p):
    b = Path(p).read_bytes()
    magic, version, length = struct.unpack_from("<4sII", b, 0)
    assert magic == b"glTF" and version == 2 and length == len(b)
    off = 12
    chunks = {}
    while off < len(b):
        n, t = struct.unpack_from("<I4s", b, off)
        chunks[t] = b[off+8:off+8+n]
        off += 8+n
    j = json.loads(chunks[b"JSON"])
    binary = chunks[b"BIN\x00"]
    def acc(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        fmt = {5120:"b",5121:"B",5122:"h",5123:"H",5125:"I",5126:"f"}[a["componentType"]]
        nc = {"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4}[a["type"]]
        size = struct.calcsize("<"+fmt*nc)
        stride = v.get("byteStride", size)
        base = v.get("byteOffset",0)+a.get("byteOffset",0)
        return [struct.unpack_from("<"+fmt*nc, binary, base+k*stride) for k in range(a["count"])]
    verts, tris = [], []
    for m in j["meshes"]:
        for pr in m["primitives"]:
            assert pr.get("mode",4) == 4
            base = len(verts)
            verts.extend(acc(pr["attributes"]["POSITION"]))
            idx = [x[0] for x in acc(pr["indices"])] if "indices" in pr else list(range(len(verts)-base))
            assert len(idx)%3 == 0
            tris.extend(tuple(base+idx[k+q] for q in range(3)) for k in range(0,len(idx),3))
    return verts, tris, {"nodes":j.get("nodes",[]), "materials":len(j.get("materials",[]))}

def stl(p):
    b = Path(p).read_bytes()
    n = struct.unpack_from("<I",b,80)[0]
    assert len(b) == 84+50*n, "not a valid binary STL"
    verts, tris = [], []
    for i in range(n):
        vals = struct.unpack_from("<12fH",b,84+50*i)
        k = len(verts)
        verts.extend(tuple(vals[3+3*q:6+3*q]) for q in range(3))
        tris.append((k,k+1,k+2))
    return verts,tris,{}

def obj(p):
    verts,tris=[],[]
    for line in Path(p).read_text().splitlines():
        s=line.split()
        if not s: continue
        if s[0]=="v": verts.append(tuple(map(float,s[1:4])))
        elif s[0]=="f":
            ids=[]
            for x in s[1:]:
                i=int(x.split("/")[0]); ids.append(i-1 if i>0 else len(verts)+i)
            tris.extend((ids[0],ids[k],ids[k+1]) for k in range(1,len(ids)-1))
    return verts,tris,{}

def threemf(p):
    verts,tris=[],[]
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
        name=[n for n in z.namelist() if n.endswith(".model")][0]
        root=ET.fromstring(z.read(name))
    for mesh in root.iter():
        if mesh.tag.split("}")[-1]=="mesh":
            base=len(verts)
            for e in mesh.iter():
                t=e.tag.split("}")[-1]
                if t=="vertex": verts.append(tuple(float(e.attrib[k]) for k in "xyz"))
                elif t=="triangle": tris.append(tuple(base+int(e.attrib[k]) for k in ("v1","v2","v3")))
    return verts,tris,{"unit":root.attrib.get("unit")}

def mesh_stats(verts,tris):
    assert verts and tris
    assert all(math.isfinite(c) for v in verts for c in v)
    mapping={}; welded=[]; remap=[]
    for v in verts:
        key=tuple(round(float(c),6) for c in v)
        if key not in mapping:
            mapping[key]=len(welded); welded.append(v)
        remap.append(mapping[key])
    edges=Counter(); directed=Counter(); volume=0.0; degenerate=0
    for t in tris:
        assert all(0<=i<len(verts) for i in t)
        a,b,c=[verts[i] for i in t]
        volume += (a[0]*(b[1]*c[2]-b[2]*c[1])-a[1]*(b[0]*c[2]-b[2]*c[0])+a[2]*(b[0]*c[1]-b[1]*c[0]))/6
        w=[remap[i] for i in t]
        u=[b[k]-a[k] for k in range(3)]; v=[c[k]-a[k] for k in range(3)]
        cross=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
        if sum(x*x for x in cross)<1e-24: degenerate+=1
        for k in range(3):
            x,y=w[k],w[(k+1)%3]
            edges[tuple(sorted((x,y)))] += 1
            directed[(x,y)] += 1
    lo=[min(v[k] for v in verts) for k in range(3)]
    hi=[max(v[k] for v in verts) for k in range(3)]
    return {
        "stored_vertices":len(verts),"unique_vertices":len(welded),"triangles":len(tris),
        "bbox_min":lo,"bbox_max":hi,"dimensions":[hi[k]-lo[k] for k in range(3)],
        "signed_volume":volume,
        "watertight_after_welding":all(c==2 for c in edges.values()),
        "consistent_winding_after_welding":all(directed[(y,x)]==c for (x,y),c in directed.items()),
        "degenerate_triangles":degenerate,
        "euler_characteristic":len(welded)-len(edges)+len(tris)
    }

def verify(p):
    p=Path(p); assert p.is_file() and p.stat().st_size>0
    ext=p.suffix.lower()
    d={"path":str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p),"bytes":p.stat().st_size,"sha256":sha(p)}
    parsers={".glb":glb,".stl":stl,".obj":obj,".3mf":threemf}
    if ext in parsers:
        v,t,extra=parsers[ext](p)
        d.update(mesh_stats(v,t)); d.update(extra)
    elif ext==".step":
        s=p.read_text()
        assert s.startswith("ISO-10303-21;") and s.rstrip().endswith("END-ISO-10303-21;")
        counts=Counter(re.findall(r"=\s*([A-Z_0-9]+)\(",s))
        d.update({"structural_check":"STEP header/end markers and entity counts; no independent CAD kernel validation",
                  "entity_counts":{k:counts[k] for k in ["MANIFOLD_SOLID_BREP","CLOSED_SHELL","ADVANCED_FACE","CYLINDRICAL_SURFACE","PLANE","VERTEX_POINT"]}})
    elif ext==".blend":
        b=p.read_bytes()
        d["header_hex"]=b[:12].hex()
    return d

if __name__=="__main__":
    paths=[Path(x).resolve() for x in sys.argv[1:]] or sorted(p for p in (ROOT/"artifacts").iterdir() if p.suffix in [".glb",".stl",".obj",".3mf",".step",".blend"])
    res={p.name:verify(p) for p in paths}
    if len(sys.argv)==1:
        (ROOT/"results/artifacts.json").write_text(json.dumps(res,indent=2))
    print(json.dumps(res,indent=2))

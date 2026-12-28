import bpy, bmesh, sys, time, json, statistics
from mathutils import Matrix

args = sys.argv[sys.argv.index("--")+1:]
out = args[0]
mode = args[1] if len(args)>1 else "flange"
solver = args[2] if len(args)>2 else "MANIFOLD"

def make_obj(name, bm):
    mesh=bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    o=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(o)
    return o

def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bm=bmesh.new()
    bmesh.ops.create_cube(bm,size=1.0,matrix=Matrix.Diagonal((4.0,2.0,0.4,1.0)))
    base=make_obj("flange",bm)
    holes=[(0.5,0,0)]+[(0.25,x,y) for x in (-1.4,1.4) for y in (-0.5,0.5)]
    bm=bmesh.new()
    for r,x,y in holes:
        bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=32,
                              radius1=r,radius2=r,depth=1.0,matrix=Matrix.Translation((x,y,0)))
    cutter=make_obj("cutter",bm)
    mod=base.modifiers.new(name="Bool",type="BOOLEAN")
    mod.operation="DIFFERENCE"
    mod.solver=solver
    mod.object=cutter
    bpy.context.view_layer.objects.active=base
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter,do_unlink=True)
    mat=bpy.data.materials.new("brushed_steel")
    mat.use_nodes=True
    bsdf=mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value=(0.55,0.68,0.85,1)
    bsdf.inputs["Metallic"].default_value=0.9
    bsdf.inputs["Roughness"].default_value=0.25
    base.data.materials.append(mat)
    bpy.ops.export_scene.gltf(filepath=out,export_format="GLB",export_yup=True)

if mode=="persistent":
    times=[]
    for i in range(12):
        t=time.perf_counter_ns()
        build(out)
        dt=(time.perf_counter_ns()-t)/1e6
        if i>=1: times.append(dt)
    print("PERSISTENT_RESULT="+json.dumps({"runs_ms":times,"median_ms":statistics.median(times)}))
elif mode=="import":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=out)
    result=[]
    for o in bpy.context.scene.objects:
        if o.type=="MESH":
            bm=bmesh.new(); bm.from_mesh(o.data)
            bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6)
            tris=bm.calc_loop_triangles()
            result.append({"name":o.name,"vertices_welded":len(bm.verts),"triangles":len(tris),
                           "non_manifold_edges":sum(not e.is_manifold for e in bm.edges),
                           "volume":bm.calc_volume(),"dimensions":list(o.dimensions)})
            bm.free()
    print("IMPORT_RESULT="+json.dumps(result))
else:
    t=time.perf_counter_ns()
    build(out)
    print("INTERNAL_MS="+str((time.perf_counter_ns()-t)/1e6))

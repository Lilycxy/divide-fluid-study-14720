"""Check the open Divide.blend. Blender 4.5 LTS, no add-ons. Prints JSON and restores the active frame.
    blender --factory-startup --disable-autoexec -b Divide.blend --python-exit-code 1 -P inspect_flow.py
"""
from pathlib import Path
from math import degrees
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from statistics import median
import bpy,sys,json,hashlib,gzip,struct
import numpy as np

def signature(filename):
    with filename.open('rb')as f:
        h=hashlib.sha256()
        for piece in iter(lambda:f.read(1<<20),b''):h.update(piece)
        return h.hexdigest()
def caliper(mesh,transform):
    """Fixed 13 x 19 vertical probes in each tank. This is a free-surface proxy, not litres."""
    points=[transform@pt.co for pt in mesh.vertices]
    surface=BVHTree.FromPolygons(points,[tuple(f.vertices)for f in mesh.polygons],all_triangles=True)
    out={}
    for key,sign in (('A',-1),('B',1)):
        dz=[]
        for ix in range(-6,7):
            for iy in range(-9,10):
                x=.422*sign+.030*ix
                y=-.198+.033*iy
                hit=surface.ray_cast(Vector((x,y,.447)),Vector((0,0,-1)),.328)[0]
                dz.append(0.0 if hit is None else max(0.,1000*(hit.z-.119)))
        out[key]={'mean_mm':round(sum(dz)/len(dz),4),'median_mm':round(median(dz),4),
                  'covered':sum(v>0 for v in dz),'count':len(dz)}
    a,b=out['A']['mean_mm'],out['B']['mean_mm']
    out['share_A']=round(a/(a+b),6)if a+b>.01 else None
    return out
def inspect():
    data=bpy.data;ctx=bpy.context;s=ctx.scene
    original=s.frame_current
    directory=Path(data.filepath).resolve().parent
    domain=data.objects['FLIP | two outlets']
    knob=data.objects['02 / Separator offset']
    pitch=data.objects['01 / Tip angle']
    wedge=data.objects['Knife | split crest']
    feed=data.objects['Charge | initial volume']
    solver=domain.modifiers['Native liquid'].domain_settings
    cache=Path(bpy.path.abspath(solver.cache_directory)).resolve()
    assert solver.cache_directory=='//bake' and cache==directory/'bake'
    assert solver.domain_type=='LIQUID' and solver.simulation_method=='FLIP' and solver.use_mesh
    assert solver.cache_type=='MODULAR' and solver.has_cache_baked_data and solver.has_cache_baked_mesh
    assert not data.libraries and not any(t.source in {'FILE','SEQUENCE','MOVIE'} and not t.packed_file for t in data.images)
    assert feed.modifiers['Initial water'].flow_settings.flow_behavior=='GEOMETRY'
    assert pitch.animation_data and data.objects['Source | enamel scoop'].parent==pitch
    assert wedge.parent==knob and knob.constraints['Travel | 190 mm'].use_max_x
    colliders=[o for o in data.objects if any(m.type=='FLUID' and m.fluid_type=='EFFECTOR' for m in o.modifiers)]
    assert len(colliders)==9
    assert (s.frame_start,s.frame_end,s.render.fps,s.render.fps_base)==(1,132,24,1.)
    assert (solver.resolution_max,solver.mesh_scale)==(76,2)
    assert len(data.cameras)>=5 and len(data.materials)>=16
    assert data.objects['Readout | pointer slave'].constraints['Follow source angle'].target==pitch
    files=sorted((p for p in cache.rglob('*') if p.is_file()),key=lambda p:p.relative_to(cache).as_posix().casefold())
    tree=hashlib.sha256()
    for p in files:
        assert not p.is_symlink()and cache in p.resolve().parents
        tree.update(p.relative_to(cache).as_posix().encode()+b'\n')
        tree.update(bytes.fromhex(signature(p)))
    assert len(files)==1848
    checks=[];counts=[];faces=[];trace=[];poses=[];digest=hashlib.sha256()
    keys=(1,9,28,61,79,86,124,132)
    first=None
    try:
        for f in range(1,133):
            s.frame_set(f)
            assert (cache/'data'/('phi_%04d.uni'%f)).is_file()
            obj=domain.evaluated_get(ctx.evaluated_depsgraph_get())
            mesh=obj.data;n=len(mesh.vertices);nt=len(mesh.polygons)
            assert n>90 and nt>148 and len(mesh.loops)==3*nt,(f,n,nt)
            coords=np.empty(n*3,dtype=np.float32)
            mesh.vertices.foreach_get('co',coords)
            assert np.isfinite(coords).all()
            digest.update(coords.tobytes())
            # Compare the actual, evaluated surface to its own frame file.
            path=cache/'mesh'/('fluid_mesh_%04d.bobj.gz'%f)
            with gzip.open(path,'rb')as file:
                expected=struct.unpack('<i',file.read(4))[0]
                source=np.frombuffer(file.read(expected*12),dtype='<f4')
            assert n==expected and len(source)==len(coords),(f,n,expected)
            # BOBJ stores the centered mesh in units of the longest edge of this unscaled domain.
            extent=max(max(v.co[i]for v in domain.data.vertices)-min(v.co[i]for v in domain.data.vertices)for i in range(3))
            assert abs(extent-2.060)<.00001
            delta=float(np.abs(source*extent-coords).max())
            assert delta<.00005,(f,delta)
            counts.append(n);faces.append(nt)
            world_z=coords[2::3]*obj.matrix_world[2][2]+obj.matrix_world[2][3]
            if first is None and float(world_z.min())<1.03:first=f
            trace.append([f,n,nt,round(float(world_z.min()),5),round(float(world_z.max()),5)])
            if f in keys:poses.append(round(degrees(pitch.rotation_euler.x),3))
            if f in (1,47,62,72,84,96,108,120,124,128,132):
                checks.append(dict(frame=f,**caliper(mesh,obj.matrix_world)))
        assert poses==[0,0,28,94,113,113,0,0],poses
        assert first and 25<first<83 and checks[0]['share_A'] is None
        assert checks[-1]['share_A'] is not None
        # Jump across the cache backward, then forward. History must not affect the result.
        for f in (72,1,132,84,47):
            s.frame_set(f);state=domain.evaluated_get(ctx.evaluated_depsgraph_get()).data
            assert (len(state.vertices),len(state.polygons))==(counts[f-1],faces[f-1])
        return {
          'blender':bpy.app.version_string,'source_sha256':signature(Path(data.filepath)),
          'objects':len(data.objects),'materials':len(data.materials),'cameras':sorted(x.name for x in data.objects if x.type=='CAMERA'),
          'colliders':sorted(g.name for g in colliders),'cache_files':len(files),'cache_sha256':tree.hexdigest(),
          'frame_count':len(counts),'fps':s.render.fps,'first_below_1030mm':first,'offset_mm':round(knob.location.x*1000,3),
          'angle_at_keys_deg':poses,'angle_frames':keys,'min_vertices':min(counts),'max_vertices':max(counts),
          'max_triangles':max(faces),'mesh_position_sha256':digest.hexdigest(),
          'probes':checks,'trace_header':['frame','vertices','triangles','min_z_m','max_z_m'],'trace':trace
        }
    finally:
        s.frame_set(original)
if __name__=='__main__':
    report=inspect()
    print(json.dumps({k:v for k,v in report.items() if k!='trace'},ensure_ascii=False,indent=2))

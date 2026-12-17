"""Non-destructive fitted-garment surface revision. Preserve rest rig, weights and clips.
Designed for V8/V10 contiguous GLB accessors. Fit and production approval stay pending.
"""
import io, json, struct, hashlib, sys
from pathlib import Path
import numpy as np
from PIL import Image
def load(p):
    b=p.read_bytes(); magic,v,n,l=struct.unpack_from('<4sIII',b)
    assert (magic,v,n)==(b'glTF',2,len(b))
    return json.loads(b[20:20+l]),bytearray(b[28+l:])
def write(p,j,data):
    j['buffers'][0]['byteLength']=len(data)
    s=json.dumps(j,separators=(',',':')).encode();s+=b' '*(-len(s)%4)
    p.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(s)+len(data),len(s),b'JSON')+s+struct.pack('<I4s',len(data),b'BIN\0')+data)
def array(j,data,i):
    a=j['accessors'][i];v=j['bufferViews'][a['bufferView']]
    width={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
    dtype={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']]
    assert 'byteStride' not in v
    return np.frombuffer(data,dtype=dtype,count=width*a['count'],offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,width).copy()
def png_texture(j,data,img):
    b=io.BytesIO();Image.fromarray(img.astype('uint8')).save(b,format='PNG')
    raw=b.getvalue();view=len(j['bufferViews']);j['bufferViews'].append(dict(buffer=0,byteOffset=len(data),byteLength=len(raw)));data.extend(raw+b'\0'*(-len(raw)%4))
    source=len(j['images']);j['images'].append(dict(bufferView=view,mimeType='image/png'))
    i=len(j['textures']);j['textures'].append(dict(source=source));return i
def revision(src,dst):
    j,data=load(src);orig=bytes(data)
    # Tangent-space woven warp/weft relief, periodic by construction to avoid texture seams.
    y,x=np.mgrid[:384,:384];u=x/384;v=y/384
    seed=int(src.name[4:7]);freq=48 if seed in (2,3,4) else 64
    a=2*np.pi*freq*u;b=2*np.pi*freq*v
    h=.6*np.cos(a)*(.75+.25*np.cos(b/2))+.6*np.cos(b)*(.75-.25*np.cos(a/2))
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*.5;dy=(np.roll(h,-1,0)-np.roll(h,1,0))*.5
    norm=np.stack([-dx,-dy,np.ones_like(h)*2.3],axis=2);norm/=np.linalg.norm(norm,axis=2,keepdims=True)
    normal=png_texture(j,data,np.rint((norm*.5+.5)*255))
    # Per-texel roughness variation; blue channel zero: dielectric cloth.
    rough=np.clip(218+12*np.cos(a)*np.cos(b),0,255)
    orm=np.stack([np.full_like(rough,255),rough,np.zeros_like(rough)],axis=2)
    rough_tex=png_texture(j,data,orm)
    for m in j['materials']:
        p=m['pbrMetallicRoughness'];p['metallicFactor']=0;p['roughnessFactor']=.98 if 'edging' not in m['name'].lower() else .84
        p['metallicRoughnessTexture']={'index':rough_tex}
        m['normalTexture']={'index':normal,'scale':.42 if 'edging' not in m['name'].lower() else .25}
    # Add restrained secondary drape creases to existing panels. Keep borders
    # anchored and skin attributes unchanged; no claim of collision-free fit.
    def replace_vec3(i, values, bounds=False):
        a=j['accessors'][i].copy();raw=np.asarray(values,dtype='<f4').tobytes()
        a['bufferView']=len(j['bufferViews']);a.pop('byteOffset',None)
        j['bufferViews'].append(dict(buffer=0,byteOffset=len(data),byteLength=len(raw)))
        data.extend(raw);a['min']=np.min(values,axis=0).tolist();a['max']=np.max(values,axis=0).tolist()
        if not bounds:a.pop('min',None);a.pop('max',None)
        j['accessors'].append(a);return len(j['accessors'])-1
    changes=[]
    for mesh in j['meshes']:
        for q in mesh['primitives']:
            at=q['attributes'];vtx=array(j,data,at['POSITION']);nr=array(j,data,at['NORMAL'])
            if q['material'] not in (0,3) or len(vtx)<1000:continue
            xx,yy,zz=vtx.T
            # Use world-space continuous field: duplicate vertices along UV seams
            # receive the same displacement. Tiny taper keeps hems in place.
            t=(yy-yy.min())/max(float(np.ptp(yy)),1e-6)
            fade=np.sin(np.pi*t)**2
            theta=np.arctan2(zz,xx)
            amp=(.00125 if seed<=4 else .00065)*fade
            crease=amp*np.sin(9*theta+yy*15)*np.cos(yy*8+theta*2)
            shift=np.stack([np.cos(theta)*crease,np.zeros_like(crease),np.sin(theta)*crease],axis=1)
            if seed==5:shift=np.stack([np.zeros_like(crease),np.zeros_like(crease),amp*np.sin(xx*95+yy*9)],axis=1)
            nv=vtx+shift
            f=array(j,data,q['indices']).reshape(-1,3)
            cross=np.cross(nv[f[:,1]]-nv[f[:,0]],nv[f[:,2]]-nv[f[:,0]])
            out=np.zeros_like(nr)
            for k in range(3):np.add.at(out,f[:,k],cross)
            lens=np.linalg.norm(out,axis=1,keepdims=True);out=np.where(lens>1e-12,out/np.maximum(lens,1e-12),nr)
            out=np.where((out*nr).sum(1)[:,None]<0,-out,out)
            # Preserve original hard-edge intent by blending normals; no weld
            # of skin attributes across coincident opposite-facing shell faces.
            out=.65*nr+.35*out;out/=np.maximum(np.linalg.norm(out,axis=1,keepdims=True),1e-12)
            at['POSITION']=replace_vec3(at['POSITION'],nv,True);at['NORMAL']=replace_vec3(at['NORMAL'],out)
            changes.append(dict(vertices=len(vtx),max_displacement_m=float(np.max(np.linalg.norm(shift,axis=1)))))
    assert changes
    assert bytes(data[:len(orig)])==orig
    j['asset'].setdefault('extras',{}).update(v11_surface='Seam-periodic woven normal and roughness maps; secondary creases under 1.25 mm; skin and clips preserved',hero='PENDING',fit='PENDING')
    dst.parent.mkdir(exist_ok=True);write(dst,j,data)
    k,new=load(dst)
    assert bytes(new[:len(orig)])==orig
    stats=[]
    for mesh in k['meshes']:
        for q in mesh['primitives']:
            at=q['attributes'];w=array(k,new,at['WEIGHTS_0']);jj=array(k,new,at['JOINTS_0'])
            assert np.isfinite(w).all() and w.min()>=0 and jj.max()<len(k['skins'][0]['joints'])
            assert np.max(abs(w.sum(1)-1))<.002
            stats.append(dict(vertices=len(w),max_weight_error=float(np.max(abs(w.sum(1)-1)))))
    print(json.dumps(dict(id=src.stem,joints=len(k['skins'][0]['joints']),clips=[a['name'] for a in k['animations']],original_binary_prefix_preserved=True,normal_map='384x384 tileable woven',roughness='384x384 dielectric fabric',primitives=stats,geometry_changes=changes)))
if __name__=='__main__':
    for name in sys.argv[1:]:
        p=next(Path('Clothing').rglob(name+'.glb'))
        revision(p,Path('out10')/p.name)

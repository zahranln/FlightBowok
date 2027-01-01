# F-22 dari koleksi bohmerang (CC BY 4.0) -> jet.glb: dipisah, dicat ulang, sirip dan api dibuat bisa gerak
import os,json,struct,io,numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter as blur,distance_transform_edt as edt
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components as cc
from load import load
from sirip import potong
d=load();OZ=1.8
F={}
for k,(P,N,U,I) in d.items():
    p=P[I].astype(float);p[...,2]-=OZ;F[k]=(p,N[I].astype(float))
p,n=F[58];_,w=np.unique(np.round(p.reshape(-1,3),3),axis=0,return_inverse=True);J=w.reshape(-1,3);m=J.max()+1
_,l=cc(coo_matrix((np.ones(len(J)*2),(np.r_[J[:,0],J[:,1]],np.r_[J[:,1],J[:,2]])),(m,m)),False);L=l[J[:,0]]
def comp(x0,x1):
    for q in np.unique(L):
        v=p[L==q].reshape(-1,3)
        if np.allclose([v[:,0].min(),v[:,0].max()],[x0,x1],atol=.03) and v[:,2].min()<-6.5:return L==q
A,B=comp(1.89,4.39),comp(-4.39,-1.89);body=~(A|B)
parts={'body':(np.concatenate([p[body],F[59][0]]),np.concatenate([n[body],F[59][1]])),'stabL':(p[A],n[A]),'stabR':(p[B],n[B])}
# --- cat: atlas 2048, 100px/m. kiri = tampak atas, kanan = tampak samping
S=100;H=2048;Z0=-7.6
def uvof(p,n):
    fn=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);fn/=np.linalg.norm(fn,axis=1,keepdims=True)+1e-9
    side=np.abs(fn[:,0])>.72
    top=np.stack([(p[...,0]+7)*S,(p[...,2]-Z0)*S],-1);sd=np.stack([1440+(p[...,1]+1.5)*S,(p[...,2]-Z0)*S],-1)
    return np.where(side[:,None,None],sd,top),side
rng=np.random.default_rng(22)
mask=Image.new('L',(H,H));md=ImageDraw.Draw(mask);lines=Image.new('L',(H*2,H*2));ld=ImageDraw.Draw(lines);dark=Image.new('L',(H,H));dd=ImageDraw.Draw(dark)
for q,(P,N) in parts.items():
    uv,side=uvof(P,N)
    for t,s in zip(uv,side):md.polygon([tuple(a) for a in t],fill=255)
    fn=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]);fn/=np.linalg.norm(fn,axis=1,keepdims=True)+1e-9
    e={}
    key=np.round(P,3)
    for i in range(len(P)):
        for a,b in((0,1),(1,2),(2,0)):
            e.setdefault(tuple(sorted((tuple(key[i,a]),tuple(key[i,b])))),[]).append((i,a,b))
    for v in e.values():
        if len(v)==1 or abs(fn[v[0][0]]@fn[v[1][0]])<.93:
            for i,a,b in v:
              if fn[i,1]>-.2:ld.line([tuple(uv[i,a]*2),tuple(uv[i,b]*2)],fill=130,width=2)
M=np.array(mask)>0
no=blur(rng.standard_normal((H,H)),(95,70),mode='wrap');no/=no.std()
c=1/(1+np.exp(-(no-.15)*14))[...,None]
img=np.array([112,119,126.])*(1-c)+np.array([78,85,93.])*c
band=(edt(M)<16)&M;img[blur(band.astype(float),1)>.5]=[96,102,108]
gr=blur(rng.standard_normal((H,H)),(26,2));img*=(1+.022*gr/gr.std())[...,None]
im=Image.fromarray(np.clip(img,0,255).astype('uint8'));dr=ImageDraw.Draw(im,'RGBA')
def T(x,z):return((x+7)*S,(z-Z0)*S)
for s in(1,-1): # garis panel gigi gergaji
    for zc in(6.5,3.6,.4,-2.4):
        dr.line([T(s*x,zc+(.12 if i%2 else -.12)) for i,x in enumerate(np.arange(0,1.7,.24))],fill=(50,56,62,120),width=2)
    dr.line([T(s*1.0,5.5),T(s*1.0,-4)],fill=(50,56,62,90),width=2)
    for o in(.7,1.5):dr.line([T(s*2.3,2.3-o),T(s*6.2,-1.4-o*.5)],fill=(50,56,62,80),width=2)
    for x in(3.3,4.7):dr.line([T(s*x,1.6-(x-2.3)*.95),T(s*x,-2.8)],fill=(50,56,62,80),width=2)
ln=np.array(lines.resize((H,H),Image.LANCZOS)).astype(float)[...,None]/255
out=np.array(im).astype(float)*(1-.6*ln)
tex=io.BytesIO();Image.fromarray(np.clip(out,0,255).astype('uint8')).save(tex,'JPEG',quality=86)
# --- tulis GLB
bin=bytearray();V=[];AC=[]
def view(b,t=None):
    while len(bin)%4:bin.append(0)
    V.append({'buffer':0,'byteOffset':len(bin),'byteLength':len(b),**({'target':t} if t else{})});bin.extend(b);return len(V)-1
def acc(a,ct,ty,t):
    x={'bufferView':view(a.tobytes(),t),'componentType':ct,'count':len(a),'type':ty}
    if ty=='VEC3':x['min'],x['max']=a.min(0).tolist(),a.max(0).tolist()
    AC.append(x);return len(AC)-1
def mesh(name,p,n,mat,uv=None,col=None):
    p=p.reshape(-1,3);r=[p] if n is None else [p,n.reshape(-1,3)]
    if uv is not None:r.append(uv.reshape(-1,2))
    if col is not None:r.append(col.reshape(-1,4))
    u,i=np.unique(np.concatenate(r,1).astype('f4').round(4),axis=0,return_inverse=True);at={'POSITION':acc(u[:,:3].copy(),5126,'VEC3',34962)};o=3
    if n is not None:at['NORMAL']=acc(u[:,3:6].copy(),5126,'VEC3',34962);o=6
    if uv is not None:at['TEXCOORD_0']=acc(u[:,o:o+2].copy(),5126,'VEC2',34962);o+=2
    if col is not None:at['COLOR_0']=acc(u[:,o:o+4].copy(),5126,'VEC4',34962)
    return{'name':name,'mesh':{'primitives':[{'attributes':at,'indices':acc(i.ravel().astype('u4'),5125,'SCALAR',34963),'material':mat}]}}
nodes=[]
# nosel: muka belakang di antara dua mesin, dicat logam gelap
P,N=parts['body'];c0=P.mean(1);noz=(c0[:,2]<-4.55)&(np.abs(c0[:,0])<1.25)&(np.abs(c0[:,0])>.2)
for q,(P,N) in parts.items():
    uv=uvof(P,N)[0]/H;piv=np.zeros(3)
    if q!='body':piv=np.array([1.9 if q=='stabL' else -1.9,.07,-4.9])
    k=~noz if q=='body' else slice(None);x=mesh(q,(P-piv)[k],N[k],0,uv=uv[k])
    if q!='body':x['translation']=piv.tolist()
    nodes.append(x)
P,N=parts['body'];nodes.append(mesh('nozzle',P[noz],N[noz],1))
for q,k,mt in(('canopy',61,2),('cockpit',63,3),('glass',65,4),('gearUp',67,5),('gearDown',69,6)):nodes.append(mesh(q,F[k][0],F[k][1],mt))
def flame(r,L,c0,c1):
    tr=[];co=[];n=20;R=7;rad=lambda t:r*(1+.25*np.sin(t*3.14))*(1-t)**.7
    for i in range(R):
        for j in range(n):
            q=lambda a,b:([rad(a/R)*1.15*np.cos(b*2*np.pi/n),rad(a/R)*.8*np.sin(b*2*np.pi/n),-a/R*L],[*(np.array(c0[:3])*(1-a/R)+np.array(c1[:3])*a/R),c0[3]*(1-a/R)**1.3])
            a,b,c,e=q(i,j),q(i,j+1),q(i+1,j),q(i+1,j+1)
            for z in((a,c,b),(b,c,e)):tr.append([v[0] for v in z]);co.append([v[1] for v in z])
    return np.array(tr),np.array(co)
f1,g1=flame(.40,5.5,[.25,.35,1,.55],[1,.25,.05,0]);f2,g2=flame(.24,3.2,[1,.8,.5,.95],[.3,.45,1,0])
for s,q in((.62,'flameL'),(-.62,'flameR')):
    x=mesh(q,np.concatenate([f1,f2]),None,7,col=np.concatenate([g1,g2]));x["translation"]=[s,.1,-5.0];nodes.append(x)
pbr=lambda c,m,r,**k:{'pbrMetallicRoughness':{'baseColorFactor':c,'metallicFactor':m,'roughnessFactor':r},'doubleSided':True,**k}
mats=[pbr([1,1,1,1],.25,.5),pbr([.1,.1,.11,1],.8,.4),pbr([.55,.36,.1,.62],.85,.08,alphaMode='BLEND'),pbr([.035,.04,.045,1],.1,.8),pbr([.6,.7,.65,1],.2,.2),pbr([.3,.32,.34,1],.2,.5),pbr([.62,.64,.65,1],.3,.45),{**pbr([1,1,1,1],0,1,alphaMode='BLEND'),'extensions':{'KHR_materials_unlit':{}}}]
mats[0]['pbrMetallicRoughness']['baseColorTexture']={'index':0}
ms=[x.pop('mesh') for x in nodes]
for i,x in enumerate(nodes):x['mesh']=i
iv=view(tex.getvalue())
while len(bin)%4:bin.append(0)
g={'asset':{'version':'2.0','copyright':'F-22 oleh bohmerang, CC BY 4.0, dipisah dan dicat ulang'},'extensionsUsed':['KHR_materials_unlit'],'scene':0,'scenes':[{'nodes':list(range(len(nodes)))}],'nodes':nodes,'meshes':ms,'materials':mats,'accessors':AC,'bufferViews':V,'buffers':[{'byteLength':len(bin)}],'images':[{'bufferView':iv,'mimeType':'image/jpeg'}],'samplers':[{'minFilter':9987,'magFilter':9729}],'textures':[{'source':0,'sampler':0}]}
j=json.dumps(g).encode();j+=b' '*(-len(j)%4)
open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','src','jet.glb'),'wb').write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(bin))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(bin),b'BIN\0')+bin)
print(len(bin)/1e6,'MB nozzle faces',noz.sum())
potong('jet')

# F-22 dari koleksi bohmerang (CC BY 4.0) -> jet.glb: dipisah, dicat ulang, sirip dan api dibuat bisa gerak
import os,json,struct,io,numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter as blur,distance_transform_edt as edt,label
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
# --- cat: atlas 4096, 200px/m. kiri = tampak atas, kanan = tampak samping
S=200;H=4096;Z0=-7.6
def uvof(p,n):
    fn=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);fn/=np.linalg.norm(fn,axis=1,keepdims=True)+1e-9
    side=np.abs(fn[:,0])>.72
    top=np.stack([(p[...,0]+7)*S,(p[...,2]-Z0)*S],-1);sd=np.stack([(14.4+p[...,1]+1.5)*S,(p[...,2]-Z0)*S],-1)
    return np.where(side[:,None,None],sd,top),side
rng=np.random.default_rng(22)
def noise(sz,sx):r=blur(rng.standard_normal((H//4,H//4)),(sz*S/4,sx*S/4),mode='wrap');return np.array(Image.fromarray((r/r.std()).astype('f4')).resize((H,H),Image.BICUBIC)) # ukuran bercak dalam meter
# kulit luar: muka paling atas (atau paling samping) di tiap piksel, supaya rangka di dalam tidak ikut tergambar
P0=np.concatenate([P for P,_ in parts.values()]);uv0,sd0=uvof(P0,None);dep=np.where(sd0[:,None],np.abs(P0[...,0]),P0[...,1])
top=np.full((H//4,H//4),-9.,'f4');ti=Image.fromarray(top);td=ImageDraw.Draw(ti)
for i in np.argsort(dep.mean(1)):td.polygon([tuple(a/4) for a in uv0[i]],fill=float(dep[i].max()))
top=np.array(ti);skin=lambda q,y:y>top[int(np.clip(q[1]/4,0,H//4-1)),int(np.clip(q[0]/4,0,H//4-1))]-.12
mask=Image.new('L',(H,H));md=ImageDraw.Draw(mask);lines=Image.new('L',(H*2,H*2));ld=ImageDraw.Draw(lines)
for q,(P,N) in parts.items():
    uv,side=uvof(P,N)
    for t in uv:md.polygon([tuple(a) for a in t],fill=255)
    fn=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]);fn/=np.linalg.norm(fn,axis=1,keepdims=True)+1e-9
    e={}
    key=np.round(P,3)
    for i in range(len(P)):
        for a,b in((0,1),(1,2),(2,0)):
            e.setdefault(tuple(sorted((tuple(key[i,a]),tuple(key[i,b])))),[]).append((i,a,b))
    for v in e.values():
        if len(v)==1 or abs(fn[v[0][0]]@fn[v[1][0]])<.93:
            for i,a,b in v:
              mid=(P[i,a]+P[i,b])/2
              if fn[i,1]>-.2 and skin((uv[i,a]+uv[i,b])/2,abs(mid[0]) if side[i] else mid[1]):ld.line([tuple(uv[i,a]*2),tuple(uv[i,b]*2)],fill=150,width=5)
M=np.array(mask)>0
# garis panel dan paku keling, digambar di peta tinggi
pan=Image.new('L',(H,H));pd=ImageDraw.Draw(pan);riv=Image.new('L',(H,H));rd=ImageDraw.Draw(riv)
def T(x,z):return((x+7)*S,(z-Z0)*S)
def panel(pts,rivet=True):
    pd.line(pts,fill=255,width=3,joint='curve')
    for a,b in zip(pts,pts[1:]) if rivet else ():
        a,b=np.array(a),np.array(b);l=np.linalg.norm(b-a);t=(b-a)/(l+1e-9);o=np.array([-t[1],t[0]])*11
        for d in np.arange(9,l-4,18):
            for s in(1,-1):x,y=a+t*d+o*s;rd.ellipse([x-1.7,y-1.7,x+1.7,y+1.7],fill=255)
saw=lambda z,x0,x1,n:[T(x,z+(.1 if i%2 else -.1)) for i,x in enumerate(np.linspace(x0,x1,n))]
for s in(1,-1):
    for z in(6.5,5.1,3.6,2,.4,-1,-2.4,-3.6):panel(saw(z,0,s*1.7,8),False)
    panel([T(s*1.0,5.5),T(s*1.0,-4)]);panel([T(s*.45,3.6),T(s*.45,-3.6)])
    for o in(.1,.7,1.5,2.4,3.3):panel([T(s*2.3,2.3-o),T(s*6.2,-1.4-o*.5)])
    for x in(2.6,3.3,4,4.7,5.5):panel([T(s*x,2.2-(x-2.3)*.936),T(s*x,-1-(x-2.3)*.526)])
    for x in(2.6,3.5,4.3):panel([T(s*x,-5),T(s*x,-7.4)]) # ekor datar
    panel([T(s*1.9,-6.1),T(s*4.4,-6.1)])
for y in(.9,1.6,2.3):panel([((15.9+y)*S,(-7.2-Z0)*S),((15.9+y)*S,(-1.5-Z0)*S)]) # sirip tegak
for z in(-5.6,-4.6,-3.6,-2.6,.5,2,3.5,5,6.5):panel([((15.9-1)*S,(z-Z0)*S),((15.9+3.2)*S,(z-.5-Z0)*S)])
ins=edt(M)>32;pan=np.array(pan)/255.*ins;riv=np.array(riv)/255.*ins;ln=np.array(lines.resize((H,H),Image.LANCZOS))/255.
groove=np.maximum(pan,np.clip(ln*1.6,0,1))*M
# warna: dua abu-abu kamuflase, tiap panel sedikit beda, aus di tepi, jelaga dekat knalpot
c=1/(1+np.exp(-(noise(.95,.7)-.15)*14))[...,None]
img=np.array([116,122,128.])*(1-c)+np.array([80,87,95.])*c
band=(edt(M)<32)&M;img[blur(band.astype(float),2)>.5]=[98,104,110]
lab,k=label(M&(groove<.3));tint=rng.normal(0,.035,k+1);tint[0]=0;tone=tint[lab]
mott=noise(.10,.10)*.018+noise(.012,.012)*.018+noise(.5,.02)*.014
edge=np.clip(blur(groove,5)*2.2,0,1)
zz=Z0+np.arange(H)/S;xx=np.abs(np.arange(H)/S-7)
soot=np.clip((-3.2-zz)/1.8,0,1)[:,None]*np.exp(-(np.clip(xx-1.1,0,9)/.35)**2)[None]*(.75+.12*noise(.35,.04))
img*=((1+tone+mott)*(1-.10*edge)*(1-.45*groove)*(1-.16*riv)*(1-.38*np.clip(soot,0,1)))[...,None]
def jpg(a,q,n=H):
    t=io.BytesIO();x=Image.fromarray(np.clip(a,0,255).astype('uint8'));(x if n==H else x.resize((n,n),Image.LANCZOS)).save(t,'JPEG',quality=q,subsampling=0);return t
tex=jpg(img,84)
# peta timbul (+Y ke atas gambar) dan peta kilap (hijau = kasar, biru = logam)
h=blur(-groove*1.3-riv*.5,1.2)+noise(.25,.25)*.35;gy,gx=np.gradient(h);nz=1/np.sqrt(1+gx*gx+gy*gy)
nrm=jpg(np.stack([-gx*nz,gy*nz,nz],-1)*127.5+127.5,88,2048)
ro=np.clip(.47+tone*1.6+noise(.3,.06)*.035+mott+.15*edge+.25*np.clip(soot,0,1),.25,.9)
mr=jpg(np.stack([ro*0,ro*255,ro*0+.3*255],-1),85,2048)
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
mats=[pbr([1,1,1,1],1,1),pbr([.1,.1,.11,1],.8,.4),pbr([.55,.36,.1,.62],.85,.08,alphaMode='BLEND'),pbr([.035,.04,.045,1],.1,.8),pbr([.6,.7,.65,1],.2,.2),pbr([.3,.32,.34,1],.2,.5),pbr([.62,.64,.65,1],.3,.45),{**pbr([1,1,1,1],0,1,alphaMode='BLEND'),'extensions':{'KHR_materials_unlit':{}}}]
mats[0]['pbrMetallicRoughness'].update(baseColorTexture={'index':0},metallicRoughnessTexture={'index':2});mats[0]['normalTexture']={'index':1}
ms=[x.pop('mesh') for x in nodes]
for i,x in enumerate(nodes):x['mesh']=i
iv=[view(t.getvalue()) for t in(tex,nrm,mr)]
while len(bin)%4:bin.append(0)
g={'asset':{'version':'2.0','copyright':'F-22 oleh bohmerang, CC BY 4.0, dipisah dan dicat ulang'},'extensionsUsed':['KHR_materials_unlit'],'scene':0,'scenes':[{'nodes':list(range(len(nodes)))}],'nodes':nodes,'meshes':ms,'materials':mats,'accessors':AC,'bufferViews':V,'buffers':[{'byteLength':len(bin)}],'images':[{'bufferView':i,'mimeType':'image/jpeg'} for i in iv],'samplers':[{'minFilter':9987,'magFilter':9729}],'textures':[{'source':i,'sampler':0} for i in range(3)]}
j=json.dumps(g).encode();j+=b' '*(-len(j)%4)
open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','src','jet.glb'),'wb').write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(bin))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(bin),b'BIN\0')+bin)
print(len(bin)/1e6,'MB nozzle faces',noz.sum())
potong('jet')

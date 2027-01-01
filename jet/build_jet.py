# F-22 dari koleksi bohmerang (CC BY 4.0) -> jet.glb: dipisah, dicat ulang, sirip dan api dibuat bisa gerak
import os,json,struct,numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components as cc
from load import load
from sirip import potong
from cat import H,lukis,normal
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
S=200;Z0=-7.6
def uvof(p):
    side=np.abs(normal(p)[:,0])>.72
    return np.where(side[:,None,None],np.stack([(15.9+p[...,1])*S,(p[...,2]-Z0)*S],-1),np.stack([(p[...,0]+7)*S,(p[...,2]-Z0)*S],-1))
def garis(panel,M): # garis panel gigi gergaji di badan, menyapu di sayap
    T=lambda x,z:((x+7)*S,(z-Z0)*S);saw=lambda z,x0,x1,n:[T(x,z+(.1 if i%2 else -.1)) for i,x in enumerate(np.linspace(x0,x1,n))]
    for s in(1,-1):
        for z in(6.5,5.1,3.6,2,.4,-1,-2.4,-3.6):panel(saw(z,0,s*1.7,8),False)
        panel([T(s*1.0,5.5),T(s*1.0,-4)]);panel([T(s*.45,3.6),T(s*.45,-3.6)])
        for o in(.1,.7,1.5,2.4,3.3):panel([T(s*2.3,2.3-o),T(s*6.2,-1.4-o*.5)])
        for x in(2.6,3.3,4,4.7,5.5):panel([T(s*x,2.2-(x-2.3)*.936),T(s*x,-1-(x-2.3)*.526)])
        for x in(2.6,3.5,4.3):panel([T(s*x,-5),T(s*x,-7.4)]) # ekor datar
        panel([T(s*1.9,-6.1),T(s*4.4,-6.1)])
    for y in(.9,1.6,2.3):panel([((15.9+y)*S,(-7.2-Z0)*S),((15.9+y)*S,(-1.5-Z0)*S)]) # sirip tegak
    for z in(-5.6,-4.6,-3.6,-2.6,.5,2,3.5,5,6.5):panel([((15.9-1)*S,(z-Z0)*S),((15.9+3.2)*S,(z-.5-Z0)*S)])
TEX=lukis(parts,uvof,S,(116,122,128),(80,87,95),22,garis,((-3.2-Z0)*S,7*S,1.1))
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
    uv=uvof(P)/H;piv=np.zeros(3)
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
iv=[view(t) for t in TEX]
while len(bin)%4:bin.append(0)
g={'asset':{'version':'2.0','copyright':'F-22 oleh bohmerang, CC BY 4.0, dipisah dan dicat ulang'},'extensionsUsed':['KHR_materials_unlit'],'scene':0,'scenes':[{'nodes':list(range(len(nodes)))}],'nodes':nodes,'meshes':ms,'materials':mats,'accessors':AC,'bufferViews':V,'buffers':[{'byteLength':len(bin)}],'images':[{'bufferView':i,'mimeType':'image/jpeg'} for i in iv],'samplers':[{'minFilter':9987,'magFilter':9729}],'textures':[{'source':i,'sampler':0} for i in range(3)]}
j=json.dumps(g).encode();j+=b' '*(-len(j)%4)
open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','src','jet.glb'),'wb').write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(bin))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(bin),b'BIN\0')+bin)
print(len(bin)/1e6,'MB nozzle faces',noz.sum())
potong('jet')

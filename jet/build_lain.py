# F-14, F-16, F-18, F-35 dari koleksi bohmerang (CC BY 4.0) -> src/f14.glb dst. Nama node sama dengan jet.glb (F-22)
import os,json,struct,numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components as cc
from load import load
from sirip import potong
from cat import H,lukis,normal
# node: nomor node di koleksi. stab: batas x sirip belakang kanan (F-35: menyatu dengan badan, dipotong di cut()).
# eng: x, y, z ujung nosel dan jari-jarinya. noz: mulai z berapa dicat logam. cat: warna dasar dan warna bercak. akar: x pangkal sayap, batas garis panel badan dan sayap
JETS={
 'f14':dict(node=dict(body=(4,5),canopy=(7,),cockpit=(9,),glass=(11,),gearUp=(13,),gearDown=(15,)),stab=(2.03,4.93),eng=(1.43,-.4,-5.6,.42),noz=-5.35,cat=((150,155,160),(124,130,137)),akar=2.2),
 'f16':dict(node=dict(body=(30,42),canopy=(32,),cockpit=(34,),glass=(36,),gearUp=(38,),gearDown=(40,)),stab=(1.05,2.76),eng=(0,0,-4.37,.4),noz=-3.95,cat=((138,144,150),(98,106,114)),akar=1.0),
 'f18':dict(node=dict(body=(44,56),canopy=(46,),cockpit=(48,),glass=(50,),gearUp=(52,),gearDown=(54,)),stab=(1.0,3.56),eng=(.48,.14,-5.6,.3),noz=-4.95,cat=((146,151,155),(118,125,131)),akar=1.25),
 'f35':dict(node=dict(body=(71,83),canopy=(73,),cockpit=(75,),glass=(77,),gearUp=(79,),gearDown=(81,)),stab=(1.66,3.99),eng=(0,-.13,-4.0,.42),noz=-3.35,cat=((104,110,116),(92,98,105)),akar=1.75),
}
def pieces(p): # nomor potongan yang saling menempel, per segitiga
    _,w=np.unique(np.round(p.reshape(-1,3),3),axis=0,return_inverse=True);J=w.reshape(-1,3);m=J.max()+1
    return cc(coo_matrix((np.ones(len(J)*2),(np.r_[J[:,0],J[:,1]],np.r_[J[:,1],J[:,2]])),(m,m)),False)[1][J[:,0]]
def wing(p,s,oz): # sayap F-14 kulitnya utuh sampai ke dalam badan, jadi cukup diambil lewat segitiga yang berbagi sisi
    e={};k=np.round(p,4)
    for i,t in enumerate(k):
        for a,b in((0,1),(1,2),(2,0)):e.setdefault(tuple(sorted((tuple(t[a]),tuple(t[b])))),[]).append(i)
    A=np.array([v for v in e.values() if len(v)==2]);L=cc(coo_matrix((np.ones(len(A)),(A[:,0],A[:,1])),(len(p),)*2),False)[1];m=np.zeros(len(p),bool)
    q=p*[s,1,1]+[0,0,oz];lo=np.full((L.max()+1,3),9e9);hi=-lo;np.minimum.at(lo,L,q.min(1));np.maximum.at(hi,L,q.max(1))
    return ((lo>[2.25,.17,-1.5]).all(1)&(hi<[9.8,.46,2.35]).all(1))[L]
def cut(p,n,s,oz): # sirip belakang F-35 menyatu dengan badan: dipotong di garis x = 1,66 m, lalu kedua lubangnya ditutup
    x,y,z=p[...,0]*s,p[...,1],p[...,2]+oz;m=(x.mean(1)>1.67)&(z<-2.53-(x-1.76)*.66).all(1)&(y.max(1)<.2)&(y.min(1)>-.25)
    near=np.abs(x.mean(1)-1.66)<.6;edges=lambda k:{tuple(sorted((tuple(t[a]),tuple(t[b])))) for t in np.round(p[k],3) for a,b in((0,1),(1,2),(2,0))}
    e=np.array(sorted(edges(m&near)&edges(~m&near)));c=e.reshape(-1,3).mean(0);cap=np.concatenate([e,np.broadcast_to(c,(len(e),1,3))],1)
    return m,cap,np.broadcast_to([float(s),0,0],cap.shape)
def garis(T,lo,hi,S,akar,gigi): # garis panel: melintang dan memanjang di badan, mengikuti sapuan di sayap, kisi di sisi
    def f(panel,M):
        xs=np.arange(akar+.15,hi[0]-.3,.05);ujung=[];semua=[]
        for x in xs: # tepi depan dan belakang sayap dicari dari potongan paling depan yang cukup panjang
            k=np.flatnonzero(np.diff(np.r_[0,M[:,int(T(x,0)[0])],0]));k=[(b,a) for a,b in zip(k[::2],k[1::2]) if b-a>.5*S];semua.append(k);ujung.append(k[-1] if k else (np.nan,)*2)
        ujung=np.array(ujung);ada=~np.isnan(ujung[:,0]);xs,ujung=xs[ada],ujung[ada];semua=[k for k in semua if k]
        for s in(1,-1):
            X=lambda x:T(s*x,0)[0]
            for z in np.arange(lo[2]+.6,hi[2]-.5,1.1):panel([(X(x),T(0,z)[1]+(gigi*S if i%2 else 0)) for i,x in enumerate(np.linspace(0,akar,7))],not gigi)
            for x in(.4*akar,.95*akar):panel([T(s*x,lo[2]+.3),T(s*x,hi[2]-2.6)])
            for q in(.14,.4,.66):c=np.polyfit(xs,ujung[:,0]+(ujung[:,1]-ujung[:,0])*q,1);panel([(X(x),np.polyval(c,x)) for x in(akar,hi[0])])
            for x in np.arange(akar+.55,hi[0]-.3,.85):
                for a,b in semua[np.abs(xs-x).argmin()]:panel([(X(x),a),(X(x),b)]) # sayap dan ekor datar
        x0=T(hi[0],0)[0]+8;t=hi[1]-lo[1]
        for y in np.arange(.5,t,.75):panel([(x0+y*S,T(0,lo[2])[1]),(x0+y*S,T(0,hi[2])[1])])
        for z in np.arange(lo[2]+.9,hi[2]-.5,1.1):panel([(x0,T(0,z)[1]),(x0+t*S,T(0,z-.3)[1])])
    return f
def flame(r,L,c0,c1,R=10,n=14):
    rad=lambda t:r*(1-.25*t)*(1-t**3)
    q=lambda i,j:([rad(i/R)*np.cos(j*2*np.pi/n),rad(i/R)*np.sin(j*2*np.pi/n),-i/R*L],[*(np.array(c0[:3])*(1-i/R)+np.array(c1[:3])*i/R),c0[3]*(1-i/R)**1.3])
    t=[z for i in range(R) for j in range(n) for a,b,c,e in[(q(i,j),q(i,j+1),q(i+1,j),q(i+1,j+1))] for z in((a,c,b),(b,c,e))]
    return np.array([[v[0] for v in z] for z in t]),np.array([[v[1] for v in z] for z in t])
pbr=lambda c,m,r,**k:{'pbrMetallicRoughness':{'baseColorFactor':c,'metallicFactor':m,'roughnessFactor':r},'doubleSided':True,**k}
MATS=[pbr([1,1,1,1],1,1),pbr([.1,.1,.11,1],.8,.4),pbr([.3,.34,.36,.4],.6,.08,alphaMode='BLEND'),pbr([.035,.04,.045,1],.1,.8),pbr([.6,.7,.65,1],.2,.2),pbr([.3,.32,.34,1],.2,.5),pbr([.62,.64,.65,1],.3,.45),{**pbr([1,1,1,1],0,1,alphaMode='BLEND'),'extensions':{'KHR_materials_unlit':{}}}]
MATS[0]['pbrMetallicRoughness'].update(baseColorTexture={'index':0},metallicRoughnessTexture={'index':2});MATS[0]['normalTexture']={'index':1}

def build(name,node,stab,eng,noz,cat,akar):
    d=load(ids=sum(node.values(),()));F={k:tuple(np.concatenate([d[i][j][d[i][3]].astype(float) for i in v]) for j in(0,1)) for k,v in node.items()}
    # titik berat tepat di atas roda utama; roda depan dipanjangkan atau dipendekkan supaya sejajar roda utama
    g=F['gearDown'][0];a=np.abs(g[...,0])>.9;low=g[a][:,1].min();oz=g[a][g[a][:,1]<low+.05][:,2].mean()
    if name=='f35':oz+=.3 # sedikit di depan roda
    f=~a&(g[...,2]>2);top=g[f][:,1].min()+.6;g[...,1]+=np.where(f,(low-g[f][:,1].min())*np.clip((-.5-g[...,1])/(-.5-top),0,1),0)
    for p,_ in F.values():p[...,2]-=oz
    p,n=F['body'];body=np.ones(len(p),bool);parts={};piv={}
    L=pieces(p);caps=[]
    if name=='f14':
        for k,s in(('wingL',1),('wingR',-1)):m=wing(p,s,oz);parts[k]=(p[m],n[m]);body&=~m;piv[k]=np.array([s*2.72,.3,1.35-oz]) # engsel aslinya 2,72 m dari garis tengah
    for k,s in(('stabL',1),('stabR',-1)):
        if name=='f35':
            m,c,cn=cut(p,n,s,oz);parts[k]=(np.concatenate([p[m],c]),np.concatenate([n[m],-cn]));caps.append((c,cn));body&=~m;piv[k]=np.array([s*stab[0],c[...,1].mean(),p[m][...,2].min()*.5+p[m][np.abs(p[m][...,0])<1.8][...,2].max()*.5]);continue
        hit=[L==q for q in np.unique(L) if np.allclose(sorted(s*np.array([p[L==q][...,0].min(),p[L==q][...,0].max()])),stab,atol=.03) and np.ptp(p[L==q][...,2])>2]
        assert len(hit)==1,(name,k,len(hit))
        m=hit[0].copy();v=p[m].reshape(-1,3);a0,a1=v.min(0)-.25,v.max(0)+.25;a0[0]+=.35 if s>0 else 0;a1[0]-=.35 if s<0 else 0
        for q in np.unique(L[body]): # batang kecil di ujung sirip ikut bergerak
            w=p[L==q].reshape(-1,3)
            if np.ptp(w,0).max()<.6 and (w>a0).all() and (w<a1).all():m|=L==q
        parts[k]=(p[m],n[m]);body&=~m;v=p[m].reshape(-1,3);r=v[np.abs(v[:,0])<stab[0]+.4]
        piv[k]=np.array([s*stab[0],r[:,1].mean(),(r[:,2].min()+r[:,2].max())/2])
    parts={'body':tuple(np.concatenate([a[body],*(c[i] for c in caps)]) for i,a in enumerate((p,n))),**parts}
    lo,hi=p.reshape(-1,3).min(0),p.reshape(-1,3).max(0);S=min((H-24)/(hi[0]-lo[0]+hi[1]-lo[1]),(H-16)/(hi[2]-lo[2]))
    def uvof(q): # kiri = tampak atas, kanan = tampak samping
        z=(q[...,2]-lo[2])*S+8;side=np.abs(normal(q)[:,0])>.72
        return np.where(side[:,None,None],np.stack([(hi[0]-lo[0]+q[...,1]-lo[1])*S+16,z],-1),np.stack([(q[...,0]-lo[0])*S+8,z],-1))
    bin=bytearray();V=[];AC=[];nodes=[];ms=[]
    def view(b,t=None):
        bin.extend(bytes(-len(bin)%4));V.append({'buffer':0,'byteOffset':len(bin),'byteLength':len(b),**({'target':t} if t else{})});bin.extend(b);return len(V)-1
    def acc(a,ct,ty,t):
        x={'bufferView':view(a.tobytes(),t),'componentType':ct,'count':len(a),'type':ty}
        if ty=='VEC3':x['min'],x['max']=a.min(0).tolist(),a.max(0).tolist()
        AC.append(x);return len(AC)-1
    def mesh(k,at,mat,pos=None): # at: nama atribut -> nilai per titik segitiga
        at={q:v.reshape(-1,v.shape[-1]) for q,v in at.items()};u,i=np.unique(np.concatenate(list(at.values()),1).astype('f4').round(4),axis=0,return_inverse=True);o=0;A={}
        for q,v in at.items():w=v.shape[1];A[q]=acc(u[:,o:o+w].copy(),5126,f'VEC{w}',34962);o+=w
        nodes.append({'name':k,'mesh':len(ms),**({'translation':[float(x) for x in pos]} if pos is not None else{})})
        ms.append({'primitives':[{'attributes':A,'indices':acc(i.ravel().astype('u4'),5125,'SCALAR',34963),'material':mat}]})
    ex,ey,ez,er=eng;ez-=oz
    for k,(P,N) in parts.items():
        z=piv.get(k,np.zeros(3));m=np.zeros(len(P),bool);c=P.mean(1)
        if k=='body':m=(P[...,2].max(1)<noz-oz+.02)&(np.hypot(np.abs(c[:,0])-ex,c[:,1]-ey)<er*1.55);mesh('nozzle',{'POSITION':P[m],'NORMAL':N[m]},1)
        mesh(k,{'POSITION':(P-z)[~m],'NORMAL':N[~m],'TEXCOORD_0':uvof(P)[~m]/H},0,z if k in piv else None)
    for k,mt in(('canopy',2),('cockpit',3),('glass',4),('gearUp',5),('gearDown',6)):mesh(k,dict(zip(('POSITION','NORMAL'),F[k])),mt)
    fl=[flame(er*.95,er*13,[.25,.35,1,.55],[1,.25,.05,0]),flame(er*.57,er*7.6,[1,.8,.5,.95],[.3,.45,1,0])]
    for k,s in(('flameL',1),('flameR',-1))[:2 if ex else 1]:mesh(k,{'POSITION':np.concatenate([f[0] for f in fl]),'COLOR_0':np.concatenate([f[1] for f in fl])},7,[s*ex,ey,ez+.15])
    T=lambda x,z:((x-lo[0])*S+8,(z-lo[2])*S+8);iv=[view(t) for t in lukis(parts,uvof,S,*cat,sum(map(ord,name)),garis(T,lo,hi,S,akar,.1 if name=='f35' else 0),(T(0,noz-oz+1.35)[1],T(0,0)[0],ex+er))];bin.extend(bytes(-len(bin)%4))
    j=json.dumps({'asset':{'version':'2.0','copyright':name.upper()+' oleh bohmerang, CC BY 4.0, dipisah dan dicat ulang'},'extensionsUsed':['KHR_materials_unlit'],'scene':0,'scenes':[{'nodes':list(range(len(nodes)))}],'nodes':nodes,'meshes':ms,'materials':MATS,'accessors':AC,'bufferViews':V,'buffers':[{'byteLength':len(bin)}],'images':[{'bufferView':i,'mimeType':'image/jpeg'} for i in iv],'samplers':[{'minFilter':9987,'magFilter':9729}],'textures':[{'source':i,'sampler':0} for i in range(3)]}).encode();j+=b' '*(-len(j)%4)
    open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','src',name+'.glb'),'wb').write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(bin))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(bin),b'BIN\0')+bin)
    c=F['canopy'][0].reshape(-1,3) # angka untuk JETS di game.html: hg = tinggi titik berat, eye = mata pilot
    print(name,f'{len(bin)/1e6:.1f} MB','hg',round(-low,2),'eye',[round(float(c[:,2].min()*.35+c[:,2].max()*.65),2),round(float(c[:,1].max()-.28),2)],'sirip',{k:v.round(2).tolist() for k,v in piv.items()})
if __name__=='__main__':
    for k,v in JETS.items():build(k,**v);potong(k)

# Cat pesawat untuk mode arcade (arcade/Model/*.glb): UV baru, warna 8192, timbul dan ORM 4096. Bentuk, node, dan segitiganya tetap dari src/*.glb
# Dicat di ruang 3D: tiap piksel tahu letaknya di pesawat, jadi perut, kiri, dan kanan punya gambar sendiri dan sambungan UV tidak kelihatan.
# pakai: python jet/cat_arcade.py [nama...]   butuh numpy scipy pillow opencv-python-headless xatlas trimesh embreex
import sys,os,io,json,struct,numpy as np,cv2,xatlas,trimesh
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter as blur,map_coordinates,distance_transform_edt as edt
from scipy.spatial import cKDTree
HERE=os.path.dirname(os.path.abspath(__file__));SRC=os.path.join(HERE,'..','src');OUT=os.path.join(HERE,'..','arcade','Model')
R=int(os.environ.get('UKURAN',8192));S=320 # S: piksel per meter di gambar pola
HURUF=os.environ.get('HURUF_KOKPIT','/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf')
TIPE={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
satuan=lambda n:n/(np.linalg.norm(n,axis=-1,keepdims=True)+1e-9)
halus=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def buka(f):
    b=open(f,'rb').read();n=struct.unpack('<I',b[12:16])[0];g=json.loads(b[20:20+n]);B=b[28+n:]
    def acc(i):
        a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];c=TIPE[a['type']]
        return np.frombuffer(B,'<u4' if a['componentType']==5125 else '<f4',a['count']*c,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,c)
    return g,acc
def letak(x): # node -> putaran, geseran
    q=x.get('rotation',[0,0,0,1]);return trimesh.transformations.quaternion_matrix([q[3],*q[:3]])[:3,:3],np.array(x.get('translation',[0,0,0]),float)

# --- pola: gambar 2D per arah pandang (atas, bawah, kiri, kanan), ditempel ke pesawat lewat proyeksi
class Pola:
    def __init__(s,lo,hi,seed):
        s.lo,s.hi=lo,hi;s.rng=np.random.default_rng(seed);s.L={}
        for k in('atas','bawah','kiri','kanan'):
            v=0 if k in('atas','bawah') else 1;w,h=int((hi[2]-lo[2]+.4)*S),int((hi[v]-lo[v]+.4)*S)
            s.L[k]=dict(v=v,celah=Image.new('L',(w*2,h*2)),paku=Image.new('L',(w*2,h*2)),nada=Image.new('L',(w,h),128),cap=Image.new('RGBA',(w*2,h*2)))
    def xy(s,k,z,u,f=2):return((z-s.lo[2]+.2)*S*f,(u-s.lo[s.L[k]['v']]+.2)*S*f)
    def garis(s,k,pts,lebar=.009,kuat=255,paku=True):
        q=[s.xy(k,*p) for p in pts];ImageDraw.Draw(s.L[k]['celah']).line(q,fill=kuat,width=max(1,round(lebar*S*2)),joint='curve')
        if paku:
            d=ImageDraw.Draw(s.L[k]['paku']);r=.0035*S*2
            for a,b in zip(q,q[1:]):
                a,b=np.array(a),np.array(b);l=np.linalg.norm(b-a);t=(b-a)/(l+1e-9);o=np.array([-t[1],t[0]])*.028*S*2
                for m in np.arange(.04*S*2,l-.03*S*2,.055*S*2):
                    for g in(1,-1):x,y=a+t*m+o*g;d.ellipse([x-r,y-r,x+r,y+r],fill=255)
    def panel(s,k,q,maks=1.2,gigi=0,paku=True,dalam=.3,celah=True):
        """q: 4 sudut (z,u), dibelah acak jadi panel tak beraturan. gigi: tepi melintang dibuat gergaji (jet siluman)"""
        q=np.array(q,float);B=lambda a,b:(q[0]*(1-a)+q[1]*a)*(1-b)+(q[3]*(1-a)+q[2]*a)*b;la=(np.linalg.norm(q[1]-q[0])+np.linalg.norm(q[2]-q[3]))/2;lb=(np.linalg.norm(q[3]-q[0])+np.linalg.norm(q[2]-q[1]))/2
        def tepi(p,r):
            if not gigi:return[p,r]
            n=max(2,int(np.linalg.norm(r-p)/.35)//2*2);t=(r-p)/n;o=satuan(np.array([-t[1],t[0]]))*gigi;return[p+t*i+(o if i%2 else 0) for i in range(n+1)]
        def belah(a0,a1,b0,b1,d):
            wa,wb=(a1-a0)*la,(b1-b0)*lb
            if max(wa,wb)>maks*s.rng.uniform(.6,1.5) and d<9:
                t=s.rng.uniform(.33,.67)
                if wa*s.rng.uniform(.8,1.25)>wb:m=a0+(a1-a0)*t;belah(a0,m,b0,b1,d+1);belah(m,a1,b0,b1,d+1);e=tepi(B(m,b0),B(m,b1))
                else:m=b0+(b1-b0)*t;belah(a0,a1,b0,m,d+1);belah(a0,a1,m,b1,d+1);e=[B(a0,m),B(a1,m)]
                s.garis(k,e,.009 if d<3 else .006,255 if d<3 else 170,paku and d<4);return
            c=[tuple(s.xy(k,*B(a,b),1)) for a,b in((a0,b0),(a1,b0),(a1,b1),(a0,b1))];ImageDraw.Draw(s.L[k]['nada']).polygon(c,fill=int(np.clip(s.rng.normal(128,26),50,206)))
            if min(wa,wb)>.45 and s.rng.random()<dalam: # tutup kecil di tengah panel
                h=s.rng.uniform(.07,.16);ca,cb=s.rng.uniform(.3,.7,2);a,b=a0+(a1-a0)*ca,b0+(b1-b0)*cb;da,db=h/la,h*s.rng.uniform(.6,1)/lb
                s.garis(k,[B(a-da,b-db),B(a+da,b-db),B(a+da,b+db),B(a-da,b+db),B(a-da,b-db)],.007,210,True)
        belah(0,1,0,1,0)
        if celah:s.garis(k,tepi(B(0,0),B(0,1)),paku=paku);s.garis(k,tepi(B(1,0),B(1,1)),paku=paku);s.garis(k,[B(0,0),B(1,0)],paku=paku);s.garis(k,[B(0,1),B(1,1)],paku=paku)
    def cap(s,k,im,z,u,tinggi,putar=0,maju=None): # im: RGBA. Di gambar pola: kanan = depan, bawah = u makin besar; dibalik supaya terbaca dari luar
        im=im.resize((max(1,round(im.width*tinggi*S*2/im.height)),round(tinggi*S*2)),Image.LANCZOS)
        if putar:im=im.rotate(putar,expand=True,resample=Image.BICUBIC)
        # atas: x ke kiri pesawat; kiri dilihat dari +x: depan ada di kanan pembaca... lihat ARAH
        im=ARAH[k](im);x,y=s.xy(k,z,u);s.L[k]['cap'].alpha_composite(im,(max(0,int(x-im.width/2)),max(0,int(y-im.height/2))))
    def tulis(s,k,t,z,u,tinggi,warna,putar=0,a=255):s.cap(k,tulisan(t,warna,a),z,u,tinggi,putar)
    def siap(s):
        for d in s.L.values():
            w,h=d['nada'].size;e=lambda i:np.asarray(i.resize((w,h),Image.BOX),'f4')/255
            d.update(celah=e(d['celah']),paku=e(d['paku']),nada=np.asarray(d['nada'],'f4')/128-1);d['pita']=(cv2.distanceTransform((d['celah']<.55).astype('u1'),cv2.DIST_L2,5)<.045*S).astype('f4')
            d['cap']=np.asarray(d['cap'].convert('RGBa').resize((w,h),Image.BOX)) # RGBa: warna sudah dikali alpha
    def ambil(s,k,im,P):
        v=s.L[k]['v'];x=((P[:,2]-s.lo[2]+.2)*S-.5).astype('f4');y=((P[:,v]-s.lo[v]+.2)*S-.5).astype('f4');n=len(x);w=8192;h=-(-n//w);x,y=(np.pad(a,(0,w*h-n)).reshape(h,w) for a in(x,y))
        o=cv2.remap(s.L[k][im],x,y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE);o=o.reshape(-1,*o.shape[2:])[:n];return o.astype('f4')/255 if o.dtype==np.uint8 else o
V=Image.Transpose
# tulisan dibaca dengan depan pesawat di kiri (sisi kiri) atau kanan (sisi kanan); dari atas dan bawah dibaca dari belakang, hidung ke atas
ARAH=dict(kanan=lambda i:i.transpose(V.FLIP_TOP_BOTTOM),kiri=lambda i:i.transpose(V.ROTATE_180),
 atas=lambda i:i.transpose(V.TRANSVERSE),bawah=lambda i:i.transpose(V.ROTATE_270))
def tulisan(t,warna,a=255):
    F=ImageFont.truetype(HURUF,160);b=F.getbbox(t);i=Image.new('RGBA',(b[2]-b[0]+8,b[3]-b[1]+8),(*warna,0));ImageDraw.Draw(i).text((4-b[0],4-b[1]),t,font=F,fill=(*warna,a));return i
def bintang(warna,a=255): # lambang bintang dan palang versi samar
    i=Image.new('L',(1240,640));d=ImageDraw.Draw(i);c=(620,320);P=lambda r,o=0:[(c[0]+r*np.sin(q),c[1]-r*np.cos(q)) for q in(np.arange(10)*np.pi/5+o)]
    d.rectangle([40,210,1200,410],fill=255);d.rectangle([65,235,1175,385],fill=0);d.rectangle([65,290,1175,330],fill=255);d.ellipse([c[0]-300,20,c[0]+300,620],fill=255)
    p=P(275);q=P(275*.382);d.polygon([(p if j%2==0 else q)[j] for j in range(10)],fill=0);z=Image.new('RGBA',i.size,(*warna,0));z.putalpha(i.point(lambda v:v*a//255));return z

# --- UV dan peta letak
def bongkar(P,lihat): # segitiga -> uv 0..1 per sudut; yang tidak pernah kelihatan dari luar dikecilkan supaya yang kelihatan dapat piksel lebih banyak
    a=xatlas.Atlas();ids=[]
    for m,k in((lihat,1.),(~lihat,.3)):
        if m.any():v,i=np.unique((P[m]*k).reshape(-1,3).round(4),axis=0,return_inverse=True);a.add_mesh(v.astype('f4'),i.reshape(-1,3).astype('u4'));ids.append(m)
    c=xatlas.ChartOptions();c.max_iterations=3;p=xatlas.PackOptions();p.padding=max(2,R//1365);p.resolution=R;p.bilinear=True;a.generate(c,p);t=a.texels_per_unit
    while a.atlas_count>1 or max(a.width,a.height)>R:t*=.985*min(1,R/max(a.width,a.height));p.resolution=R;p.texels_per_unit=t;a.generate(c,p)
    uv=np.zeros((len(P),3,2))
    for j,m in enumerate(ids):_,i,u=a[j];uv[m]=u[i]*[a.width/R,a.height/R]
    print(f'  uv: {a.chart_count} potongan, {t:.0f} piksel/m, terpakai {a.utilization*100:.0f}%');return uv,t
def raster(uv,at,n): # at: (k,3,c) -> peta (n,n,c) dan nomor segitiga. Piksel tepi ikut diisi supaya sambungan tidak bocor
    o=np.zeros((n,n,at.shape[-1]),'f4');no=np.full((n,n),-1,'i4')
    for i,(t,q) in enumerate(zip(uv*n,at)):
        x0,y0=np.floor(t.min(0)-1).astype(int).clip(0);x1,y1=np.ceil(t.max(0)+1).astype(int).clip(0,n);d=(t[1,1]-t[2,1])*(t[0,0]-t[2,0])+(t[2,0]-t[1,0])*(t[0,1]-t[2,1])
        if abs(d)<1e-9 or x1<=x0 or y1<=y0:continue
        X,Y=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5);a=((t[1,1]-t[2,1])*(X-t[2,0])+(t[2,0]-t[1,0])*(Y-t[2,1]))/d;b=((t[2,1]-t[0,1])*(X-t[2,0])+(t[0,0]-t[2,0])*(Y-t[2,1]))/d;w=np.stack([a,b,1-a-b],-1)
        m=w.min(-1);dalam=m>=-1e-6;L=np.sqrt(((t-np.roll(t,1,0))**2).sum(1).max());pinggir=m*abs(d)/max(L,1e-6)>-.8;N=no[y0:y1,x0:x1];ok=dalam|(pinggir&(N<0))
        o[y0:y1,x0:x1][ok]=w[ok]@q;N[ok]=i
    return o,no
def sinar(M,P,N,n,jauh,seed=1): # bagian langit yang kelihatan dari tiap titik, 0..1
    rng=np.random.default_rng(seed);o=np.zeros(len(P),'f4');a=satuan(np.cross(N,np.where(np.abs(N[:,:1])<.8,[[1.,0,0]],[[0,1.,0]])));b=np.cross(N,a);I=trimesh.ray.ray_pyembree.RayMeshIntersector(M)
    for j in range(n):
        r=np.sqrt((j+rng.random(len(P)))/n);f=rng.random(len(P))*2*np.pi;D=a*(r*np.cos(f))[:,None]+b*(r*np.sin(f))[:,None]+N*np.sqrt(1-r*r)[:,None]
        h=I.intersects_first(P+N*.004,D);k=h>=0
        if jauh and k.any():q=M.triangles[h[k]];t=np.einsum('ij,ij->i',q[:,0]-P[k],M.face_normals[h[k]])/(np.einsum('ij,ij->i',D[k],M.face_normals[h[k]])+1e-12);o[np.flatnonzero(k)]+=np.clip(t/jauh,0,1)**.7
        o[~k]+=1
    return o/n
class Derau: # derau 3D yang bisa diulang
    def __init__(s,seed):
        g=np.random.default_rng(seed).standard_normal((128,128,128)).astype('f4');s.v=blur(g,1.3,mode='wrap');s.v/=s.v.std()
    def __call__(s,P,ukuran,geser=0):return map_coordinates(s.v,(P/np.broadcast_to(ukuran,3)*2.6+geser).T%128,order=1,mode='grid-wrap').astype('f4')
def jpg(a,q):t=io.BytesIO();Image.fromarray(a).save(t,'JPEG',quality=q,subsampling=0 if q>90 else 2);return t.getvalue()

def cat(name):
    J=PESAWAT[name];print(name);g,acc=buka(os.path.join(SRC,name+'.glb'));bag=[];lain=[]
    for i,x in enumerate(g['nodes']):
        r,t=letak(x)
        for j,q in enumerate(g['meshes'][x['mesh']]['primitives']):
            I=acc(q['indices']).reshape(-1,3);p=acc(q['attributes']['POSITION'])@r.T+t
            if q['material']==0 or x['name']=='gearUp':bag.append((i,j,x['name'],p[I],satuan(acc(q['attributes']['NORMAL'])@r.T)[I]))
            elif not x['name'].startswith(('flame','gearDown','canopy','cockpit')):lain.append(p[I])
    P=np.concatenate([b[3] for b in bag]);N=np.concatenate([b[4] for b in bag]);idb=np.concatenate([np.full(len(b[3]),n) for n,b in enumerate(bag)]);nama=[b[2] for b in bag]
    semua=np.concatenate([P,*lain]);M=trimesh.Trimesh(semua.reshape(-1,3),np.arange(len(semua)*3).reshape(-1,3),process=False)
    c=P.mean(1);fn=satuan(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]));fn*=np.sign((fn*N.mean(1)).sum(1,keepdims=True))+(1e-9)
    lihat=sinar(M,c,fn,48,0)>.03;uv,ppm=bongkar(P,lihat)
    # bayangan celah dan tepi tajam dihitung di seperempat ukuran, cukup halus
    r4=R//4;m4,no4=raster(uv,np.concatenate([P,N],-1),r4);k4=no4>=0;p4=m4[k4][:,:3];n4=satuan(m4[k4][:,3:]);ao=np.ones((r4,r4),'f4');ao[k4]=sinar(M,p4,n4,64,1.6)
    e={};key=np.round(P,3)
    for i in range(len(P)):
        for a,b in((0,1),(1,2),(2,0)):e.setdefault(tuple(sorted((tuple(key[i,a]),tuple(key[i,b])))),[]).append(i)
    titik=[];cembung=[]
    for (a,b),v in e.items():
        a,b=np.array(a),np.array(b)
        if len(v)==2 and fn[v[0]]@fn[v[1]]<.86 or len(v)==1:
            n=max(2,int(np.linalg.norm(b-a)/.012));titik.append(a+(b-a)*np.linspace(0,1,n)[:,None]);cembung.append(np.full(n,len(v)==2 and fn[v[0]]@(c[v[1]]-c[v[0]])<0))
    titik,cembung=np.concatenate(titik),np.concatenate(cembung);tepi=np.full((2,r4,r4),.2,'f4')
    for j,m in enumerate((cembung,~cembung)):tepi[j][k4]=np.minimum(cKDTree(titik[m]).query(p4,distance_upper_bound=.2,workers=-1)[0],.2)
    isi=edt(~k4,return_distances=False,return_indices=True);besar=lambda a:cv2.resize(a[tuple(isi)],(R,R),interpolation=cv2.INTER_CUBIC)
    AO,TC,TK=np.clip(besar(ao),0,1),besar(tepi[0]),besar(tepi[1]);del isi
    # pola
    lo,hi=P.reshape(-1,3).min(0),P.reshape(-1,3).max(0);W=Pola(lo,hi,sum(map(ord,name)));J['pola'](W);W.siap();D=Derau(7)
    at,no=raster(uv,np.concatenate([P,N],-1),R);ada=no>=0;ix=np.flatnonzero(ada);warna=np.zeros((R*R,3),'f4');tinggi=np.zeros(R*R,'f4');orm=np.zeros((R*R,2),'f4')
    for s in np.array_split(ix,24):
        a=at.reshape(-1,6)[s];p=a[:,:3];n=satuan(a[:,3:]);samping=np.abs(n[:,0])>J.get('batas',.62);arah=np.where(samping,np.where(n[:,0]>0,2,3),np.where(n[:,1]>0,0,1))
        L={k:np.zeros((len(s),4) if k=='cap' else len(s),'f4') for k in('celah','paku','nada','cap','pita')}
        for j,k in enumerate(('atas','bawah','kiri','kanan')):
            m=arah==j
            if m.any():
                for q in L:L[q][m]=W.ambil(k,q,p[m])
        if 'luar' in J:L['cap'][samping&(np.abs(p[:,0])>J['luar'])&(p[:,1]<.5)]=0 # tulisan badan jangan ikut menempel di gantungan senjata
        batas=halus(.01,.07,np.abs(np.abs(n[:,0])-J.get('batas',.62)));L['celah']*=batas;L['paku']*=batas;L['pita']*=batas # di peralihan atas-samping garisnya bergerigi, jadi dipudarkan
        x=dict(p=p,n=n,ao=AO.ravel()[s],tc=TC.ravel()[s],tk=TK.ravel()[s],D=D,node=np.array(nama,object)[idb[no.ravel()[s]]],**L);w,h,k,l=J['cat'](x);warna[s]=w;tinggi[s]=h;orm[s]=np.stack([k,l],-1)
    del at
    isi=edt(~ada,return_distances=False,return_indices=True);t=tuple(isi);warna=warna.reshape(R,R,3)[t];tinggi=tinggi.reshape(R,R)[t];orm=orm.reshape(R,R,2)[t];del isi,t
    gy,gx=np.gradient(tinggi*ppm);m=~ada;gx[m]=gy[m]=0;n=np.stack([-gx,gy,np.ones_like(gx)],-1);n=satuan(cv2.resize(n,(R//2,R//2),interpolation=cv2.INTER_AREA))
    O=cv2.resize(np.dstack([AO,orm]).astype('f4'),(R//2,R//2),interpolation=cv2.INTER_AREA);b8=lambda a:np.clip(a*255+.5,0,255).astype('u1')
    gambar=[jpg(b8(warna),90),jpg(b8(n*.5+.5),93),jpg(b8(O),90)]
    # tulis GLB: node dan segitiga lama, UV dan gambar baru
    bin=bytearray();V=[];AC=[]
    def view(b,t=None):
        bin.extend(bytes(-len(bin)%4));V.append({'buffer':0,'byteOffset':len(bin),'byteLength':len(b),**({'target':t} if t else{})});bin.extend(b);return len(V)-1
    def tambah(a,ct,ty,t):
        x={'bufferView':view(a.tobytes(),t),'componentType':ct,'count':len(a),'type':ty}
        if ty=='VEC3':x['min'],x['max']=a.min(0).tolist(),a.max(0).tolist()
        AC.append(x);return len(AC)-1
    akhir=np.cumsum([0]+[len(b[3]) for b in bag]);UV={(b[0],b[1]):uv[akhir[n]:akhir[n+1]] for n,b in enumerate(bag)}
    for i,x in enumerate(g['nodes']):
        for j,q in enumerate(g['meshes'][x['mesh']]['primitives']):
            A={k:acc(v) for k,v in q['attributes'].items()};I=acc(q['indices']).ravel()
            if (i,j) in UV:
                v=np.concatenate([A['POSITION'][I],A['NORMAL'][I],UV[i,j].reshape(-1,2)],1).astype('f4');u,I=np.unique(v,axis=0,return_inverse=True);A=dict(POSITION=u[:,:3].copy(),NORMAL=u[:,3:6].copy(),TEXCOORD_0=u[:,6:].copy())
            if (i,j) in UV:q['material']=0
            q['attributes']={k:tambah(v,5126,f'VEC{v.shape[1]}',34962) for k,v in A.items()};q['indices']=tambah(I.ravel().astype('u4'),5125,'SCALAR',34963)
    g['images']=[{'bufferView':view(b),'mimeType':'image/jpeg'} for b in gambar];m=g['materials'][0];m['occlusionTexture']={'index':2};m['name']='cat';bin.extend(bytes(-len(bin)%4))
    g.update(accessors=AC,bufferViews=V,buffers=[{'byteLength':len(bin)}]);j=json.dumps(g).encode();j+=b' '*(-len(j)%4);os.makedirs(OUT,exist_ok=True)
    open(os.path.join(OUT,name+'.glb'),'wb').write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(bin))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(bin),b'BIN\0')+bin)
    import resource;print(f'  {len(bin)/1e6:.1f} MB, memori {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6:.1f} GB')

def periksa(name): # bentuk harus persis sama dengan src/*.glb, cuma UV dan gambarnya yang beda
    a,A=buka(os.path.join(SRC,name+'.glb'));b,B=buka(os.path.join(OUT,name+'.glb'));assert [(x['name'],letak(x)[1].tolist(),x.get('rotation')) for x in a['nodes']]==[(x['name'],letak(x)[1].tolist(),x.get('rotation')) for x in b['nodes']]
    for x,y in zip(a['nodes'],b['nodes']):
        for p,q in zip(a['meshes'][x['mesh']]['primitives'],b['meshes'][y['mesh']]['primitives'],strict=True):
            for k in('POSITION','NORMAL'):
                if k in p['attributes']:assert (A(p['attributes'][k])[A(p['indices']).ravel()]==B(q['attributes'][k])[B(q['indices']).ravel()]).all(),(name,x['name'],k)
            if q['material']==0:u=B(q['attributes']['TEXCOORD_0']);assert u.min()>=0 and u.max()<=1
    print('  bentuk sama')
# --- cat tiap pesawat
lin=lambda *c:np.array(c,'f4')/255
def dasar(x,A,B,ukuran,lembut=.12,bercak=1,geser=-.1,kotor=1,logam=.25,kasar=.46,bawah=None):
    """Cat dua warna + panel beda nada + kotoran ikut arah angin + tepi aus. Hasil: warna, tinggi (m), kasar, logam"""
    p,D=x['p'],x['D'];g=np.maximum(x['celah'],np.clip(1-x['tk']/.006,0,1)*.8)
    k=halus(-lembut,lembut,D(p,ukuran)+.35*D(p,np.array(ukuran)*.45,40)+geser)*bercak
    w=A*(1-k)[:,None]+B*k[:,None]
    if bawah is not None:b=halus(-.15,-.45,x['n'][:,1]);w=w*(1-b)[:,None]+bawah*b[:,None]
    alir=D(p,(.05,.05,1.1),9)*.6+D(p,(.016,.016,.5),21)*.4;awan=D(p,.55,60);butir=D(p,.02,5)
    celah_kotor=np.clip(1-x['tk']/.05,0,1)*.5+blur_celah(x)
    nada=1+x['nada']*.16+awan*.018+butir*.012+alir*.022*kotor
    nada*=1-kotor*.16*np.clip(celah_kotor,0,1)*(.7+.3*np.clip(alir+.5,0,1));nada*=1-.55*g;nada*=1-.2*x['paku'];nada*=.72+.28*np.clip(x['ao']*1.25,0,1)
    aus=halus(.016,.003,x['tc']+.006*D(p,.05,77))*(.5+.5*halus(-.3,.8,D(p,.12,31)))
    w=w*nada[:,None];w=w*(1-.35*aus)[:,None]+lin(168,170,170)*(.35*aus)[:,None]
    r=kasar+x['nada']*.10+alir*.025*kotor+awan*.02+butir*.015+.2*g+.1*np.clip(celah_kotor,0,1)*kotor
    h=-g*.0035-x['paku']*.0007+butir*.00004+awan*.0004
    return w,h,np.clip(r,.2,.95),np.full(len(p),logam,'f4')*(1-.7*g)
def blur_celah(x):return np.clip(x['celah']*.6,0,1)
def tempel(w,r,x,aus=.5): # tulisan dan lambang, sedikit pudar
    a=x['cap'][:,3]*(1-aus*.45*halus(.2,1.6,x['D'](x['p'],.06,91)+.4*x['D'](x['p'],(.03,.03,.3),13)));c=x['cap'][:,:3]/np.maximum(x['cap'][:,3:],1e-4);return w*(1-a)[:,None]+c*a[:,None]*(1+x['nada'][:,None]*.1),r+a*.06

SAMAR=(74,80,86)
def pola_jet(W):
    for s in(1,-1):
        X=lambda *q:[(z,s*x) for z,x in q]
        for k in('atas','bawah'):
            W.panel(k,X((2.95,2.55),(-.9,6.6),(-1.25,6.6),(2.35,2.55)),1.9,paku=False,dalam=0) # slat depan
            W.panel(k,X((2.3,2.55),(-1.3,6.55),(-2.0,6.55),(-2.55,2.95)),1.5)
            W.panel(k,X((-2.68,3.05),(-2.2,4.45),(-3.2,4.45),(-3.65,3.05)),1.3,dalam=0);W.panel(k,X((-2.5,4.55),(-2.1,5.83),(-2.8,5.83),(-3.2,4.55)),1.3,dalam=0)
            W.panel(k,X((-3.5,2.0),(-5.4,4.33),(-6.6,4.33),(-6.3,2.0)),1.6,dalam=.1)
        W.panel('atas',X((2.9,.05),(2.9,2.35),(-2.3,2.4),(-2.3,.05)),1.25,gigi=.07)
        W.panel('atas',X((5.7,.55),(5.9,1.85),(3.0,2.1),(3.0,.05)),1.1,gigi=.07)
        W.panel('atas',X((-2.4,.1),(-2.4,1.25),(-4.2,1.2),(-4.2,.1)),.8,paku=False,dalam=0)
        # pintu senjata di perut, ruang roda, panel perut belakang
        W.panel('bawah',X((4.75,.03),(4.75,1.1),(.85,1.1),(.85,.03)),9,gigi=.09,dalam=0);W.garis('bawah',X((4.75,.56),(.85,.56)),.012,paku=False)
        W.panel('bawah',X((.7,.03),(.7,1.15),(-3.8,1.1),(-3.8,.1)),1.1,gigi=.07);W.panel('bawah',X((1.1,1.25),(1.1,1.95),(-1.0,1.95),(-1.0,1.25)),3,gigi=.06,dalam=0)
        W.panel('bawah',X((7.3,.02),(7.3,.34),(5.5,.3),(5.5,.02)),4,gigi=.05,dalam=0);W.panel('bawah',X((10,.02),(10,.3),(7.4,.55),(7.4,.02)),1,gigi=.05)
    for k in('kiri','kanan'):
        W.panel(k,((-1.5,.4),(-2.72,3.05),(-3.1,3.05),(-4.1,.75)),1.2,dalam=.2);W.panel(k,((-4.2,.75),(-3.2,3.05),(-3.9,3.05),(-5.05,.75)),2,dalam=0)
        W.panel(k,((9.55,-.75),(9.55,.5),(6.9,.95),(6.9,-.85)),.8,gigi=.05,dalam=.5);W.panel(k,((6.0,-.85),(6.0,.05),(4.9,.05),(4.9,-.85)),1,gigi=.05);W.panel(k,((1.3,-.8),(1.3,-.05),(-3,-.05),(-3,-.55)),.9,gigi=.05)
        W.garis(k,[(4.78,-.78),(4.78,-.12),(1.36,-.12),(1.36,-.78),(4.78,-.78)],.012)
        W.garis(k,[(9.62+.08*(i%2),y) for i,y in enumerate(np.linspace(-.7,.9,9))],.012,paku=False) # sambungan kubah radar
        W.tulis(k,'FB',-2.95,1.95,.52,SAMAR);W.tulis(k,'AF 27',-3.1,1.5,.13,SAMAR);W.tulis(k,'001',-3.1,1.28,.2,SAMAR)
        W.cap(k,bintang(SAMAR),8.05,.0,.42)
        W.tulis(k,'RESCUE',6.7,.42,.055,(92,84,60));W.tulis(k,'DANGER  JET INTAKE',5.1,-.2,.05,(120,58,52));W.tulis(k,'NO STEP',3.4,-.09,.035,SAMAR)
        L=Image.new('RGBA',(700,90),(196,202,170,255));W.cap(k,L,9.0,.12,.075);W.cap(k,L,-2.5,.95,.07,62 if k=='kanan' else -62) # lampu formasi
    W.cap('atas',bintang(SAMAR),-.35,4.6,.85);W.cap('bawah',bintang(SAMAR),-.35,-4.6,.85);W.tulis('bawah','FB',-.5,4.6,.7,SAMAR)
    for s in(1,-1):
        for z,x in((.9,3.2),(-1.9,3.6),(-1.6,5.2)):W.tulis('atas','NO STEP',z,s*x,.05,SAMAR)
        W.tulis('atas','NO STEP',4.4,s*1.3,.05,SAMAR)
def cat_jet(x):
    p=x['p'];w,h,r,m=dasar(x,lin(128,133,137),lin(84,91,98),(1.9,1.9,2.6),.16,geser=.22,kotor=1,logam=.4,kasar=.43,bawah=lin(122,127,132))
    pinggir=halus(.20,.17,tepi_sayap_jet(p))*.55;w=w*(1-pinggir)[:,None]+lin(112,113,110)*pinggir[:,None];r=r+pinggir*.08
    w,r=tempel(w,r,x)
    panas=halus(-3.6,-4.5,p[:,2])*halus(1.35,1.2,np.abs(p[:,0]))*(x['node']=='body');b=x['D'](p,(.12,.12,.5),3) # sekitar nosel: logam tahan panas
    t=lin(104,96,86)*(1+.10*b)[:,None]*(.75+.25*x['ao'])[:,None]*(1-.5*x['celah'])[:,None];w=w*(1-panas)[:,None]+t*panas[:,None];return w,h,r*(1-panas)+(.38+.05*b)*panas,m*(1-panas)+.85*panas
def tepi_sayap_jet(p): # jarak ke tepi depan sayap dan ekor datar: lapisan penyerap radar
    a=np.abs(p[:,0]);z=p[:,2];d=(3.05-(a-2.45)*.985-z)*.71;d=np.where((a>2.3)&(z>-2.2),d,9);e=(-3.25-(a-2.0)*.875-z)*.75;return np.minimum(np.abs(d),np.where((a>2)&(z<-3),np.abs(e),9))

def umum(W,s,sayap,ekor,atas=(),bawah=(),samping=(),sirip=(),**o): # panel yang polanya sama di semua jet. Tiap petak: 4 sudut (z, x atau y), ukuran panel
    f=lambda q:[(z,s*x) for z,x in q]
    for k in('atas','bawah'):
        for q,m in sayap:W.panel(k,f(q),m,dalam=.3 if m<1.5 else .05)
        for q,m in ekor:W.panel(k,f(q),m,dalam=.1)
    for k,l in(('atas',atas),('bawah',bawah)):
        for q,m in l:W.panel(k,f(q),m,**o)
    if s>0:
        for k in('kiri','kanan'):
            for q,m in(*samping,*sirip):W.panel(k,q,m,**o)
def lampu(W,*l): # lampu formasi: z, y, panjang, putaran
    for z,y,p,r in l:
        for k in('kiri','kanan'):W.cap(k,Image.new('RGBA',(round(p*900),80),(172,178,152,255)),z,y,.07,r if k=='kanan' else -r)
def nomor(W,z,y,warna,huruf='FB',tinggi=.5,angka='001',turun=.42,geser=-.12):
    for k in('kiri','kanan'):W.tulis(k,huruf,z,y,tinggi,warna);W.tulis(k,angka,z+geser,y-turun,tinggi*.36,warna)
def peringatan(W,intake,rescue,injak):
    for k in('kiri','kanan'):
        W.tulis(k,'DANGER  JET INTAKE',*intake,.05,(128,56,50));W.tulis(k,'RESCUE',*rescue,.055,(96,86,56))
    for s in(1,-1):
        for z,x in injak:W.tulis('atas','NO STEP',z,s*x,.05,SAMAR)
def depan_kaca(w,r,x,z0,z1,lebar,warna=(58,62,66)): # cat anti silau di depan kaca
    p=x['p'];a=halus(z1,z1-.05,p[:,2])*halus(z0,z0+.02,p[:,2])*halus(lebar,lebar-.02,np.abs(p[:,0])*(1+.0*p[:,0])+.10*np.clip(p[:,2]-z0,0,9))*(x['n'][:,1]>.3)*.8;return w*(1-a)[:,None]+lin(*warna)*a[:,None]*(1+.1*x['nada'])[:,None],r+.25*a
def jelaga(w,r,x,z0,z1,x0,x1,kuat=.45): # jelaga dan logam terbakar di sekitar knalpot
    p=x['p'];b=x['D'](p,(.1,.1,.7),3);a=np.clip(halus(z0,z1,p[:,2])*halus(x1,x1-.15,np.abs(p[:,0]))*halus(x0-.15,x0,np.abs(p[:,0]))*(1+.25*b),0,1)*kuat;return w*(1-a)[:,None]+lin(66,60,55)*a[:,None],r+.1*a

def pola_f14(W):
    for s in(1,-1):
        umum(W,s,
          [(((1.55,3.35),(-.45,9.0),(-.62,9.0),(1.2,3.35)),2.6),(((1.15,3.35),(-.65,9.0),(-1.3,9.0),(-.45,2.6)),1.5),(((-.5,2.6),(-1.38,9),(-1.45,9),(-.62,2.6)),3)],
          [(((-2.9,2.35),(-5.6,4.75),(-6.5,4.6),(-5.9,2.4)),1.5)],
          atas=[(((5.9,.95),(5.4,1.62),(2.9,1.62),(2.9,.95)),1.0),(((2.85,.55),(2.85,2.7),(-.9,1.9),(-1.2,.4)),1.15),(((4.9,1.7),(1.9,3.1),(.6,3.1),(2.9,1.7)),1.2),(((-1.35,.85),(-1.6,2.15),(-5.3,2.1),(-5.3,.85)),1.0),(((-1.4,.03),(-1.4,.75),(-5.0,.75),(-5.0,.03)),1.1),(((5.6,.02),(5.6,.5),(1.5,.3),(1.5,.02)),.8)],
          bawah=[(((3.2,.95),(3.2,1.95),(-5.2,2.05),(-5.2,.85)),1.1),(((5.2,.03),(5.2,.65),(-4.9,.75),(-4.9,.03)),1.2),(((9.3,.02),(9.3,.35),(5.5,.6),(5.5,.02)),.9),(((4.9,1.9),(2.2,2.9),(.3,2.9),(.3,2.1)),1.2)],
          samping=[(((9.9,-.6),(9.9,.3),(5.9,.9),(5.9,-.55)),.8),(((5.3,-.55),(5.3,.1),(3.5,.0),(3.5,-.8)),.8),(((3.2,-.9),(3.2,.15),(-5.4,.2),(-5.4,-.85)),1.0)],
          sirip=[(((-3.3,.5),(-5.2,2.6),(-6.15,2.6),(-5.1,.5)),1.0),(((-5.15,.45),(-6.2,2.45),(-6.7,2.45),(-5.95,.45)),2)])
    nomor(W,-5.3,1.7,(150,156,160),tinggi=.5,angka='101',turun=.48,geser=.12);W.cap('atas',bintang(SAMAR),.05,5.9,.7);W.cap('bawah',bintang(SAMAR),.05,-5.9,.7);W.tulis('bawah','FB',.05,5.9,.6,SAMAR)
    for k in('kiri','kanan'):W.cap(k,bintang(SAMAR),6.9,-.18,.4);W.tulis(k,'101',9.3,-.05,.38,SAMAR);W.tulis(k,'BOWOK NAVY',-2.1,-.35,.2,SAMAR)
    peringatan(W,(2.7,-.35),(7.6,.42),((2.2,2.2),(-.1,4.2),(-.6,7)));lampu(W,(8.2,.12,.5,0),(-3.0,.0,.5,0))
def cat_f14(x):
    p=x['p'];w,h,r,m=dasar(x,lin(122,131,139),lin(108,117,126),(2.4,2.4,4),.5,geser=-.1,kotor=1.7,logam=.18,kasar=.52,bawah=lin(150,157,162))
    ekor=halus(.55,.6,p[:,1])*(p[:,2]<-3.2)*(np.abs(p[:,0])>1.2);w=w*(1-ekor)[:,None]+lin(54,58,64)*(1+.14*x['nada']+.03*x['D'](p,(.05,.05,.8),9))[:,None]*(1-.5*x['celah'])[:,None]*ekor[:,None]
    w,r=depan_kaca(w,r,x,8.9,11.0,.42);w,r=jelaga(w,r,x,-3.9,-5.9,.7,2.4,.6);w,r=tempel(w,r,x);return w,h,r,m
def pola_f16(W):
    for s in(1,-1):
        umum(W,s,
          [(((2.05,1.4),(-.45,4.45),(-.8,4.45),(1.4,1.4)),1.9),(((1.35,1.4),(-.85,4.45),(-1.6,4.45),(-.92,1.4)),1.1),(((-.95,1.1),(-1.25,3.42),(-1.62,3.42),(-1.62,1.1)),1.4)],
          [(((-3.0,1.12),(-4.35,2.7),(-5.05,2.7),(-5.1,1.12)),1.2)],
          atas=[(((2.9,.02),(2.3,1.3),(-1.6,1.0),(-1.6,.02)),.9),(((-1.65,.12),(-1.65,.98),(-4.3,.95),(-4.3,.12)),.8),(((7.6,.02),(7.6,.35),(6.5,.5),(6.5,.02)),.6),(((5.9,.5),(3.1,1.1),(3.0,.3),(5.6,.45)),.9)],
          bawah=[(((4.4,.02),(4.4,.68),(-4.3,.6),(-4.3,.02)),.95),(((3.4,.8),(2.2,1.3),(-1.5,1.3),(-1.5,.75)),.9),(((8.0,.02),(8.0,.25),(5.0,.5),(5.0,.02)),.9)],
          samping=[(((7.45,-.2),(7.45,.3),(4.9,.6),(4.9,-.2)),.7),(((4.5,-.7),(4.5,-.15),(-1,-.15),(-1,-.65)),.85),(((4.4,.1),(4.4,.55),(-2.3,.6),(-2.3,.1)),.85),(((-1.1,-.65),(-1.1,.6),(-4.4,.5),(-4.4,-.45)),.85)],
          sirip=[(((-2.45,1.22),(-4.4,3.05),(-5.1,3.05),(-3.9,1.22)),1.0),(((-4.0,1.2),(-5.2,3.0),(-5.6,3.0),(-4.55,1.2)),2)])
    nomor(W,-4.35,2.25,(50,55,60),tinggi=.42,angka='016',turun=.38,geser=.22);W.cap('atas',bintang(SAMAR),-.1,2.6,.6);W.cap('bawah',bintang(SAMAR),-.1,-2.2,.55);W.tulis('bawah','FB',-.1,2.2,.45,SAMAR)
    peringatan(W,(4.25,-.45),(5.0,.5),((1.2,1.7),(-.6,2.2),(-.7,3.9),(3.1,.75)));lampu(W,(6.4,.12,.4,0),(-3.3,.28,.4,0))
def cat_f16(x):
    p=x['p'];D=x['D'];w,h,r,m=dasar(x,lin(128,134,138),lin(116,122,127),(1.5,1.5,2.4),.3,geser=-.2,kotor=1.15,logam=.25,kasar=.48,bawah=lin(134,140,143))
    g=np.abs(p[:,0])+.18*D(p,(1.1,1.1,1.6),33)-(1.35-.12*np.clip(-p[:,2],0,6));a=halus(.05,-.05,g)*halus(-.05,.25,p[:,1]+.1*D(p,1.1,50))*halus(6.3,6.1,p[:,2]+.1*D(p,.7,8)) # punggung lebih gelap
    w=w*(1-a*.34)[:,None];w=np.where((p[:,2]>7.5)[:,None],lin(112,117,121)*(1+.02*D(p,.3,4))[:,None]*(.8+.2*x['ao'])[:,None],w)
    w,r=depan_kaca(w,r,x,6.1,7.4,.34);w,r=jelaga(w,r,x,-3.9,-5.0,0,1.1,.5);w,r=tempel(w,r,x);return w,h,r,m
def pola_f18(W):
    for s in(1,-1):
        umum(W,s,
          [(((1.9,1.95),(.35,4.55),(-.1,4.55),(1.3,1.95)),1.9),(((.55,4.68),(-.25,6.28),(-.6,6.28),(.1,4.68)),1.9),(((1.25,1.6),(-.65,6.28),(-1.68,6.28),(-1.1,1.4)),1.15),(((-1.15,1.35),(-1.45,4.3),(-2.25,4.3),(-2.4,1.35)),1.4),(((-1.5,4.4),(-1.72,6.25),(-2.18,6.25),(-2.25,4.4)),1.5)],
          [(((-3.8,1.15),(-5.95,3.45),(-6.85,3.45),(-5.9,1.15)),1.4)],
          atas=[(((5.9,.55),(2.2,1.75),(1.3,1.5),(1.3,.5)),1.0),(((1.25,.05),(1.25,1.2),(-3.9,1.05),(-3.9,.05)),.95),(((-4.0,.12),(-4.0,1.05),(-5.3,.95),(-5.3,.12)),.8),(((10,.02),(10,.28),(8.2,.42),(8.2,.02)),.7)],
          bawah=[(((1.6,.15),(1.6,1.25),(-5.3,1.0),(-5.3,.15)),1.0),(((9.4,.02),(9.4,.3),(2.0,.45),(2.0,.02)),.95),(((6.0,.55),(2.2,1.75),(1.0,1.7),(2.9,.6)),1.1)],
          samping=[(((9.4,-.6),(9.4,.3),(6.6,.5),(6.6,-.6)),.75),(((6.5,-.6),(6.5,.05),(2.7,.05),(2.7,-.6)),.8),(((1.5,-.8),(1.5,.1),(-5.2,.35),(-5.2,-.6)),.9)],
          sirip=[(((-1.95,.75),(-3.75,2.85),(-4.75,2.85),(-3.8,.75)),1.0),(((-3.85,.7),(-4.4,2.3),(-4.8,2.3),(-4.5,.7)),2)])
    nomor(W,-3.75,1.85,SAMAR,tinggi=.5,angka='300',turun=.45,geser=.2);W.cap('atas',bintang(SAMAR),-.45,3.2,.7);W.cap('bawah',bintang(SAMAR),-.9,-3.9,.6);W.tulis('bawah','FB',-.9,3.9,.5,SAMAR)
    for k in('kiri','kanan'):W.cap(k,bintang(SAMAR),4.3,-.27,.36);W.tulis(k,'300',8.6,-.1,.34,SAMAR);W.tulis(k,'BOWOK NAVY',-2.2,-.2,.18,SAMAR)
    peringatan(W,(1.35,-.2),(6.9,.45),((3.3,1.1),(.1,2.4),(-.9,5.4)));lampu(W,(7.4,.02,.5,0),(-4.6,.15,.45,0),(-2.95,1.0,.35,55))
def cat_f18(x):
    p=x['p'];w,h,r,m=dasar(x,lin(124,132,139),lin(112,120,128),(2.2,2.2,3.4),.5,geser=-.15,kotor=1.55,logam=.2,kasar=.5,bawah=lin(150,157,161))
    w,r=depan_kaca(w,r,x,7.9,9.9,.36);w,r=jelaga(w,r,x,-4.2,-6.1,.1,1.2,.55);w,r=tempel(w,r,x);return w,h,r,m
def pola_f35(W):
    for s in(1,-1):
        umum(W,s,
          [(((2.3,1.95),(-.75,6.4),(-1.0,6.4),(1.75,1.95)),3),(((1.7,1.95),(-1.05,6.4),(-1.45,6.4),(-2.1,2.3)),2.0),(((-2.2,2.1),(-1.55,4.4),(-2.65,4.4),(-3.15,2.3)),3),(((-1.95,4.55),(-1.52,6.4),(-2.15,6.4),(-2.6,4.55)),3)],
          [(((-3.3,2.0),(-4.55,3.85),(-5.45,3.85),(-5.85,1.5)),3)])
        f=lambda q:[(z,s*x) for z,x in q]
        for q,m in((((3.2,.05),(3.2,1.55),(-.6,1.5),(-.6,.05)),1.5),(((-.65,.05),(-.65,1.5),(-3.5,1.3),(-3.5,.05)),1.4),(((4.8,.95),(4.9,1.6),(3.25,1.65),(3.25,.95)),1.5)):W.panel('atas',f(q),m,gigi=.09,dalam=.12,paku=False)
        for q,m in((((3.6,.12),(3.6,.85),(-.5,.85),(-.5,.12)),9),(((3.3,.95),(3.3,1.6),(-.4,1.6),(-.4,.95)),3),(((-.6,.05),(-.6,1.5),(-3.5,1.4),(-3.5,.05)),1.5),(((8.0,.02),(8.0,.3),(4.3,.5),(4.3,.02)),1.5)):W.panel('bawah',f(q),m,gigi=.09,dalam=.1,paku=False)
        W.garis('bawah',f([(3.55,.48),(-.45,.48)]),.012,paku=False)
    for k in('kiri','kanan'):
        for q,m in((((7.5,-.6),(7.5,.3),(5.3,.5),(5.3,-.75)),1.1),(((4.4,-.85),(4.4,.0),(1.2,.0),(1.2,-.95)),1.5),(((1.1,-.9),(1.1,-.2),(-2.6,-.2),(-2.6,-.9)),1.6)):W.panel(k,q,m,gigi=.06,dalam=.2,paku=False)
        W.panel(k,((-2.25,.55),(-4.25,2.5),(-4.8,2.5),(-3.95,.75)),2.5,paku=False,dalam=.1);W.panel(k,((-4.05,.75),(-4.95,2.5),(-5.4,2.5),(-4.6,.75)),3,paku=False,dalam=0)
        W.garis(k,[(7.95+.07*(i%2),y) for i,y in enumerate(np.linspace(-.6,.5,8))],.012,paku=False)
    nomor(W,-4.1,1.85,(70,74,78),tinggi=.42,angka='035',turun=.38,geser=.2);W.cap('atas',bintang((70,74,78)),-.5,3.9,.6)
    for k in('kiri','kanan'):W.cap(k,bintang((70,74,78)),2.9,-.45,.34)
    peringatan(W,(4.6,-.35),(5.7,.25),((1.0,2.4),(-.7,5.0),(2.4,1.1)));lampu(W,(6.9,.0,.4,0),(-3.2,.95,.35,45))
def cat_f35(x): # satu warna, ciri khasnya pita pelapis lebih terang di sepanjang sambungan panel
    w,h,r,m=dasar(x,lin(104,109,113),lin(99,104,108),(1.6,1.6,2.4),.5,kotor=.6,logam=.42,kasar=.44,bawah=lin(106,111,114))
    w,r=jelaga(w,r,x,-3.3,-4.6,0,.9,.4);a=x['pita']*.5*(1-np.clip(x['celah']*1.5,0,1));w=w*(1-a)[:,None]+lin(132,134,131)*a[:,None];r=r+a*.1;w,r=tempel(w,r,x);return w,h,r,m
PESAWAT={'jet':dict(pola=pola_jet,cat=cat_jet,batas=.72),'f14':dict(pola=pola_f14,cat=cat_f14,luar=2.4),'f16':dict(pola=pola_f16,cat=cat_f16,luar=1.0),'f18':dict(pola=pola_f18,cat=cat_f18,luar=1.45),'f35':dict(pola=pola_f35,cat=cat_f35,luar=2.0)}
if __name__=='__main__':
    for k in sys.argv[1:] or PESAWAT:cat(k);periksa(k)

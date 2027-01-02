# Kapal induk mode arcade: model Nimitz dari Sketchfab (jet/uss_nimitz_class_aircraft_carrier.glb, CC BY 4.0, tidak ikut di repo) -> arcade/Model/kapal.glb dan arcade/Source/Arcade/Kapal.inl
# Yang diubah: ukurannya disamakan dengan aslinya (333 m), cat dek digambar ulang jadi satu gambar lengkap dengan bekas ban dan jalur katapel, gambar lain dikecilkan.
# Yang baru: penahan semburan (jbd0, jbd1), pengait katapel (kait0, kait1), rumah kawat penahan, dan kawat (silinder 1 m yang direntang Kapal.cpp).
# Titik nol: tengah kapal di permukaan laut. x kiri, y atas, z haluan (m). pakai: python jet/build_kapal.py [file unduhan]   butuh numpy scipy pillow
import sys,os,io,json,struct,numpy as np
from PIL import Image,ImageDraw,ImageFilter
from scipy.ndimage import gaussian_filter as blur,zoom
HERE=os.path.dirname(os.path.abspath(__file__));ASAL=sys.argv[1] if len(sys.argv)>1 else os.path.join(HERE,'uss_nimitz_class_aircraft_carrier.glb')
OUT=os.path.join(HERE,'..','arcade','Model','kapal.glb');INL=os.path.join(HERE,'..','arcade','Source','Arcade','Kapal.inl')
S=1.1036;X0,Y0,Z0=22.,-24.2,44.76;DEK=(-6.5294-Y0)*S # lebarnya sudah benar, panjang dan tingginya kurang 10%. Y0: garis air, sedikit di bawah batas cat merah
baru=lambda P:(np.asarray(P,float)-[X0,Y0,Z0])*[1,S,S]
b=open(ASAL,'rb').read();n=struct.unpack('<I',b[12:16])[0];g=json.loads(b[20:20+n]);B=b[28+n:]
def acc(i):
    a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];t,c={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']],{'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']]
    o=v.get('byteOffset',0)+a.get('byteOffset',0);k=np.dtype(t).itemsize;s=v.get('byteStride',k*c)//k
    return np.lib.stride_tricks.as_strided(np.frombuffer(B,t,(a['count']-1)*s+c,o),(a['count'],c),(s*k,k)).copy()
def gambar(i):
    v=g['bufferViews'][g['images'][g['textures'][i]['source']]['bufferView']];return Image.open(io.BytesIO(B[v.get('byteOffset',0):][:v['byteLength']])).convert('RGB')
M={}
for m in g['meshes']:
    for p in m['primitives']:M[g['materials'][p['material']]['name']]=[baru(acc(p['attributes']['POSITION'])),acc(p['attributes']['TEXCOORD_0']) if 'TEXCOORD_0' in p['attributes'] else None,acc(p['indices']).reshape(-1,3)]

# ---------- letak: garis katapel dan landasan miring diukur dari cat di modelnya
def garis(a,c):a,c=baru([a[0],-6.53,a[1]]),baru([c[0],-6.53,c[1]]);t=(c-a)/np.linalg.norm(c-a);return a,t,np.linalg.norm(c-a)
KAT=[garis((5.355,72.9),(16.255,192.84)),garis((27.185,72.46),(27.185,192.78))] # ujung belakang rel, arah, panjang
MAJU=22;ENGSEL=4 # jet menunggu 22 m dari ujung belakang rel, engsel penahan semburan 4 m dari situ
RAMPA,MIRING,PJG=garis((32.2133-.1480256*101.16,-101.16),(32.2133+.1480256*111.29,111.29))
SAMPING=np.array([MIRING[2],0,-MIRING[0]]) # ke kiri
KAWAT=[RAMPA+MIRING*(50+12*i) for i in range(4)];LEBAR=14.5
P,U,I=M['concrete_baked'];rata=np.abs(P[I][:,:,1]-DEK).max(1)<.03
def tepi():
    k,w=np.unique(np.round(P*100).astype(int),axis=0,return_inverse=True);J=w.ravel()[I[rata]];E={(t[a],t[(a+1)%3]) for t in J for a in range(3)};E={a:c for a,c in E if(c,a) not in E};s=x=next(iter(E));o=[]
    while x in E:o.append(k[x]/100);x=E.pop(x)
    o=[q[[2,0]] for q in np.array(o)] # haluan, kiri
    while True: # celah tipis di pinggir lift ditutup, kalau tidak jet yang lewat di atasnya sesaat dianggap jatuh
        x=[i for i in range(len(o)) if np.linalg.norm(o[i-1]-o[(i+1)%len(o)])<.9]
        if not x:return np.array(o)
        o.pop(x[0])
TEPI=tepi();MENARA=[(baru([-9.5,0,-36]),baru([1.8,12,4.3])),(baru([-8,0,-19]),baru([-2,31,-11]))]

# ---------- cat dek: 8192 x 2048, 4 cm per piksel. Gambar 2x lalu dikecilkan supaya garisnya halus
W,H=8192,2048;PX=24.5;rng=np.random.default_rng(68)
def xy(z,x,f=2):return(np.asarray(z)*PX*f+W*f/2,(np.asarray(x)-2)*PX*f+H*f/2)
def lapis():return Image.new('L',(W*2,H*2))
def kecil(im):return np.asarray(im.resize((W,H),Image.BOX),'f4')/255
def bising(s,a=1):return blur(rng.standard_normal((H,W)).astype('f4'),s)*s*3.5*a if s<9 else zoom(blur(rng.standard_normal((H//8,W//8)).astype('f4'),s/8),8,order=1)*s/8*3.5*a
def kotak(d,a,t,z0,z1,x0,x1,c):
    k=np.array([t[2],0,-t[0]]);d.polygon([tuple(float(v) for v in xy(*(a+t*z+k*x)[[2,0]])) for z,x in((z0,x0),(z1,x0),(z1,x1),(z0,x1))],fill=c)
# cat asli modelnya: warnanya dibaca dari gambarnya
T=np.asarray(gambar(3));p,u,i=M['paint_bump'];warna=np.zeros((H*2,W*2,3),'u1');ada=np.zeros((H*2,W*2),'u1')
for t in i:
    q=np.stack(xy(p[t][:,2],p[t][:,0]),1);lo=np.maximum(np.floor(q.min(0)).astype(int),0);hi=np.ceil(q.max(0)).astype(int)+1;D=np.linalg.det(np.c_[q[1]-q[0],q[2]-q[0]])
    if abs(D)<1e-6:continue
    yy,xx=np.mgrid[lo[1]:hi[1],lo[0]:hi[0]];e=np.stack([xx+.5-q[0,0],yy+.5-q[0,1]],-1);v1,v2=q[1]-q[0],q[2]-q[0]
    r=(e[...,0]*v2[1]-e[...,1]*v2[0])/D;s=(e[...,1]*v1[0]-e[...,0]*v1[1])/D;m=(r>=-.001)&(s>=-.001)&(r+s<=1.001);c=(u[t[0]]+r[m][:,None]*(u[t[1]]-u[t[0]])+s[m][:,None]*(u[t[2]]-u[t[0]]))%1
    warna[yy[m],xx[m]]=T[(c[:,1]*4095).astype(int),(c[:,0]*4095).astype(int)];ada[yy[m],xx[m]]=255
CAT=kecil(Image.fromarray(ada));CATW=np.stack([kecil(Image.fromarray(warna[...,k])) for k in range(3)],-1)/np.maximum(CAT,.02)[...,None]
# besi: rel katapel, celahnya, tempat ikatan pesawat (titik tiap 2 m), sambungan pelat, lubang di bawah penahan semburan
besi,celah,titik,sambung,lubang=[lapis() for _ in range(5)];D=[ImageDraw.Draw(x) for x in(besi,celah,titik,sambung,lubang)]
for a,t,l in KAT:
    kotak(D[0],a,t,0,l+2,-.33,.33,200);kotak(D[1],a,t,0,l,-.05,.05,255);kotak(D[4],a+t*ENGSEL,t,-4.3,0,-5.5,5.5,255)
    for z in np.arange(0,l,3.6):kotak(D[3],a,t,z,z+.05,-.33,.33,255)
for z in np.arange(-166,167,2.2):
    for x in np.arange(-36,40,2.2):X,Y=xy(z,x);D[2].ellipse([X-5,Y-5,X+5,Y+5],fill=255)
for z in np.arange(-166,167,11.):X,_=xy(z,0);D[3].line([X,0,X,H*2],fill=150,width=2)
for x in np.arange(-36,40,7.3):_,Y=xy(0,x);D[3].line([0,Y,W*2,Y],fill=150,width=2)
besi,celah,titik,sambung,lubang=map(kecil,(besi,celah,titik,sambung,lubang))
# kotor: bekas ban di tempat mendarat, goresan kait, jelaga di belakang katapel, tetesan oli, tambalan pelapis
gores,tambal=lapis(),Image.new('L',(W,H),128);DG,DT=map(ImageDraw.Draw,(gores,tambal));ban=np.ones((H,W),'f4')
for _ in range(14): # berlapis-lapis supaya yang sering dilewati makin hitam
    im=Image.new('L',(W,H));DB=ImageDraw.Draw(im)
    for _ in range(40):
        s=np.clip(rng.normal(72,22),22,190);l=rng.uniform(10,60);k=rng.normal(0,1.5);e=rng.normal(0,.012)
        for r in(-1.6,1.6):a,c=RAMPA+MIRING*s+SAMPING*(k+r),RAMPA+MIRING*(s+l)+SAMPING*(k+r+e*l);DB.line([*xy(a[2],a[0],1),*xy(c[2],c[0],1)],fill=int(rng.uniform(25,75)),width=int(rng.integers(6,12)))
    for a,t,l in KAT: # roda jet yang antre ke katapel
        for _ in range(3):
            k=rng.normal(0,.5);c=t*rng.uniform(-28,0)+np.array([k,0,0])
            for r in(-1.5,0,1.5):q=a+t*MAJU+c+np.array([r,0,0]);o=q+t*rng.uniform(8,60);DB.line([*xy(q[2],q[0],1),*xy(o[2],o[0],1)],fill=int(rng.uniform(10,30)),width=int(rng.integers(5,10)))
    ban*=1-blur(np.asarray(im,'f4')/255,1.2)
ban=1-ban
for _ in range(60):
    s=rng.uniform(48,90);k=rng.normal(0,1.2);a,c=RAMPA+MIRING*s+SAMPING*k,RAMPA+MIRING*(s+rng.uniform(5,60))+SAMPING*k;DG.line([*xy(a[2],a[0]),*xy(c[2],c[0])],fill=int(rng.uniform(60,160)),width=2)
for _ in range(260):
    z,x,a,c=rng.uniform(-165,165),rng.uniform(-36,40),rng.uniform(3,16),rng.uniform(2,7);o=xy(z,x,1);DT.rectangle([o[0],o[1],o[0]+a*PX,o[1]+c*PX],fill=int(rng.normal(128,22)))
gores=kecil(gores);tambal=blur(np.asarray(tambal,'f4')/255-.5,1.2)
zz,xx=np.meshgrid((np.arange(W)+.5-W/2)/PX,(np.arange(H)+.5-H/2)/PX+2);jelaga=np.zeros((H,W),'f4')
for a,t,l in KAT:
    q=a+t*(MAJU-9);d=(zz-q[2])*t[2]+(xx-q[0])*t[0];k=(xx-q[0])*t[2]-(zz-q[2])*t[0];jelaga+=np.exp(-(k/3.2)**2-((d+2)/np.where(d>0,26,8))**2)*.9
n1,n2,n3,n4=bising(.6),bising(3),bising(40),bising(160);rata2=lambda a,c,v:np.clip((v-a)/(c-a),0,1)
oli=rata2(1.1,1.9,bising(10)+.35*n2)*.5
aus=np.clip(.86+.16*n2+.1*n1+.1*n3,0,1)*(1-.6*ban) # cat putih yang mengelupas dan tertutup karet
L=.034*(1+.10*n1+.07*n2+.10*n3+.08*n4+.9*tambal)*(1-.35*sambung)*(1-.4*titik)
C=L[...,None]*np.array([.97,1.,1.05]);lin=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4);C+=(lin(np.clip(CATW,0,1))*.8-C)*(CAT*aus)[...,None]
C=C*(1-.72*ban-.62*jelaga*(1+.3*n3)-oli*.5).clip(.12)[...,None];m=besi*(1-.4*ban);C+=(np.array([.16,.155,.15])*(1+.25*n2+.2*n1)[...,None]-C)*(m*.8)[...,None]
C+=(np.array([.22,.21,.2])-C)*(gores*.5)[...,None];C*=(1-.9*celah-.3*sambung*besi).clip(.05)[...,None];C+=(.012*(1+.5*n2)[...,None]-C)*lubang[...,None];C=C.clip(.002,1)
srgb=np.where(C<=.0031308,C*12.92,1.055*C**(1/2.4)-.055)
def setengah(a):return a.reshape(H//2,2,W//2,2,*a.shape[2:]).mean((1,3))
tinggi=blur(rng.standard_normal((H,W)).astype('f4'),.9)*.45*(1-CAT*.6)*(1-besi)*(1-.5*ban)-titik*2.2-sambung*.8-celah*3+besi*.4;dy,dx=np.gradient(setengah(tinggi));N=np.stack([-dx*.55,dy*.55,np.ones_like(dx)],-1);N/=np.linalg.norm(N,axis=-1,keepdims=True)
kasar=(.86+.05*n2-.16*ban-.3*oli-.12*CAT-.38*m).clip(.3,.97);ORM=setengah(np.stack([np.ones_like(kasar),kasar,(m*.8+gores*.4).clip(0,1)],-1))
gbr=lambda a:Image.fromarray((a*255+.5).clip(0,255).astype('u1'))
# penahan semburan: baja berjelaga, petak ubin pendingin, tepi merah putih
def cat_jbd():
    w,h=1408,576;r=np.random.default_rng(5);y,x=np.mgrid[:h,:w].astype('f4');n=blur(r.standard_normal((h,w)),2)*7;q=blur(r.standard_normal((h,w)),30)*100;c=.05*(1+.12*n+.10*q);f=np.minimum.reduce([x%64,y%64]);c=np.where(f<2.5,c*.45,c)
    c=np.repeat(c[...,None],3,-1)*[1,.98,.95];j=(((x-w/2)/(w*.42))**2+((y-h*.42)/(h*.5))**2);c*=(1-.72*np.exp(-j*1.2))[...,None]
    s=((x//64)%2)[...,None];t=(y>h-34)[...,None];c=np.where(t,np.where(s,[.42,.03,.02],[.5,.5,.48])*(1+.15*n[...,None])*.8,c);c=c.clip(.003,1);return np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)

# ---------- bagian baru
class Bentuk:
    def __init__(s):s.P,s.U,s.I=[],[],[];s.n=0
    def tambah(s,P,I,U=None):s.P.append(np.asarray(P,float));s.U.append(np.zeros((len(P),2))+.5 if U is None else np.asarray(U,float));s.I.append(np.asarray(I)+s.n);s.n+=len(P);return s
    def balok(s,lo,hi,uv=None): # uv(titik) untuk semua sisinya
        for a in range(3):
            for k in(0,1):
                c=[(a+1)%3,(a+2)%3];q=[]
                for i,j in((0,0),(1,0),(1,1),(0,1)):v=[0.]*3;v[a]=(lo,hi)[k][a];v[c[0]]=(lo,hi)[i][c[0]];v[c[1]]=(lo,hi)[j][c[1]];q.append(v)
                s.tambah(q,[[0,1,2],[0,2,3]] if k else [[0,2,1],[0,3,2]],[uv(v) for v in q] if uv else None)
        return s
    def batang(s,a,c,r,n=12):
        a,c=np.array(a,float),np.array(c,float);t=(c-a)/np.linalg.norm(c-a);e=np.cross(t,[1,0,0] if abs(t[0])<.9 else [0,1,0]);e/=np.linalg.norm(e);f=np.cross(t,e);o=np.array([e*np.cos(k)+f*np.sin(k) for k in np.arange(n)*2*np.pi/n])*r
        s.tambah(np.r_[a+o,c+o],[x for k in range(n) for x in([k,(k+1)%n,n+k],[(k+1)%n,n+(k+1)%n,n+k])]);s.tambah(np.r_[c+o,[c]],[[k,(k+1)%n,n] for k in range(n)]);return s
    def jadi(s):return np.concatenate(s.P),np.concatenate(s.U),np.concatenate(s.I)
T0=np.radians(50) # sudut waktu berdiri; Kapal.cpp memakai sudut yang sama
def kebingkai(z,y):return np.array([y*np.cos(T0)+z*np.sin(T0),-(y*np.sin(T0)-z*np.cos(T0))]) # dari keadaan berdiri ke bingkai panel: y, z
def jbd():
    a,r=Bentuk(),Bentuk()
    for k in range(6):
        x=-5.5+k*11/6;uv=lambda v:((v[0]+5.5)/11,1+min(v[2],0)/4.3*.999);a.balok([x+.04,-.16,-4.3],[x+11/6-.04,.03,-.05],uv)
        for d in(.35,1.48):
            r.balok([x+d-.06,-.34,-4.1],[x+d+.06,-.16,-.3]) # rusuk
        if k%2==0:
            for d in(.9,2.77):
                kaki=kebingkai(-3.75,-.1);r.batang([x+d,-.3,-2.9],[x+d,*kaki],.11).batang([x+d,*(np.array([-.3,-2.9])*.55+kaki*.45)],[x+d,*kaki],.17)
    return a.jadi(),r.jadi()
def kait():return Bentuk().balok([-.28,0,-.75],[.28,.1,.75]).balok([-.16,.1,-.35],[.16,.26,.4]).jadi()
def rumah(): # roda kawat di kedua sisi tiap kawat
    s=Bentuk()
    for c in KAWAT:
        for k in(1,-1):q=c+SAMPING*LEBAR*k;s.batang([q[0],DEK-.02,q[2]],[q[0],DEK+.16,q[2]],.45,16).batang([q[0],DEK+.16,q[2]],[q[0],DEK+.24,q[2]],.2,16)
    return s.jadi()

# ---------- tulis
js=dict(asset=dict(version='2.0',generator='jet/build_kapal.py',extras=dict(g['asset']['extras'],changes='diskalakan, cat dek digambar ulang, ditambah penahan semburan, katapel, dan kawat penahan')),scene=0,scenes=[dict(nodes=[])],nodes=[],meshes=[],materials=[],textures=[],images=[],samplers=[{}],accessors=[],bufferViews=[]);isi=bytearray()
def simpan(d,**k):
    while len(isi)%4:isi.append(0)
    js['bufferViews'].append(dict(buffer=0,byteOffset=len(isi),byteLength=len(d),**k));isi.extend(d);return len(js['bufferViews'])-1
def angka(a,tipe):
    a=a.astype('<u4' if tipe=='SCALAR' else '<f4');x=dict(bufferView=simpan(a.tobytes()),componentType=5125 if tipe=='SCALAR' else 5126,count=len(a),type=tipe)
    if tipe=='VEC3':x.update(min=a.min(0).tolist(),max=a.max(0).tolist())
    js['accessors'].append(x);return len(js['accessors'])-1
def tekstur(im,mutu=92):
    o=io.BytesIO();im.save(o,'JPEG',quality=mutu,subsampling=0);js['images'].append(dict(bufferView=simpan(o.getvalue()),mimeType='image/jpeg'));js['textures'].append(dict(source=len(js['images'])-1,sampler=0));return dict(index=len(js['textures'])-1)
def bahan(nama,timbul=None,**pbr):
    js['materials'].append(dict(name=nama,pbrMetallicRoughness=pbr,**({'normalTexture':timbul} if timbul else {})));return len(js['materials'])-1
def prim(P,U,I,m):
    k,w=np.unique(I,return_inverse=True);return dict(attributes=dict(POSITION=angka(P[k],'VEC3'),**({'TEXCOORD_0':angka(U[k],'VEC2')} if U is not None else {})),indices=angka(w.ravel().astype('<u4'),'SCALAR'),material=m)
def node(nama,prims,t=(0,0,0),yaw=0):
    js['meshes'].append(dict(primitives=prims));js['nodes'].append(dict(name=nama,mesh=len(js['meshes'])-1,translation=[float(v) for v in t],rotation=[0,float(np.sin(yaw/2)),0,float(np.cos(yaw/2))]));js['scenes'][0]['nodes'].append(len(js['nodes'])-1)
UKURAN={0:1024,1:1024,2:512,4:4096,5:1024,6:4096,7:2048,8:512,9:1024,10:512};jadi={}
def lama(t):
    i=t['index']
    if i not in jadi:jadi[i]=tekstur(gambar(i).resize((UKURAN[i],)*2,Image.LANCZOS))
    return jadi[i]
REDUP=.6;semua=[] # cat aslinya terlalu putih di bawah matahari Unreal
for m in g['materials']:
    nama=m['name']
    if nama=='paint_bump':continue # sudah masuk gambar dek
    P_,U_,I_=M[nama];pbr={k:lama(v) if k.endswith('Texture') else v for k,v in m['pbrMetallicRoughness'].items()};pbr['baseColorFactor']=[v*REDUP for v in pbr.get('baseColorFactor',[1,1,1])[:3]]+[1];semua.append(prim(P_,U_,I_[~rata] if nama=='concrete_baked' else I_,bahan(nama,**pbr)))
P_,_,I_=M['concrete_baked'];X,Y=xy(P_[:,2],P_[:,0],1);P2=P_.copy();P2[np.abs(P2[:,1]-DEK)<.03,1]=DEK
semua.append(prim(P2,np.stack([X/W,Y/H],1),I_[rata],bahan('dek',tekstur(gbr(N*.5+.5)),baseColorTexture=tekstur(gbr(srgb),90),metallicRoughnessTexture=tekstur(gbr(ORM)))))
baja=bahan('baja',baseColorFactor=[.11,.11,.11,1],metallicFactor=.6,roughnessFactor=.5);semua.append(prim(*rumah(),baja));node('kapal',semua)
tahan=bahan('jbd',baseColorTexture=tekstur(gbr(cat_jbd())),metallicFactor=.2,roughnessFactor=.7);a,r=jbd()
for i,(q,t,l) in enumerate(KAT):
    yaw=np.arctan2(t[0],t[2]);node(f'jbd{i}',[prim(*a,tahan),prim(*r,baja)],q+t*ENGSEL,yaw);node(f'kait{i}',[prim(*kait(),bahan('kait',baseColorFactor=[.35,.3,.12,1],metallicFactor=.5,roughnessFactor=.5) if not i else len(js['materials'])-1)],q+t*MAJU,yaw)
node('kawat',[prim(*Bentuk().batang([0,0,0],[0,0,1],.045).jadi(),bahan('kawat',baseColorFactor=[.06,.055,.05,1],metallicFactor=.7,roughnessFactor=.45))])
js['buffers']=[dict(byteLength=len(isi))];j=json.dumps(js,separators=(',',':')).encode();j+=b' '*(-len(j)%4);isi.extend(b'\0'*(-len(isi)%4))
open(OUT,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(isi))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(isi),b'BIN\0')+isi)
f=lambda *v:'{'+', '.join(f'{x:.5g}' for x in v)+'}'
open(INL,'w',newline='\n').write(f'''// Hasil python jet/build_kapal.py, jangan diedit tangan. Meter dari tengah kapal: haluan, kiri, atas dari laut
static const double Tinggi = {DEK:.3f};
static const double Tepi[][2] = {{{', '.join(f(*q) for q in TEPI)}}};
// tempat jet menunggu, arah
static const double Katapel[][4] = {{{', '.join(f((q+t*MAJU)[2],(q+t*MAJU)[0],t[2],t[0]) for q,t,l in KAT)}}};
// landasan miring: ujung buritan, arah, panjang
static const double Miring[] = {f(RAMPA[2],RAMPA[0],MIRING[2],MIRING[0],PJG)};
// dari buritan ke tiap kawat, lalu setengah lebarnya
static const double Kawat[] = {f(50,62,74,86)}, LebarKawat = {LEBAR};
// menara: haluan, kiri, atas terkecil lalu terbesar
static const double Menara[][6] = {{{', '.join(f(p[2],p[0],DEK,q[2],q[0],q[1]) for p,q in MENARA)}}};
''')
if os.environ.get('LIHAT'):gbr(srgb).save(os.environ['LIHAT'])
print(f'{os.path.getsize(OUT)/1e6:.1f} MB, dek {DEK:.2f} m di atas laut, panjang {(M["concrete_baked"][0][:,2].max()-M["concrete_baked"][0][:,2].min()):.1f} m')

# Kokpit semua pesawat -> src/kokpit.glb. Dibuat sendiri dari nol, skala asli dalam meter. Titik nol = mata pilot (`eye` di JETS).
# Di sini r = kanan pilot, y = atas, z = depan. Di file: x = kiri, sama dengan model pesawat.
# Node: satu per pesawat (namanya sama dengan `file` di JETS), 'umum' dan 'umumRusia' (kursi, lantai, konsol), stikTengah, stikSamping, gas.
# Layar yang isinya hidup digambar game.html di kanvas; di sini cuma uv-nya, digeser 2 supaya shader tahu itu layar.
import io,json,struct,os,multiprocessing,numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter as kabur
# --- tekstur: 4x4 petak 1024 piksel. Tiap petak digambar berlapis: c warna, h tinggi (128 = rata), r kasar, m logam, t tulisan (menyala waktu malam; 255 = selalu menyala).
# Dari tinggi dihitung peta timbul, kotoran di celah, dan cat yang terkelupas di tepi.
K=1024;G=2;rng=np.random.default_rng(7) # digambar 2x lebih besar lalu dikecilkan supaya tepinya halus
ATLAS={'c':np.zeros((K*4,K*4,3),'f4'),'n':np.zeros((K*4,K*4,3),'f4'),'o':np.zeros((K*4,K*4,3),'f4')}
HURUF=lambda s:ImageFont.truetype(os.environ.get('HURUF_KOKPIT','/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'),int(s*G))
derau=lambda s,n=K:(lambda a:a/a.std())(kabur(rng.standard_normal((n,n)).astype('f4'),s,mode='wrap'))
class Petak:
    def __init__(p,i,c=(128,128,128),r=170,m=0,ox=0,oy=0):
        p.i=i;p.o=(ox,oy);p.L={'c':Image.new('RGB',(K*G,K*G),c),**{k:Image.new('L',(K*G,K*G),v) for k,v in(('h',128),('r',r),('m',m),('t',0))}};p.d={k:ImageDraw.Draw(v) for k,v in p.L.items()}
    def xy(p,a):return[(v+p.o[k%2])*G for k,v in enumerate(a)]
    def g(p,f,a,lebar=None,sudut=None,**L): # satu bentuk di beberapa lapis sekaligus
        for k,v in L.items():
            kw={} if sudut is None else {'radius':sudut*G}
            getattr(p.d[k],f)(p.xy(a),**kw,**({'fill':v} if lebar is None else {'fill':v,'width':int(lebar*G)} if f=='line' else {'outline':v,'width':int(lebar*G)}))
    def kotak(p,x0,y0,x1,y1,s=8,**k):p.g('rounded_rectangle',(x0,y0,x1,y1),sudut=s,**k)
    def bulat(p,x,y,j,**k):p.g('ellipse',(x-j,y-j,x+j,y+j),**k)
    def tulis(p,x,y,t,s=26,c=(226,228,222),n=150,a='mm'):
        for k,v in(('c',c),('t',n)):p.d[k].text(p.xy((x,y)),t,fill=v,font=HURUF(s),anchor=a)
    def baut(p,x,y,r=13):
        p.bulat(x,y,r*1.35,h=104,c=(24,24,25));p.bulat(x,y,r,h=134,c=(92,93,94),r=95,m=190);a=rng.random()*3
        for b in(a,a+np.pi/2):q=(np.cos(b)*r*.62,np.sin(b)*r*.62);p.g('line',(x-q[0],y-q[1],x+q[0],y+q[1]),lebar=r*.26,h=92,c=(20,20,20),m=0)
    def selesai(p,aus=.5,kotor=1,butir=1.,tumpul=1.3):
        A={k:np.asarray(v.resize((K,K),Image.LANCZOS)).astype('f4') for k,v in p.L.items()};h=kabur(A['h'],tumpul)+butir*derau(.8)
        gy,gx=np.gradient(h);n=np.stack([-gx,gy,np.full_like(h,9)],-1);n/=np.linalg.norm(n,axis=-1,keepdims=True)
        cekung=np.clip((kabur(h,9)-h)/26,0,1)*kotor;cembung=np.clip((kabur(A['h'],tumpul)-kabur(A['h'],6)-5)/12,0,1)
        lecet=np.clip((cembung*(1.3+derau(7)*.9+derau(1.6)*.45)-1.1)*3,0,1)*aus;debu=derau(60)*.5+derau(14)*.5
        gores=Image.new('L',(K*G,K*G));d=ImageDraw.Draw(gores)
        for _ in range(int(70*aus)):x,y,a,l=*(rng.random(2)*K*G),rng.random()*6.3,rng.random()**2*220;d.line([x,y,x+np.cos(a)*l,y+np.sin(a)*l],fill=int(40+rng.random()*80),width=1)
        gores=np.asarray(gores.resize((K,K),Image.LANCZOS)).astype('f4')/255*(A['t']<20)
        c=A['c']*(1-.62*cekung)[...,None]*(1+.055*debu+.03*derau(.7))[...,None];c=c*(1-lecet)[...,None]+np.array([138,139,138.])*lecet[...,None];c=c+gores[...,None]*60
        y,x=p.i//4*K,p.i%4*K;s=np.s_[y:y+K,x:x+K]
        ATLAS['c'][s]=c;ATLAS['n'][s]=n*127.5+127.5;ATLAS['o'][s]=np.stack([255-A['t'],A['r']+debu*9-lecet*70-gores*60,A['m']*(1-lecet)+200*lecet],-1)
POLOS,KONSOL,KONSOL2,KONSOL3,KONSOL4,BINGKAI,TOMBOL,KAIN,LAMPU,BULAT,KUNING,LANTAI,SABUK,KULIT=range(14)
for k,v in(('c',255),('n',(128,128,255)),('o',(255,165,0))):ATLAS[k][:K,:K]=v # polos: butir catnya dibuat di shader, menurut letak dalam meter
# panel sakelar: satu petak = 20 cm = 2x2 modul. T sakelar, K kenop, B tombol tekan, D sakelar darurat bertutup merah. Benda 3D-nya dicatat di BENDA
MODUL=[('BAHAN BAKAR','T',('UTAMA','SAYAP','PINDAH','BUANG','SILANG','POMPA')),('LAMPU PANEL','K',('PANEL','LAYAR','SOROT','TANDA')),('MESIN','TK',('KIRI','KANAN','PUTARAN')),('DARURAT','D',('RODA','KANOPI')),
 ('RADIO 1','R',('SUARA','SALUR')),('LISTRIK','T',('GEN KI','GEN KA','AKI','LUAR','CADANG','UJI')),('OKSIGEN','TK',('ALIR','100%','CAMPUR')),('SUHU KABIN','K',('SUHU','ANGIN','KACA','TEKAN')),
 ('AVIONIK','T',('RADAR','INS','IFF','DATA','GPS','ALTI')),('TRIM','K',('GULING','ANGGUK','BELOK','NOL')),('HIDROLIK','B',('SIST 1','SIST 2','KUNCI','REM')),('ANTI ES','TK',('SAYAP','MESIN','PANAS')),
 ('RADIO 2','R',('SUARA','SALUR')),('PERIKSA','B',('LAMPU','API','SAYAP','SUARA')),('LAMPU LUAR','T',('NAV','KEDIP','RODA','FORMASI','EKOR','TAKSI')),('PENDINGIN','TK',('POMPA','KIPAS','LAJU'))]
BENDA={}
for i,sel in enumerate((KONSOL,KONSOL2,KONSOL3,KONSOL4)):
    p=Petak(sel,(13,13,14));B=BENDA[sel]=[]
    for j in(3,0,1,2): # DARURAT duluan: garis kuningnya meluber ke kiri, lalu tertutup modul sebelahnya
        judul,jenis,L=MODUL[i*4+j];ox,oy=p.o=(j%2*512,j//2*512);taruh=lambda x,y,b:B.append(((ox+x)/K,(oy+y)/K,b))
        p.kotak(7,7,504,504,16,c=(36,37,39),h=150,r=165)
        for a in(34,478):
            for b in(34,478):p.baut(a,b,14)
        t=HURUF(30).getlength(judul)/G/2+14;p.g('line',(64,36,256-t,36),lebar=3,c=(200,202,196),t=120);p.g('line',(256+t,36,448,36),lebar=3,c=(200,202,196),t=120);p.tulis(256,36,judul,30)
        def sakelar(x,y,l):p.bulat(x,y,35,c=(25,25,26),h=140);p.bulat(x,y,31,lebar=3,c=(70,71,72));p.tulis(x,y+62,l,24);p.tulis(x,y-58,'NYALA',16,n=110);taruh(x,y,'T')
        def kenop(x,y,l,r=58):
            p.bulat(x,y,r+4,c=(20,20,21),h=140)
            for k in range(11):
                a=(-225+27*k)*np.pi/180;q=(np.cos(a),np.sin(a));p.g('line',(x+q[0]*(r+10),y+q[1]*(r+10),x+q[0]*(r+(24 if k%5==0 else 18)),y+q[1]*(r+(24 if k%5==0 else 18))),lebar=4,c=(215,217,211),t=140)
            p.tulis(x,y+r+32,l,24);taruh(x,y,r/K)
        if jenis=='T':
            for k,l in enumerate(L):sakelar(106+k%3*150,158+k//3*190,l)
        elif jenis=='K':
            for k,l in enumerate(L):kenop(146+k%2*220,150+k//2*190,l,50)
        elif jenis=='TK':sakelar(120,160,L[0]);sakelar(120,350,L[1]);kenop(330,240,L[2],82)
        elif jenis=='B':
            for k,l in enumerate(L):
                x,y=150+k%2*212,160+k//2*180;p.kotak(x-76,y-54,x+76,y+54,10,c=(12,12,13),h=96);p.kotak(x-66,y-44,x+66,y+44,8,c=(58,60,60),h=140,r=120);p.tulis(x,y,l,28);taruh(x,y,'B')
        elif jenis=='D':
            p.kotak(44,84,468,440,10,c=(188,148,18),h=150)
            for a in range(-400,800,70):p.g('polygon',(a,440,a+35,440,a+391,84,a+356,84),c=(24,24,24))
            p.kotak(10,60,40,470,0,c=(36,37,39));p.kotak(472,60,500,470,0,c=(36,37,39));p.kotak(70,108,442,416,10,c=(34,35,37),h=152)
            for k,l in enumerate(L):p.tulis(166+k*180,378,l,30);taruh(166+k*180,240,'D')
        else:
            p.kotak(60,84,452,196,8,c=(6,9,7),h=92,r=50);p.tulis(256,140,('121.500','243.000')[i>1],78,(70,235,110),255)
            for k,l in enumerate(L):kenop(130+k*252,314,l,48)
            for k in range(3):y=256+k*68;p.kotak(226,y-24,286,y+24,6,c=(66,68,68),h=150);p.tulis(256,y,'123'[k],28)
    p.o=(0,0);p.selesai(.55)
# bingkai layar, lima tombol tiap sisi. TOMBOL_TEPI dipakai lagi untuk tombol 3D-nya
p=Petak(BINGKAI,(33,34,36),150);p.kotak(4,4,1019,1019,46,lebar=10,c=(44,45,47),h=112);TEPI=[]
p.kotak(104,104,919,919,14,h=96,c=(8,8,9),r=70)
for k in range(5):
    c=224+k*144
    for a,b in((c,56),(c,967),(56,c),(967,c)):p.kotak(a-40,b-33,a+40,b+33,9,h=92,c=(9,9,10));p.kotak(a-31,b-24,a+31,b+24,7,h=140,c=(70,72,73),r=130);TEPI.append((a,b,31,24))
    for a,b in((c,96),(c,927)):p.g('line',(a-10,b,a+10,b),lebar=4,c=(215,217,211),t=140)
for (a,b),t in zip(((56,56),(967,56),(56,967),(967,967)),('TRG','KTR','SIM','MODE')):p.kotak(a-40,b-40,a+40,b+40,14,h=92,c=(9,9,10));p.bulat(a,b,32,h=142,c=(60,62,63));p.tulis(a,b,t,19);TEPI.append((a,b,30,30))
p.selesai(.6)
# papan angka di bawah HUD: setengah petak atas, lebar 2 tinggi 1
p=Petak(TOMBOL,(33,34,36),150);p.kotak(6,6,1017,505,22,lebar=8,c=(46,47,49),h=112);p.kotak(120,34,904,170,10,c=(5,8,6),h=90,r=50);p.tulis(150,102,'FB-01',84,(70,235,110),255,'lm');p.tulis(874,102,'121.500',84,(70,235,110),255,'rm');KUNCI=[]
for k,t in enumerate('1 2 3 4 5 KTK 6 7 8 9 0 OK'.split()):
    x,y=185+k%6*131,262+k//6*150;p.kotak(x-58,y-64,x+58,y+64,12,c=(8,8,9),h=92);p.kotak(x-48,y-54,x+48,y+54,10,c=(58,60,61),h=142,r=130);p.tulis(x,y,t,60 if len(t)<2 else 38);KUNCI.append((x,y,48,54))
for x in(58,966):
    for y in(50,456):p.baut(x,y,16)
    p.bulat(x,250,42,c=(12,12,13),h=100);p.tulis(x,325,'TRG' if x<99 else 'SUARA',24)
BENDA[TOMBOL]=[(58/K,250/K,34/K),(966/K,250/K,34/K)];p.selesai(.6)
# kain jok: anyaman, lajur berjahit, dan pinggiran
p=Petak(KAIN,(150,152,140),225)
for a in range(0,K,146):p.g('line',(0,a,K,a),lebar=12,h=70,c=(88,90,80));[p.g('line',(b,a+w,b+13,a+w),lebar=4,h=170,c=(196,192,168)) for b in range(4,K,24) for w in(-17,17)]
p.kotak(10,10,1013,1013,30,lebar=16,h=165,c=(104,106,96));A=np.asarray(p.L['h']).astype('f4');y,x=np.mgrid[:K*G,:K*G]/G;A+=34*np.sin(np.pi*(y%146)/146)-17+9*np.sin(x*2*np.pi/7)*np.sin(y*2*np.pi/7);p.L['h']=Image.fromarray(np.clip(A,0,255).astype('uint8'));p.selesai(0,1,2.5,.7)
# lampu peringatan, semuanya padam: 4x6 lampu, satu petak 15 cm
p=Petak(LAMPU,(18,18,19))
for k,t in enumerate('API KI,API KA,PANAS,MINYAK,HIDROLIK,GEN KI,GEN KA,AKI,OKSIGEN,KANOPI,RODA,FLAP,SAYAP,TEKANAN,ANTI ES,SUHU,RADAR,INS,IFF,DATA,KURSI,KAIL,REM,SIAP'.split(',')):
    x,y=128+k%4*256,85+k//4*170.6;w=((168,52,40),(176,122,34),(64,138,72))[0 if k<3 else 2 if k>20 else 1];p.kotak(x-120,y-77,x+120,y+77,10,h=150,c=(46,47,48));p.kotak(x-106,y-63,x+106,y+63,8,h=128,c=tuple(v//6+12 for v in w),r=80);p.tulis(x,y,t,42,w,0)
p.selesai(.4)
p=Petak(BULAT,(40,41,43),150);p.kotak(4,4,1019,1019,60,lebar=10,c=(50,51,53),h=110);p.bulat(511,511,486,h=158,c=(28,29,30));p.bulat(511,511,452,h=110,c=(10,10,11)) # rumah jam bulat
for a in(78,945):
    for b in(78,945):p.baut(a,b,38)
p.selesai(.6)
p=Petak(KUNING,(206,160,20),140)
for a in range(-K,K,256):p.g('polygon',(a,K,a+128,K,a+128+K,0,a+K,0),c=(22,22,22))
p.selesai(.8)
p=Petak(LANTAI,(120,122,124),150) # pelat lantai anti selip
for a in range(16):
    for b in range(16):x,y=32+a*64,32+b*64;s=1 if (a+b)%2 else -1;p.g('line',(x-17,y-17*s,x+17,y+17*s),lebar=11,h=176,c=(140,142,143),m=60)
p.selesai(1,1.3)
p=Petak(SABUK,(148,143,112),215) # anyaman sabuk
A=np.full((K*G,K*G),128.);y,x=np.mgrid[:K*G,:K*G]/G;A+=26*np.sin(x*2*np.pi/64)*.6+18*np.sin((np.abs(x%128-64)+y)*2*np.pi/32);p.L['h']=Image.fromarray(A.astype('uint8'));p.kotak(60,-9,90,1040,0,c=(110,105,80));p.kotak(934,-9,964,1040,0,c=(110,105,80));p.selesai(0,1,2,.8)
p=Petak(KULIT,(44,44,46),205) # pinggiran penutup panel, berjahit
p.g('line',(0,512,K,512),lebar=40,h=60);[p.kotak(a,y-14,a+84,y+14,14,h=190,c=(150,146,128)) for a in range(22,K,128) for y in(400,624)];p.selesai(0,1,2)
# --- bentuk
MESH={};T=None
def mulai(nama):
    global T;T=MESH[nama]={'padat':[],'layar':[]}
# warna ke-4 = bahan, dibaca shader di game.html: 1 cat bertekstur, .75 logam, .5 plastik/karet, .25 kain atau yang teksturnya sudah lengkap
def tri(P,U,c,petak=POLOS,ke='padat'): # petak: nomor, atau (nomor, x0, y0, x1, y1) kalau cuma sebagian petak
    P=np.asarray(P,float).reshape(-1,3,3);U=np.asarray(U,float).reshape(-1,3,2)
    n=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]);l=np.linalg.norm(n,axis=1);k=l>1e-9;P,U,n=P[k],U[k],n[k]/l[k,None]
    b=(n*P.mean(1)).sum(1)>0 # cuma dilihat dari titik nol, jadi semua muka dihadapkan ke sana
    P[b]=P[b][:,[0,2,1]];U[b]=U[b][:,[0,2,1]];n[b]*=-1
    if petak is not None:
        i,*q=petak if isinstance(petak,tuple) else (petak,.3,.3,.7,.7) if petak==POLOS else (petak,0,0,1,1);U=np.array(q[:2])+U*(np.array(q[2:])-q[:2]);U=(np.array([i%4,i//4])+.004+U*.992)/4
    c=np.broadcast_to([*c[:3],c[3] if len(c)>3 else 1],(*P.shape[:2],4));T[ke].append((P,np.repeat(n[:,None],3,1),U,c))
def segi(a,b,c,d,w,petak=POLOS,**k): # segi empat: kiri atas, kanan atas, kanan bawah, kiri bawah dilihat pilot
    tri([a,b,c,a,c,d],[(0,0),(1,0),(1,1),(0,0),(1,1),(0,1)],w,petak,**k)
def jala(G,w,petak=POLOS,ulang=(1,1),**k): # jala titik (baris, kolom, 3)
    G=np.asarray(G,float)
    for i in range(len(G)-1):
        for j in range(len(G[0])-1):
            u=[(j%ulang[1])/ulang[1],(i%ulang[0])/ulang[0]];e,f=1/ulang[1],1/ulang[0]
            tri([G[i,j],G[i,j+1],G[i+1,j+1],G[i,j],G[i+1,j+1],G[i+1,j]],[u,(u[0]+e,u[1]),(u[0]+e,u[1]+f),u,(u[0]+e,u[1]+f),(u[0],u[1]+f)],w,petak,**k)
def kotak(c,s,w,petak=POLOS,miring=0,tumpul=.15,**k): # balok bertepi tumpul. miring: putar di sumbu kanan, atasnya ke depan
    s=np.array(s)/2;t=tumpul*s.min()*2;v=np.array([[0,np.cos(miring),np.sin(miring)],[0,-np.sin(miring),np.cos(miring)]])
    p=lambda a,b,z:np.array(c)+np.array([a,0,0])+v[0]*b+v[1]*z
    for z in(-1,1):segi(*[p(a*(s[0]-t),b*(s[1]-t),z*s[2]) for a,b in((-1,1),(1,1),(1,-1),(-1,-1))],w,petak,**k)
    I=[(a*(s[0]-t),b*(s[1]-t)) for a,b in((-1,1),(1,1),(1,-1),(-1,-1))];O=[(-s[0],s[1]-t),(-s[0]+t,s[1]),(s[0]-t,s[1]),(s[0],s[1]-t),(s[0],-s[1]+t),(s[0]-t,-s[1]),(-s[0]+t,-s[1]),(-s[0],-s[1]+t)]
    N=[I[0],I[0],I[1],I[1],I[2],I[2],I[3],I[3]]
    jala([[p(*q,z) for q in(*L,L[0])] for L,z in((N,-s[2]),(O,-s[2]+t),(O,s[2]-t),(N,s[2]))],w,POLOS,**k)
def batang(P,r,w,n=16,tutup=True,**k): # pipa lewat titik-titik P, jari-jari boleh beda tiap titik
    P=np.asarray(P,float);r=np.broadcast_to(r,len(P));C=[]
    for i in range(len(P)):
        a=P[min(i+1,len(P)-1)]-P[max(i-1,0)];a/=np.linalg.norm(a);x=np.cross(a,[0,0,1] if abs(a[2])<.9 else [1,0,0]);x/=np.linalg.norm(x);y=np.cross(a,x)
        C.append([P[i]+r[i]*(np.cos(t)*x+np.sin(t)*y) for t in np.linspace(0,2*np.pi,n+1)])
    if tutup:C=[[P[0]]*(n+1),*C,[P[-1]]*(n+1)]
    jala(C,w,**k)
HITAM=(.021,.0215,.023);KARET=(.016,.016,.017,.5);ABU=(.075,.08,.086);ABU2=(.1,.106,.112);LOGAM=(.42,.42,.42,.75);TOSKA=(.045,.15,.155);HIJAU=(.3,.34,.25,.25);TEKS=(1,1,1,.25);PUTIH=(.75,.75,.7,.5);MERAH=(.42,.015,.012,.5);KUNING_=(.5,.35,.02,.5)
# benda kecil di atas bidang. f(u,v): titik di bidang, u ke kanan dan v ke bawah, 0-1
def bidang(a,b,c,d):a,b,c,d=(np.array(q,float) for q in(a,b,c,d));return lambda u,v:(a*(1-u)+b*u)*(1-v)+(d*(1-u)+c*u)*v
def arah(f):
    o=f(.5,.5);x=f(1,.5)-f(0,.5);y=f(.5,0)-f(.5,1);n=np.cross(x,y);n/=np.linalg.norm(n);n*=-np.sign(n@o);return o,x/np.linalg.norm(x),y/np.linalg.norm(y),n
def timbul(f,u0,v0,u1,v1,t,petak,w=TEKS,sisi=KARET): # tombol: mukanya memakai potongan tekstur yang sama dengan bidangnya
    n=arah(f)[3];A=[(u0,v0),(u1,v0),(u1,v1),(u0,v1)];m=np.array([(u0+u1)/2,(v0+v1)/2]);D=[f(*a) for a in A];B=[f(*a)+n*t*.75 for a in A];C=[f(*(m+(np.array(a)-m)*.88))+n*t for a in A]
    for i in range(4):
        j=(i+1)%4;segi(B[i],B[j],D[j],D[i],sisi);segi(C[i],C[j],B[j],B[i],sisi)
    segi(*C,w,petak)
def putaran(o,x,y,n,r,w=KARET): # kenop bergerigi dengan garis penunjuk
    t=rng.random()*4.2-3.7;q=np.cos(t)*x-np.sin(t)*y;s=np.cross(n,q);batang([o,o+n*.0035,o+n*.004,o+n*(.006+r*.9),o+n*(.007+r*.95)],[r*1.12,r*1.1,r*.93,r*.88,r*.76],w,18)
    h=o+n*(.0074+r*.95);segi(h+q*r*.74+s*r*.07,h+q*r*.74-s*r*.07,h-s*r*.07,h+s*r*.07,PUTIH)
def benda(f,petak,jendela,skala,lewati=None): # memasang benda 3D di tempat yang digambar di tekstur
    o,x,y,n=arah(f);x0,y0,x1,y1=jendela
    for u,v,b in BENDA.get(petak,()):
        if not(x0<u<x1 and y0<v<y1):continue
        g=lambda a,c:f((a-x0)/(x1-x0),(c-y0)/(y1-y0));o=g(u,v)
        if lewati and max(abs(o-lewati[0])/lewati[1])<1:continue # di bawah stik atau tuas gas
        if b=='T':
            k=1 if rng.random()<.6 else -1;d=n*.9+y*.42*k;batang([o,o+n*.0028],[.0068*skala]*2,LOGAM,6);batang([o+n*.002,o+d*.008,o+d*.017,o+d*.0195],np.array([.0019,.0021,.0034,.0024])*skala,LOGAM,10)
        elif b=='B':timbul(g,u-66/K,v-44/K,u+66/K,v+44/K,.0045,(petak,u-66/K,v-44/K,u+66/K,v+44/K))
        elif b=='D':timbul(g,u-58/K,v-98/K,u+58/K,v+98/K,.013,POLOS,MERAH,MERAH);e=g(u,v)+n*.013;batang([e-y*.012-x*.008,e-y*.012-x*.008+n*.006,e-y*.012+x*.008+n*.006,e-y*.012+x*.008],.0016,MERAH,8)
        else:putaran(o,x,y,n,b*.2*skala)
def skrup(o,n,x,r=.0042):
    y=np.cross(n,x);batang([o,o+n*.0011,o+n*.0013],[r,r,r*.8],LOGAM,9);a=rng.random()*3;q=np.cos(a)*x+np.sin(a)*y;s=np.cross(n,q);h=o+n*.0015;segi(h+q*r*.75+s*r*.16,h+q*r*.75-s*r*.16,h-q*r*.75-s*r*.16,h-q*r*.75+s*r*.16,(.01,.01,.01,.5))
def bantal(a,b,c,d,t,w=HIJAU,n=12): # jok empuk
    f=bidang(a,b,c,d);m=arah(f)[3];v=np.linspace(0,1,n+1);h=lambda q:1-abs(2*q-1)**5;jala([[f(x,y)+m*t*h(x)*h(y) for x in v] for y in v],w,KAIN,(n,n))

# bidang panel depan: y dari -.17 turun, bagian bawahnya sedikit mendekat ke pilot
PZ=lambda y,maju=0:.70+(y+.17)*.2-maju
def dipanel(r,y,b,t,w,petak,maju=.004,**k):segi(*[(r+a*b/2,y+c*t/2,PZ(y+c*t/2,maju)) for a,c in((-1,1),(1,1),(1,-1),(-1,-1))],w,petak,**k)
# sel kanvas di game.html: x, y, lebar, tinggi (0-1, y dari atas)
SEL={k:(x/6,y/4,a/6,a/4) for k,x,y,a in(('adi',0,0,2),('hsi',2,0,2),('mesin',0,2,2),('kec',2,2,1),('tinggi',3,2,1),('vsi',2,3,1),('g',3,3,1),('peta',4,0,2),('pesan',4,2,1),('posisi',5,2,1))}
def jendela(b,t,nx,ny,rasio,ideal): # berapa kolom dan baris yang paling pas supaya tulisannya tidak gepeng
    return min(((i,j) for i in range(1,nx+1) for j in range(1,ny+1)),key=lambda q:abs(np.log(b/q[0]/(t/q[1])/rasio))+.35*abs(np.log(b/q[0]/ideal)))
def sudutnya(r,y,b,t,maju=.004):return[(r+a*b/2,y+c*t/2,PZ(y+c*t/2,maju)) for a,c in((-1,1),(1,1),(1,-1),(-1,-1))]
def tebal(r,y,b,t,m0,m1,w=HITAM): # sisi samping kotak alat
    A,B=sudutnya(r,y,b,t,m0),sudutnya(r,y,b,t,m1)
    for i in range(4):j=(i+1)%4;segi(A[i],A[j],B[j],B[i],w)
def papan(jenis,r,y,b,t):
    if jenis=='T':petak,q=TOMBOL,(0,0,1,.5)
    elif jenis=='W':i,j=jendela(b,t,4,6,1.5,.032);x,z=rng.integers(5-i),rng.integers(7-j);petak,q=LAMPU,(x/4,z/6,(x+i)/4,(z+j)/6)
    else:i,j=jendela(b,t,2,2,1,.085);x,z=rng.integers(3-i),rng.integers(3-j);petak,q=int(rng.choice([KONSOL,KONSOL2,KONSOL3,KONSOL4])),(x/2,z/2,(x+i)/2,(z+j)/2)
    S=sudutnya(r,y,b,t,.007);segi(*S,TEKS,(petak,*q));tebal(r,y,b,t,.007,0);f=bidang(*S);benda(f,petak,q,b/(q[2]-q[0])/.2)
    if jenis=='T':
        for u,v,a,c in KUNCI:u,v,a,c=u/K,v/K*2,a/K,c/K*2;timbul(f,u-a,v-c,u+a,v+c,.004,(TOMBOL,u-a,(v-c)/2,u+a,(v+c)/2))
LUB=104/K # lubang layar di petak BINGKAI
def layar(sel,r,y,s):
    x0,y0,a,b=SEL[sel];e=s/(1-2*LUB);S=sudutnya(r,y,e,e,.014);f=bidang(*S);v=[0,LUB,1-LUB,1];tebal(r,y,e,e,.014,0);tebal(r,y,s,s,.014,.006,KARET)
    for i in range(3):
        for j in range(3):
            if(i,j)!=(1,1):segi(f(v[i],v[j]),f(v[i+1],v[j]),f(v[i+1],v[j+1]),f(v[i],v[j+1]),TEKS,(BINGKAI,v[i],v[j],v[i+1],v[j+1]))
    for u,w,p,q in TEPI:
        if s>.1:timbul(f,(u-p)/K,(w-q)/K,(u+p)/K,(w+q)/K,.0028,(BINGKAI,(u-p)/K,(w-q)/K,(u+p)/K,(w+q)/K))
    P=sudutnya(r,y,s,s,.0075);U=[(2+x0,y0),(2+x0+a,y0),(2+x0+a,y0+b),(2+x0,y0+b)];tri([P[i] for i in(0,1,2,0,2,3)],[U[i] for i in(0,1,2,0,2,3)],(1,1,1),None,'layar')
def jam(sel,r,y,s): # alat bulat. uv digeser 4: kena cahaya seperti benda biasa, bukan layar yang menyala
    x0,y0,a,b=SEL[sel];S=sudutnya(r,y,s*1.2,s*1.2,.006);segi(*S,TEKS,BULAT);tebal(r,y,s*1.2,s*1.2,.006,0);n=40;q=lambda t,k=.5:(r+np.cos(t)*s*k,y+np.sin(t)*s*k)
    for i in range(n):
        t=[i*2*np.pi/n,(i+1)*2*np.pi/n];A=[(r,y),q(t[0]),q(t[1])];U=[(.5,.5),*[(.5+.5*np.cos(v),.5-.5*np.sin(v)) for v in t]]
        tri([(u,v,PZ(v,.0068)) for u,v in A],[(4+x0+u*a,y0+v*b) for u,v in U],(1,1,1),None,'layar')
    jala([[(*q(t,k),PZ(q(t,k)[1],m)) for t in np.linspace(0,2*np.pi,n+1)] for k,m in((.495,.0065),(.5,.016),(.515,.019),(.535,.019),(.55,.016),(.555,.005))],HITAM)
def kenop(r,y,s=.011):f=bidang(*sudutnya(r,y,.02,.02,0));putaran(*arah(f),s)
# --- satu pesawat. W: setengah lebar badan di bibir kokpit, zb: ujung belakang lubang kanopi
def pesawat(nama,W,zb,cat,alat,hud=1,busur=None,tutup=HITAM):
    mulai(nama);L=lambda z:W*(1-.12*max(0,z-.15)) # badan menyempit ke depan
    Z=[1.25,1.05,.85,.65,.45,.25,.05,-.2,-.45,-.7,-1,zb]
    for q in(-1,1): # bibir kokpit, dari dinding dalam sampai menutup badan pesawat
        jala([[(q*(L(z)+o),y,z) for o,y in((.03,-.56),(-.03,-.34),(-.045,-.29),(-.03,-.272),(.0,-.275),(.05,-.33),(.17,-.46))] for z in Z],cat)
        batang([(q*(L(z)-.025),-.268,z) for z in Z],.012,KARET) # karet kanopi
        for z0,z1 in((.64,.33),(.32,.01),(0,-.31)): # pelat dinding bersekrup, pipa di atasnya
            d=lambda y,z:(q*(L(z)+.03-(y+.56)/.22*.06),y,z);f=bidang(d(-.352,z0),d(-.352,z1),d(-.53,z1),d(-.53,z0));timbul(f,.01,.03,.99,.97,.004,POLOS,cat,cat);o,x,_,n=arah(f)
            for u in(.05,.35,.65,.95):
                for v in(.1,.9):skrup(f(u,v)+n*.004,n,x,.0036)
        batang([(q*(L(z)-.018),-.338-.002*np.sin(z*40),z) for z in np.linspace(.7,-.45,24)],.0045,(.02,.02,.021,.5))
        for z in(.6,.4,.2,0,-.2,-.4):kotak((q*(L(z)-.016),-.338,z),(.018,.014,.01),LOGAM)
    w=L(.7)-.03
    # panel depan dan tiang tengah
    A=np.linspace(-1,1,17);jala([[(a*w,y,PZ(y)) for a in A for y in [v if v<-.4 else v-.055*abs(a)**3.2]] for v in(-.172,-.5)],cat)
    n=arah(bidang(*sudutnya(0,-.3,.1,.1,0)))[3]
    for a in(-.95,-.5,.5,.95):
        for y in(-.245,-.31,-.375,-.44,-.49):skrup(np.array([a*w,y,PZ(y)]),n,np.array([1,0,0.]))
    kotak((0,-.72,.71),(.25,.5,.16),cat);q=[(-.11,-.645,.626),(.11,-.645,.626),(.11,-.865,.626),(-.11,-.865,.626)];segi(*q,TEKS,KONSOL2);benda(bidang(*q),KONSOL2,(0,0,1,1),1.1)
    # penutup panel: melengkung, ujung dekat pilot tebal dan dilapis karet
    B=lambda z,h:[(a*(w+.05),h-.055*abs(a)**3.2,z-(.02*(1-a*a) if z<.7 else 0)) for a in A]
    jala([B(.66,-.172),B(.652,-.169),B(.649,-.162),B(.652,-.155),B(.66,-.152)],tutup);jala([B(.66,-.152),B(.70,-.1502)],TEKS,(KULIT,.0625,.1,.9375,.9));jala([B(.70,-.1502),B(.75,-.15),B(.87,-.165),B(1.0,-.19),B(1.15,-.25),B(1.3,-.34),B(1.3,-.6)],tutup)
    jala([B(.66,-.172),B(.71,-.174)],(.01,.01,.01))
    for jenis,sel,*x in alat:
        if jenis=='L':layar(sel,*x)
        elif jenis=='J':jam(sel,*x)
        elif jenis=='K':kenop(*[float(v) for v in(sel,*x)])
        else:papan(jenis,*x)
    if hud: # kotak proyektor, kaca miring, dan dua penyangga
        y0=-.15;t=.05 if hud>0 else .016;kotak((0,y0+t/2-.02,.72),(.17,t,.16 if hud<0 else .2),HITAM,tumpul=.2);segi((-.06,y0+t-.018,.79),(.06,y0+t-.018,.79),(.06,y0+t-.018,.66),(-.06,y0+t-.018,.66),(.01,.02,.02,.5))
        g=abs(hud)*.15;z=lambda y:.70-(y-y0)*.38
        if hud<0: # F-22: kaca tinggi berbingkai lengkung tebal, dicocokkan dengan foto kokpit asli dari pemilik
            P=[(-g*1.05,y0-.01,z(y0))]+[(np.cos(t)*g*(1.04-.06*np.sin(t)),.03+.095*np.sin(t),z(.03+.095*np.sin(t))) for t in np.linspace(np.pi,0,49)]+[(g*1.05,y0-.01,z(y0))]
            batang(P,.0075,HITAM)
            for a,b in zip(P,P[1:]):tri([a,b,(0,-.02,z(-.02))],[(0,0),(0,0),(0,0)],(.5,.85,.65,.06),ke='layar')
            return ekor(L,zb,busur,tutup)
        b=[(a*g*(1 if y<.06 else .86),y,z(y)) for a,y in((-1,.1),(1,.1),(1,y0+.03),(-1,y0+.03))];segi(*b,(.5,.85,.65,.07),ke='layar')
        for q in(-1,1):batang([(q*g,y0-.01,z(y0)),(q*g,.06,z(.06)),(q*g*.9,.1,z(.1))],.0045,LOGAM)
        batang([(-g*.9,.1,z(.1)),(g*.9,.1,z(.1))],.003,LOGAM)
    ekor(L,zb,busur,tutup)
def ekor(L,zb,busur,tutup):
    for z0,z1,h,tb in busur or[]: # rangka kaca: kaki di z0, puncak di z1 setinggi h
        t=np.linspace(-.12,np.pi+.12,41);R=L(z0)-.02;P=[(np.cos(a)*R,-.27+np.sin(a)*(h+.27),z0+(z1-z0)*max(0,np.sin(a))) for a in t]
        jala([[np.array(p)*k+np.array([0,0,dz]) for p in P] for k,dz in((1,tb/2),(.972,tb/2),(.965,tb/2-.007),(.965,.007-tb/2),(.972,-tb/2),(1,-tb/2))],tutup)
    # di belakang kursi: lantai penutup sampai ujung lubang kanopi
    jala([[(a*(L(z)-.04),-.262,z) for a in(-1,0,1)] for z in(-.5,-1,zb)],ABU)
STIK={'stikTengah':(0,-.72,.3),'stikSamping':(.325,-.545,.3),'gas':(-.33,-.57,.22)}
def tetap(nama,cat): # lantai, konsol samping, kursi, pedal
    mulai(nama);jala([[(a,-1.12,z) for a in np.linspace(-.45,.45,5)] for z in np.linspace(1,-.55,8)],(.3,.3,.3,.25),LANTAI)
    segi((-.45,-.3,1),(.45,-.3,1),(.45,-1.12,1),(-.45,-1.12,1),HITAM)
    for q in(-1,1):
        jala([[(q*.40,-.36,z),(q*.43,-.56,z),(q*.43,-1.12,z)] for z in(1.03,.3,-.5)],cat)
        kotak((q*.325,-.83,.02),(.21,.56,1.22),cat,tumpul=.02)
        batang([(q*.405,-.47,.9),(q*.41,-.475,.4),(q*.405,-.47,-.1),(q*.41,-.48,-.5)],.009,KARET);batang([(q*.407,-.5,.9),(q*.412,-.505,.3),(q*.41,-.5,-.5)],.006,(.3,.29,.25,.5)) # kabel dan pipa di dinding
        for z in(.7,.35,0,-.35):kotak((q*.41,-.487,z),(.03,.06,.016),LOGAM)
        for i in range(4):
            z=.42-i*.2;a,b=q*.325-.1,q*.325+.1;y=-.546;S=[(a,y,z+.199),(b,y,z+.199),(b,y,z),(a,y,z)];k=(KONSOL,KONSOL2,KONSOL3,KONSOL4)[(i+(2 if q>0 else 0))%4]
            segi(*S,TEKS,k);benda(bidang(*S),k,(0,0,1,1),1,(np.array(STIK['stikSamping' if q>0 else 'gas']),np.array([.065,1,.065] if q>0 else [.033,1,.12])))
        kotak((q*.15,-.93,.85),(.11,.16,.02),LOGAM,miring=-.4);f=bidang(*[(q*.15+a*.05,-.93+b*.07,.84-b*.03) for a,b in((-1,1),(1,1),(1,-1),(-1,-1))]);segi(f(0,0),f(1,0),f(1,1),f(0,1),(.25,.25,.25,.25),LANTAI) # pedal
        batang([(q*.15,-1.1,.9),(q*.15,-.93,.87)],.012,ABU)
        batang([(q*.2,-.64,.05),(q*.2,-.62,.18),(q*.14,-.62,.22)],.011,KUNING_) # pegangan kursi lontar
        kotak((q*.205,-.74,-.02),(.03,.16,.5),ABU2,tumpul=.2)
        batang([(q*.2,-.72,-.5),(q*.2,.17,-.52)],.018,LOGAM);batang([(q*.05,.11,-.37),(q*.07,.07,-.285),(0,.045,-.28)],.007,KUNING_)
        P=[(.11,.0,-.3),(.1,-.1,-.262),(.092,-.25,-.236),(.08,-.4,-.2),(.06,-.52,-.16),(.03,-.6,-.1)];jala([[(q*x+e,y,z) for e in(-.024,.024)] for x,y,z in P],(1,1,1,.25),SABUK) # sabuk bahu, lalu sabuk pinggang
        jala([[(q*x,y+e*.3,z+e) for e in(.022,-.022)] for x,y,z in((.19,-.66,-.16),(.12,-.625,-.12),(.03,-.61,-.08))],(1,1,1,.25),SABUK);kotak((q*.088,-.3,-.222),(.06,.035,.012),LOGAM,miring=-.2,tumpul=.3)
    kotak((0,-.74,-.02),(.38,.1,.44),ABU);kotak((0,-.38,-.41),(.44,.8,.1),ABU,miring=-.22);kotak((0,-.42,-.34),(.37,.64,.07),KARET,miring=-.22);kotak((0,-.03,-.35),(.3,.2,.09),KARET,tumpul=.25);kotak((0,.0,-.44),(.36,.3,.12),ABU)
    bantal((-.18,-.695,.19),(.18,-.695,.19),(.18,-.685,-.22),(-.18,-.685,-.22),.035);bantal((-.17,-.12,-.235),(.17,-.12,-.235),(.17,-.69,-.36+.13),(-.17,-.69,-.36+.13),.03);bantal((-.14,.06,-.303),(.14,.06,-.303),(.14,-.12,-.303),(-.14,-.12,-.303),.022)
    batang([(0,-.605,-.085),(0,-.585,-.075)],[.032,.028],LOGAM,24);batang([(0,-.585,-.075),(0,-.58,-.073)],[.018,.016],MERAH,16) # kepala sabuk
    batang([(-.05,-.69,.2),(-.05,-.655,.215),(-.03,-.635,.222),(.03,-.635,.222),(.05,-.655,.215),(.05,-.69,.2)],.0085,TEKS,petak=KUNING) # tuas lontar di antara paha
def stik(nama,samping): # titik nol node = pangkal stik
    mulai(nama);o=np.array(STIK[nama]);b=lambda P,r,w,n=20:batang(np.array(P)+o,r,w,n)
    if samping:b([(0,-.002,0),(0,.008,0)],[.055,.05],HITAM,28);b([(0,.008,0),(0,.016,0),(0,.018,0),(0,.027,0),(0,.029,0),(0,.038,0)],[.038,.036,.03,.03,.025,.022],KARET);h=.02
    else:b([(0,0,0),*[(0,.008*i,0) for i in range(1,9)]],[.058-.0045*i+(.004 if i%2 else 0) for i in range(9)],KARET,28);b([(0,.05,0),(0,.2,.03),(0,.27,-.01)],.013,LOGAM);h=.25
    b([(0,h,0),(0,h+.008,0),(0,h+.012,0),(0,h+.03,.002),(0,h+.05,.005),(0,h+.07,.008),(0,h+.09,.008),(0,h+.11,.004),(0,h+.125,-.001),(0,h+.14,-.005),(0,h+.152,-.008),(0,h+.158,-.01)],[.027,.027,.022,.0205,.0195,.019,.0205,.023,.0265,.027,.022,.012],KARET,28)
    b([(0,h+.03,-.012),(0,h+.032,-.032),(0,h+.026,-.036)],[.006,.016,.012],KARET,16) # ganjal telapak
    b([(.011,h+.146,-.016),(.012,h+.16,-.022)],[.0065,.0058],MERAH,14);b([(-.01,h+.15,-.012),(-.011,h+.158,-.015),(-.0112,h+.162,-.0165)],[.0045,.004,.0075],LOGAM,14);b([(-.012,h+.128,-.022),(-.013,h+.129,-.03)],[.006,.0045],(.3,.3,.3,.5),14);b([(.012,h+.128,-.022),(.013,h+.129,-.029)],[.0055,.0055],LOGAM,6)
    b([(0,h+.105,.022),(0,h+.098,.036),(0,h+.082,.036),(0,h+.076,.024)],.0042,MERAH,12)
# di balik stik muka-mukanya tetap dihadapkan ke mata, karena titik dihitung dari mata lalu dikurangi pangkal waktu ditulis
stik('stikTengah',0);stik('stikSamping',1)
mulai('gas');o=np.array(STIK['gas']);kotak(o+(0,.027,0),(.05,.008,.2),HITAM);batang(o+[(0,.02,0),(0,.11,0)],.011,LOGAM)
for a in(-.027,.027): # dua tuas gas berdempetan
    batang(o+[(a-.0255,.135,0),(a-.022,.135,0),(a+.022,.135,0),(a+.0255,.135,0)],[.022,.029,.029,.022],KARET,28);batang(o+[(a-.021,.137,-.027),(a-.021,.139,-.033),(a+.021,.139,-.033),(a+.021,.137,-.027)],.0045,KARET,10)
batang(o+[(.05,.14,-.012),(.06,.14,-.013)],[.0095,.008],LOGAM,18);batang(o+[(.027,.15,-.022),(.027,.16,-.031)],[.007,.006],MERAH,14);batang(o+[(-.03,.15,-.022),(-.03,.157,-.03)],[.008,.007],(.3,.3,.3,.5),14)
tetap('umum',ABU);tetap('umumRusia',TOSKA)
samping=lambda r,y=-.255,s=.088:[('J','kec',-r,y,s),('J','g',-r,y-.115,s),('J','tinggi',r,y,s),('J','vsi',r,y-.115,s)]
kn=lambda*p:[('K',a,y) for a,y in p]
BUSUR=(.72,.3,.17,.035);BLK=(-.5,-.55,.2,.06)
pesawat('jet',.345,-1.65,ABU,[('T','',0,-.222,.17,.09),('L','pesan',-.145,-.222,.072),('L','posisi',.145,-.222,.072),('L','peta',0,-.37,.155),('L','adi',-.19,-.355,.13),('L','hsi',.19,-.355,.13),('L','mesin',0,-.55,.125)],hud=-.95,busur=[BLK])
pesawat('f35',.40,-1.95,ABU,[('L','hsi',-.214,-.30,.17),('L','adi',0,-.30,.17),('L','mesin',.214,-.30,.17)],hud=0,busur=[(.66,.42,.17,.03),BLK])
pesawat('f18',.345,-2.85,ABU2,[('L','mesin',-.195,-.29,.135),('L','adi',.195,-.29,.135),('T','',0,-.24,.15,.12),('L','hsi',0,-.395,.13),('W','',-.195,-.405,.13,.045),('J','tinggi',.16,-.425,.06),('J','kec',.235,-.425,.06)],busur=[BUSUR,BLK])
pesawat('f16',.32,-2.1,ABU2,[('L','mesin',-.185,-.325,.12),('L','hsi',.185,-.325,.12),('J','adi',0,-.33,.11),('T','',0,-.222,.16,.075),('J','kec',-.085,-.43,.06),('J','tinggi',.085,-.43,.06),('J','vsi',0,-.445,.06),('W','',-.185,-.222,.13,.04),('W','',.185,-.222,.13,.04)],busur=[BLK])
pesawat('f15',.375,-2.75,ABU2,[('J','adi',0,-.28,.135),('J','hsi',0,-.43,.125),*samping(.13),('L','mesin',-.255,-.29,.11),('W','',.255,-.25,.12,.07),('S','',.255,-.36,.12,.12),('S','',-.255,-.42,.12,.07)],busur=[BUSUR,BLK])
pesawat('f14',.34,-2.8,ABU,[('L','adi',0,-.275,.15),('L','hsi',0,-.445,.12),*samping(.155,s=.09),('S','',-.25,-.31,.08,.2),('W','',.25,-.25,.08,.08),('S','',.25,-.38,.08,.14)],busur=[BUSUR,BLK])
pesawat('mig29',.35,-1.15,TOSKA,[('J','adi',0,-.265,.13),('J','hsi',0,-.415,.125),*samping(.13,-.25,.09),('L','mesin',-.245,-.27,.1),('W','',.245,-.24,.1,.07),('S','',.245,-.34,.1,.11),('S','',-.245,-.395,.1,.1)],hud=.85,busur=[BUSUR,BLK])
pesawat('su57',.46,-1.05,ABU2,[('L','adi',-.165,-.32,.215),('L','hsi',.165,-.32,.215),('L','mesin',0,-.49,.1),*kn((-.03,-.42),(0,-.42),(.03,-.42))],hud=1.1,busur=[BUSUR,BLK])
pesawat('sr71',.37,-1.05,ABU2,[('J','adi',0,-.27,.14),('J','hsi',0,-.425,.13),*samping(.14,s=.1),('L','mesin',-.255,-.29,.105),('W','',.255,-.25,.1,.08),('S','',.255,-.37,.1,.12),('S','',-.255,-.415,.1,.1)],hud=0,busur=[(.72,.42,.14,.07),(-.5,-.5,.17,.09)])
batang([(0,-.2,1.05),(0,.145,.42)],.022,HITAM) # SR-71: tiang di tengah kaca depan
# --- haluskan normal, pecah segitiga besar, lalu hitung gelapnya sudut-sudut
def halus(P,n):
    l=np.linalg.norm(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]),axis=1);_,i=np.unique(P.reshape(-1,3).round(5),axis=0,return_inverse=True);i=i.ravel();u=np.argsort(i,kind='stable');F=np.repeat(n[:,0],3,0);A=np.repeat(l,3);o=F.copy()
    for q in np.split(u,np.flatnonzero(np.diff(i[u]))+1):
        if len(q)>1:f=F[q];v=((f@f.T>.66)*A[q])@f;o[q]=v/(np.linalg.norm(v,axis=1,keepdims=True)+1e-12)
    return o.reshape(-1,3,3)
def pecah(V,batas=.055): # V: (segitiga, 3, angka). Sisi yang dipotong cuma tergantung panjangnya, jadi tetangganya ikut terpotong di titik yang sama
    while 1:
        L=np.stack([np.linalg.norm(V[:,(i+1)%3,:3]-V[:,i,:3],axis=1) for i in range(3)],1)>batas;n=L.sum(1)
        if not n.any():return V
        out=[V[n==0]]
        for k in(1,2,3):
            W=V[n==k];M=L[n==k]
            if not len(W):continue
            s=np.argmax(M,1) if k==1 else (np.argmin(M,1)+1)%3 if k==2 else np.zeros(len(W),int);a,b,c=(W[np.arange(len(W)),(s+i)%3] for i in range(3));ab,bc,ca=(a+b)/2,(b+c)/2,(c+a)/2
            out+=[np.stack(t,1) for t in({1:[(a,ab,c),(ab,b,c)],2:[(ab,b,bc),(a,ab,bc),(a,bc,c)],3:[(a,ab,ca),(ab,b,bc),(ca,bc,c),(ab,bc,ca)]}[k])]
        V=np.concatenate(out)
KISI=.008;A0=np.array([-.75,-1.25,-.8]);UK=(np.array([1.5,1.75,2.2])/KISI).astype(int)
bar=np.array([(i,j,10-i-j) for i in range(11) for j in range(11-i)])/10
def isi(*nama): # ruang dibagi kubus 8 mm: terisi atau kosong
    R=np.zeros(UK+1,bool)
    for k in nama:
        q=((np.einsum('bk,tkx->tbx',bar,SIAP[k]['padat'][:,:,:3]).reshape(-1,3)-A0)/KISI).astype(int);q=q[((q>=0)&(q<UK)).all(1)];R[tuple(q.T)]=1
    return R
i=np.arange(72)+.5;z=np.sqrt(1-i/72);t=i*2.39996;ARAH=np.stack([np.sqrt(1-z*z)*np.cos(t),np.sqrt(1-z*z)*np.sin(t),z],1) # rata menurut cosinus
def teduh(V,R):
    P,N=V[:,:,:3].reshape(-1,3),V[:,:,3:6].reshape(-1,3);N=N/(np.linalg.norm(N,axis=1,keepdims=True)+1e-12);u,i=np.unique(np.concatenate([P,N],1).round(3),axis=0,return_inverse=True);p,n=u[:,:3],u[:,3:];n=n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-12)
    x=np.cross(n,np.where(np.abs(n[:,1:2])<.9,[[0,1.,0]],[[1.,0,0]]));x/=np.linalg.norm(x,axis=1,keepdims=True);y=np.cross(n,x);o=np.zeros(len(p))
    for d in ARAH:
        D=x*d[0]+y*d[1]+n*d[2];kena=np.zeros(len(p))
        for s in np.geomspace(.006,.7,26)[::-1]:
            q=((p+n*.011+D*s-A0)/KISI).astype(int);ok=((q>=0)&(q<UK)).all(1);h=np.zeros(len(p),bool);h[ok]=R[tuple(q[ok].T)];kena[h]=1-(s/.7)**1.5*.75
        o+=kena
    return(1-o/len(ARAH))[i.ravel()].reshape(-1,3)
SIAP={}
for k,t in MESH.items():
    SIAP[k]={}
    for q,v in t.items():
        if not v:continue
        P,n,U,c=(np.concatenate([x[i] for x in v]) for i in range(4));V=np.concatenate([P,halus(P,n) if q=='padat' else n,U,c],-1);SIAP[k][q]=pecah(V) if q=='padat' else V
def gelapkan(k):
    return teduh(SIAP[k]['padat'],isi(*{'umum':('umum','f18'),'umumRusia':('umumRusia','mig29'),'stikTengah':('umum','f18',k),'stikSamping':('umum','jet',k),'gas':('umum','f18',k)}.get(k,(k,'umum'))))
with multiprocessing.get_context('fork').Pool() as P: # fork: cuma jalan di Linux dan Mac
    for k,a in zip(SIAP,P.map(gelapkan,SIAP,1)):SIAP[k]['padat'][:,:,8:11]*=(.16+.84*np.clip(a*1.25,0,1)**1.25)[...,None]
# --- tulis GLB. Layar dan kaca di file sendiri (layar.glb), supaya bayangan matahari di dalam kokpit tidak menggelapkannya
def gambar(a,uk,q,**k):f=io.BytesIO();Image.fromarray(np.clip(a,0,255).round().astype('uint8')).resize((uk,uk),Image.LANCZOS).save(f,'JPEG',quality=q,**k);return f.getvalue()
def tulis(file,jenis,bahan,tekstur):
    bin=bytearray();V=[];AC=[];nodes=[];ms=[]
    def view(b,t=None):
        while len(bin)%4:bin.append(0)
        V.append({'buffer':0,'byteOffset':len(bin),'byteLength':len(b),**({'target':t} if t else{})});bin.extend(b);return len(V)-1
    def acc(a,ct,ty,**k):
        v=view(a.tobytes(),34963 if ty=='SCALAR' else 34962)
        if ct==5120:V[v]['byteStride']=4 # normal: 3 byte dan 1 kosong
        AC.append({'bufferView':v,'componentType':ct,'count':len(a),'type':ty,**k});return len(AC)-1
    for nama,t in SIAP.items():
        if jenis not in t:continue
        o=np.array(STIK.get(nama,(0,0,0)))*[-1,1,1];W=t[jenis][:,::-1]*np.array([-1,1,1,-1,1,1,1,1,1,1,1,1]);W=W.reshape(-1,12) # cermin: x = kiri, arah muka ikut dibalik
        W[:,:3]-=o;W[:,3:6]/=np.linalg.norm(W[:,3:6],axis=1,keepdims=True)+1e-12;u,i=np.unique(W.astype('f4').round(4),axis=0,return_inverse=True)
        at={'POSITION':acc(u[:,:3].copy(),5126,'VEC3',min=u[:,:3].min(0).tolist(),max=u[:,:3].max(0).tolist()),'NORMAL':acc((np.pad(u[:,3:6],((0,0),(0,1)))*127).round().astype('i1'),5120,'VEC3',normalized=True),'TEXCOORD_0':acc((u[:,6:8]*65535).round().astype('<u2'),5123,'VEC2',normalized=True) if tekstur else acc(u[:,6:8].copy(),5126,'VEC2'),'COLOR_0':acc((u[:,8:12].clip(0,1)*65535).round().astype('<u2'),5123,'VEC4',normalized=True)}
        besar=len(u)>65535;ms.append({'primitives':[{'attributes':at,'indices':acc(i.ravel().astype('<u4' if besar else '<u2'),5125 if besar else 5123,'SCALAR'),'material':0}]});nodes.append({'name':nama,'mesh':len(ms)-1,**({'translation':o.tolist()} if o.any() else{})})
    im=[{'bufferView':view(t),'mimeType':'image/jpeg'} for t in tekstur]
    while len(bin)%4:bin.append(0)
    g={'asset':{'version':'2.0','copyright':'Kokpit FlightBowok'},'scene':0,'scenes':[{'nodes':list(range(len(nodes)))}],'nodes':nodes,'meshes':ms,'materials':[{'doubleSided':True,**bahan}],'accessors':AC,'bufferViews':V,'buffers':[{'byteLength':len(bin)}],**({'images':im,'samplers':[{'minFilter':9987,'magFilter':9729}],'textures':[{'source':i,'sampler':0} for i in range(len(im))]} if im else{})}
    j=json.dumps(g).encode();j+=b' '*(-len(j)%4)
    open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','src',file),'wb').write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(bin))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(bin),b'BIN\0')+bin)
    print(file,round(len(bin)/1e6,1),'MB',{n:len(t[jenis]) for n,t in SIAP.items() if jenis in t})
tulis('kokpit.glb','padat',{'pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicRoughnessTexture':{'index':2}},'normalTexture':{'index':1},'occlusionTexture':{'index':2}},[gambar(ATLAS['c'],4096,90,subsampling=0),gambar(ATLAS['n'],4096,88,subsampling=0),gambar(ATLAS['o'],2048,88,subsampling=0)])
tulis('layar.glb','layar',{'pbrMetallicRoughness':{'metallicFactor':0,'roughnessFactor':.2},'alphaMode':'BLEND'},[])

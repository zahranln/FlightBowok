# Kokpit semua pesawat -> src/kokpit.glb. Dibuat sendiri dari nol, skala asli dalam meter. Titik nol = mata pilot (`eye` di JETS).
# Di sini r = kanan pilot, y = atas, z = depan. Di file: x = kiri, sama dengan model pesawat.
# Node: satu per pesawat (namanya sama dengan `file` di JETS), 'umum' dan 'umumRusia' (kursi, lantai, konsol), stikTengah, stikSamping, gas.
# Layar yang isinya hidup digambar game.html di kanvas; di sini cuma uv-nya, digeser 2 supaya shader tahu itu layar.
import io,json,struct,os,numpy as np
from PIL import Image,ImageDraw,ImageFilter
# --- tekstur: 4x4 petak
K=512;tex=Image.new('RGB',(K*4,K*4),(255,255,255));rng=np.random.default_rng(7)
def petak(i,warna=(235,235,235)):
    im=Image.new('RGB',(K,K),warna);return im,ImageDraw.Draw(im),lambda:tex.paste(im,(i%4*K,i//4*K))
def baut(d,x,y,r=9):d.ellipse([x-r,y-r,x+r,y+r],fill=(120,120,120),outline=(60,60,60),width=2);d.line([x-r*.6,y-r*.6,x+r*.6,y+r*.6],fill=(40,40,40),width=3)
POLOS,KONSOL,KONSOL2,BINGKAI,TOMBOL,KAIN,LAMPU,BULAT,KUNING,PANEL=range(10)
im,d,ok=petak(POLOS);ok()
for i in(KONSOL,KONSOL2): # panel sakelar: kotak-kotak berisi kenop, sakelar, dan garis label
    im,d,ok=petak(i,(190,190,190));y=8
    while y<K-40:
        h=int(rng.choice([82,120,160]));h=min(h,K-8-y);x=8
        while x<K-40:
            b=int(rng.choice([160,246,330]));b=min(b,K-8-x);b=b if K-8-x-b>100 else K-8-x
            d.rounded_rectangle([x,y,x+b-8,y+h-8],6,fill=(150,150,150),outline=(70,70,70),width=3)
            for a,c in((x+12,y+12),(x+b-20,y+12),(x+12,y+h-20),(x+b-20,y+h-20)):baut(d,a,c,5)
            n=max(1,b//78)
            for k in range(n):
                cx=x+(k+.5)*(b-8)/n;cy=y+h*.56;d.line([cx-20,y+20,cx+20,y+20],fill=(255,255,255),width=5)
                if rng.random()<.45:d.ellipse([cx-24,cy-24,cx+24,cy+24],fill=(40,40,40),outline=(95,95,95),width=4);d.line([cx,cy,cx+12,cy-18],fill=(255,255,255),width=5)
                else:d.ellipse([cx-13,cy-13,cx+13,cy+13],fill=(80,80,80));d.rounded_rectangle([cx-5,cy-26,cx+5,cy+4],4,fill=(235,235,235))
            x+=b
        y+=h
    ok()
im,d,ok=petak(BINGKAI,(95,95,95));d.rounded_rectangle([3,3,K-4,K-4],26,outline=(150,150,150),width=5);d.rectangle([56,56,K-57,K-57],fill=(12,12,12)) # bingkai layar, lima tombol tiap sisi
for k in range(5):
    c=120+k*68
    for a,b in((c,29),(c,K-30),(29,c),(K-30,c)):d.rounded_rectangle([a-17,b-14,a+17,b+14],4,fill=(45,45,45),outline=(170,170,170),width=3)
for a in(29,K-30):
    for b in(29,K-30):d.ellipse([a-15,b-15,a+15,b+15],fill=(35,35,35),outline=(150,150,150),width=3)
ok()
im,d,ok=petak(TOMBOL,(80,80,80));d.rectangle([20,20,K-21,120],fill=(14,26,16)) # papan angka di bawah HUD
d.text((40,28),'FB-01  121.500',fill=(120,255,150),font_size=62)
for a in range(4):
    for b in range(3):
        x,y=34+b*116,146+a*88;d.rounded_rectangle([x,y,x+98,y+70],10,fill=(38,38,38),outline=(165,165,165),width=3);d.text((x+49,y+35),'123456789C0E'[a*3+b],fill=(255,255,255),anchor='mm',font_size=50)
for a in range(4):d.ellipse([400,146+a*88,472,216+a*88],fill=(38,38,38),outline=(165,165,165),width=4)
ok()
im,d,ok=petak(KAIN,(150,150,150))
for a in range(0,K,64):d.line([0,a,K,a],fill=(95,95,95),width=5);d.line([0,a+8,K,a+8],fill=(185,185,185),width=3)
ok()
im,d,ok=petak(LAMPU,(50,50,50)) # lampu peringatan, semuanya padam
for a in range(4):
    for b in range(3):
        w=[(120,80,20),(110,35,30),(30,80,45)][int(rng.integers(3))];x,y=12+b*166,12+a*124;d.rounded_rectangle([x,y,x+154,y+112],8,fill=w,outline=(150,150,150),width=4)
        d.line([x+30,y+45,x+124,y+45],fill=(20,20,20),width=10);d.line([x+44,y+70,x+110,y+70],fill=(20,20,20),width=10)
ok()
im,d,ok=petak(BULAT,(120,120,120));d.ellipse([10,10,K-11,K-11],fill=(70,70,70),outline=(165,165,165),width=8);d.ellipse([42,42,K-43,K-43],fill=(8,8,8)) # jam bulat
for a in(30,K-31):
    for b in(30,K-31):baut(d,a,b,18)
ok()
im,d,ok=petak(KUNING,(240,190,20))
for a in range(-K,K,128):d.polygon([(a,K),(a+64,K),(a+64+K,0),(a+K,0)],fill=(20,20,20))
ok()
im,d,ok=petak(PANEL,(225,225,225));d.rectangle([4,4,K-5,K-5],outline=(120,120,120),width=5)
for a in(34,K//2,K-35):
    for b in(34,K-35):baut(d,a,b)
ok()
bint=np.asarray(tex).astype(float)*(1+.03*rng.standard_normal((K*4,K*4,1)));tex=Image.fromarray(np.clip(bint,0,255).astype('uint8'))
# --- bentuk
MESH={};T=None
def mulai(nama):
    global T;T=MESH[nama]={'padat':[],'kaca':[]}
def tri(P,U,c,petak=POLOS,ke='padat',gelap=True):
    P=np.asarray(P,float).reshape(-1,3,3);U=np.asarray(U,float).reshape(-1,3,2)
    n=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]);l=np.linalg.norm(n,axis=1);k=l>1e-9;P,U,n=P[k],U[k],n[k]/l[k,None]
    b=(n*P.mean(1)).sum(1)>0 # cuma dilihat dari titik nol, jadi semua muka dihadapkan ke sana
    P[b]=P[b][:,[0,2,1]];U[b]=U[b][:,[0,2,1]];n[b]*=-1
    if petak is not None:U=(np.array([petak%4,petak//4])+.004+U*.992)/4
    f=np.clip(1+(P[...,1]+.2)*1.25,.35,1) if gelap else np.ones(P.shape[:2]) # makin dalam makin gelap
    c=np.concatenate([f[...,None]*np.array(c[:3]),np.full((*f.shape,1),c[3] if len(c)>3 else 1)],-1)
    T[ke].append(((P*[-1,1,1])[:,::-1],np.repeat(n[:,None]*[-1,1,1],3,1),U[:,::-1],c[:,::-1])) # cermin membalik arah muka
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
def batang(P,r,w,n=10,tutup=True,**k): # pipa lewat titik-titik P, jari-jari boleh beda tiap titik
    P=np.asarray(P,float);r=np.broadcast_to(r,len(P));C=[]
    for i in range(len(P)):
        a=P[min(i+1,len(P)-1)]-P[max(i-1,0)];a/=np.linalg.norm(a);x=np.cross(a,[0,0,1] if abs(a[2])<.9 else [1,0,0]);x/=np.linalg.norm(x);y=np.cross(a,x)
        C.append([P[i]+r[i]*(np.cos(t)*x+np.sin(t)*y) for t in np.linspace(0,2*np.pi,n+1)])
    if tutup:C=[[P[0]]*(n+1),*C,[P[-1]]*(n+1)]
    jala(C,w,**k)
HITAM=(.022,.023,.025);ABU=(.12,.13,.14);ABU2=(.2,.21,.22);LOGAM=(.35,.36,.37);TOSKA=(.07,.25,.25);HIJAU=(.085,.1,.07)
# bidang panel depan: y dari -.17 turun, bagian bawahnya sedikit mendekat ke pilot
PZ=lambda y,maju=0:.70+(y+.17)*.2-maju
def dipanel(r,y,b,t,w,petak,maju=.004,**k):segi(*[(r+a*b/2,y+c*t/2,PZ(y+c*t/2,maju)) for a,c in((-1,1),(1,1),(1,-1),(-1,-1))],w,petak,**k)
# sel kanvas di game.html: x, y, lebar, tinggi (0-1, y dari atas)
SEL={k:(x/6,y/4,a/6,a/4) for k,x,y,a in(('adi',0,0,2),('hsi',2,0,2),('mesin',0,2,2),('kec',2,2,1),('tinggi',3,2,1),('vsi',2,3,1),('g',3,3,1),('peta',4,0,2),('pesan',4,2,1),('posisi',5,2,1))}
def layar(sel,r,y,s,w=(.3,.3,.3)):
    x0,y0,a,b=SEL[sel];dipanel(r,y,s*1.26,s*1.26,w,BINGKAI,.012)
    for q in(-1,1): # tebal bingkai
        e=s*.63;segi((r-e,y+q*e,PZ(y+q*e,.012)),(r+e,y+q*e,PZ(y+q*e,.012)),(r+e,y+q*e,PZ(y+q*e)),(r-e,y+q*e,PZ(y+q*e)),HITAM);segi((r+q*e,y+e,PZ(y+e,.012)),(r+q*e,y-e,PZ(y-e,.012)),(r+q*e,y-e,PZ(y-e)),(r+q*e,y+e,PZ(y+e)),HITAM)
    P=[(r+a*s/2,y+c*s/2,PZ(y+c*s/2,.014)) for a,c in((-1,1),(1,1),(1,-1),(-1,-1))];U=[(2+x0,y0),(2+x0+a,y0),(2+x0+a,y0+b),(2+x0,y0+b)]
    tri([P[i] for i in(0,1,2,0,2,3)],[U[i] for i in(0,1,2,0,2,3)],(1,1,1),None)
def jam(sel,r,y,s,w=(.3,.3,.3)): # alat bulat
    x0,y0,a,b=SEL[sel];dipanel(r,y,s*1.2,s*1.2,w,BULAT,.006);n=32;q=lambda t,k=.5:(r+np.cos(t)*s*k,y+np.sin(t)*s*k)
    for i in range(n):
        t=[i*2*np.pi/n,(i+1)*2*np.pi/n];A=[(r,y),q(t[0]),q(t[1])];U=[(.5,.5),*[(.5+.5*np.cos(v),.5-.5*np.sin(v)) for v in t]]
        tri([(u,v,PZ(v,.008)) for u,v in A],[(2+x0+u*a,y0+v*b) for u,v in U],(1,1,1),None)
        B=[q(t[0]),q(t[1]),q(t[1],.545),q(t[0],.545)];segi(*[(u,v,PZ(v,.008 if j<2 else .02)) for j,(u,v) in enumerate(B)],HITAM)
def kenop(r,y,s=.011,w=HITAM):batang([(r,y,PZ(y)),(r,y,PZ(y,.018))],[s,s*.85],w,12)
# --- satu pesawat. W: setengah lebar badan di bibir kokpit, zb: ujung belakang lubang kanopi
def pesawat(nama,W,zb,cat,alat,hud=1,busur=None,tutup=HITAM):
    mulai(nama);L=lambda z:W*(1-.12*max(0,z-.15)) # badan menyempit ke depan
    Z=[1.25,1.05,.85,.65,.45,.25,.05,-.2,-.45,-.7,-1,zb]
    for q in(-1,1): # bibir kokpit, dari dinding dalam sampai menutup badan pesawat
        jala([[(q*(L(z)+o),y,z) for o,y in((.03,-.56),(-.03,-.34),(-.045,-.29),(-.03,-.272),(.0,-.275),(.05,-.33),(.17,-.46))] for z in Z],cat)
        batang([(q*(L(z)-.025),-.268,z) for z in Z],.012,HITAM,8) # karet kanopi
    w=L(.7)-.03
    # panel depan dan tiang tengah
    A=np.linspace(-1,1,17);jala([[(a*w,y,PZ(y)) for a in A for y in [v if v<-.4 else v-.055*abs(a)**3.2]] for v in(-.172,-.5)],cat,PANEL,(1,16))
    kotak((0,-.72,.71),(.25,.5,.16),cat);segi((-.11,-.64,.628),(.11,-.64,.628),(.11,-.95,.628),(-.11,-.95,.628),ABU2,KONSOL2)
    # penutup panel: melengkung, ujung dekat pilot tebal dan dilapis karet
    B=lambda z,h:[(a*(w+.05),h-.055*abs(a)**3.2,z-(.02*(1-a*a) if z<.7 else 0)) for a in A]
    jala([B(.66,-.172),B(.65,-.163),B(.66,-.152),B(.75,-.15),B(1.0,-.19),B(1.3,-.34),B(1.3,-.6)],tutup)
    jala([B(.66,-.172),B(.71,-.174)],(.01,.01,.01))
    for jenis,sel,*x in alat:
        if jenis=='L':layar(sel,*x)
        elif jenis=='J':jam(sel,*x)
        elif jenis=='K':kenop(*[float(v) for v in(sel,*x)])
        else:dipanel(*x,(.3,.3,.3),{'T':TOMBOL,'W':LAMPU,'S':KONSOL}[jenis],.006)
    if hud: # kotak proyektor, kaca miring, dan dua penyangga
        y0=-.15;t=.05 if hud>0 else .016;kotak((0,y0+t/2-.02,.72),(.17,t,.16 if hud<0 else .2),HITAM,tumpul=.2);segi((-.06,y0+t-.018,.79),(.06,y0+t-.018,.79),(.06,y0+t-.018,.66),(-.06,y0+t-.018,.66),(.02,.05,.045),POLOS)
        g=abs(hud)*.15;z=lambda y:.70-(y-y0)*.38
        if hud<0: # F-22: kaca tinggi berbingkai lengkung tebal, dicocokkan dengan foto kokpit asli dari pemilik
            P=[(-g*1.05,y0-.01,z(y0))]+[(np.cos(t)*g*(1.04-.06*np.sin(t)),.03+.095*np.sin(t),z(.03+.095*np.sin(t))) for t in np.linspace(np.pi,0,17)]+[(g*1.05,y0-.01,z(y0))]
            batang(P,.0075,HITAM,8)
            for a,b in zip(P,P[1:]):tri([a,b,(0,-.02,z(-.02))],[(0,0),(1,0),(1,1)],(.5,.85,.65,.06),ke='kaca',gelap=False)
            return ekor(L,zb,busur,tutup)
        b=[(a*g*(1 if y<.06 else .86),y,z(y)) for a,y in((-1,.1),(1,.1),(1,y0+.03),(-1,y0+.03))];segi(*b,(.5,.85,.65,.07),ke='kaca',gelap=False)
        for q in(-1,1):batang([(q*g,y0-.01,z(y0)),(q*g,.06,z(.06)),(q*g*.9,.1,z(.1))],.0045,ABU,8)
        batang([(-g*.9,.1,z(.1)),(g*.9,.1,z(.1))],.003,ABU,6)
    ekor(L,zb,busur,tutup)
def ekor(L,zb,busur,tutup):
    for z0,z1,h,tb in busur or[]: # rangka kaca: kaki di z0, puncak di z1 setinggi h
        t=np.linspace(-.12,np.pi+.12,25);R=L(z0)-.02;P=[(np.cos(a)*R,-.27+np.sin(a)*(h+.27),z0+(z1-z0)*max(0,np.sin(a))) for a in t]
        jala([[np.array(p)*k+np.array([0,0,dz]) for p in P] for k,dz in((1,tb/2),(.965,tb/2),(.965,-tb/2),(1,-tb/2))],tutup)
    # di belakang kursi: lantai penutup sampai ujung lubang kanopi
    jala([[(a*(L(z)-.04),-.262,z) for a in(-1,0,1)] for z in(-.5,-1,zb)],ABU,PANEL)
def tetap(nama,cat): # lantai, konsol samping, kursi, pedal
    mulai(nama);jala([[(a,-1.12,z) for a in(-.45,0,.45)] for z in(1,.3,-.5)],ABU)
    segi((-.45,-.3,1),(.45,-.3,1),(.45,-1.12,1),(-.45,-1.12,1),HITAM)
    for q in(-1,1):
        jala([[(q*.40,-.36,z),(q*.43,-.56,z),(q*.43,-1.12,z)] for z in(.95,.3,-.5)],cat)
        kotak((q*.325,-.83,.08),(.21,.56,1.1),cat,tumpul=.05)
        for i,z in enumerate((.34,.02)):
            y=-.548;a,b=(q*.325-.1,q*.325+.1);segi((a,y,z+.3-.02),(b,y,z+.3-.02),(b,y,z),(a,y,z),(.3,.3,.3),(KONSOL,KONSOL2)[(i+(q>0))%2])
            for k in range(4):batang([(a+.03+k*.045,y,z+.05),(a+.03+k*.045,y+.022,z+.05)],[.01,.008],HITAM if k%3 else LOGAM,10)
        kotak((q*.15,-.93,.85),(.11,.16,.03),LOGAM,KAIN,-.4) # pedal
        batang([(q*.15,-1.1,.9),(q*.15,-.93,.87)],.012,ABU)
        batang([(q*.2,-.64,.05),(q*.2,-.62,.18),(q*.14,-.62,.22)],.011,(.5,.37,.02),8) # pegangan kursi lontar
    kotak((0,-.72,-.02),(.38,.1,.44),HIJAU,KAIN);kotak((0,-.78,-.02),(.42,.1,.46),ABU)
    kotak((0,-.42,-.33),(.38,.66,.09),HIJAU,KAIN,.22*-1);kotak((0,-.38,-.41),(.44,.8,.1),ABU,miring=-.22)
    kotak((0,-.03,-.34),(.3,.2,.1),HIJAU,KAIN);kotak((0,.0,-.44),(.36,.3,.12),ABU)
    for q in(-1,1):
        batang([(q*.2,-.72,-.5),(q*.2,.17,-.52)],.018,LOGAM,8);batang([(q*.05,.11,-.37),(q*.07,.07,-.285),(0,.045,-.28)],.007,(.7,.5,.03),8)
        jala([[(q*.09+e,y,z) for e in(-.025,.025)] for y,z in((-.1,-.28),(-.3,-.265),(-.6,-.2),(-.66,-.1))],(.16,.15,.11),KAIN)
    jala([[(-.1,-.664,z),(.1,-.664,z)] for z in(.2,.17)],(.8,.8,.8),KUNING)
def stik(nama,samping): # titik nol node = pangkal stik
    mulai(nama);o=np.array(STIK[nama]);b=lambda P,r,w:batang(np.array(P)+o,r,w,12)
    if samping:b([(0,0,0),(0,.03,0)],[.035,.025],HITAM);h=.02
    else:b([(0,0,0),(0,.05,0)],[.055,.03],HITAM);b([(0,.04,0),(0,.2,.03),(0,.27,-.01)],.013,LOGAM);h=.25
    b([(0,h,0),(0,h+.03,.002),(0,h+.07,.008),(0,h+.11,.004),(0,h+.135,-.004)],[.022,.021,.02,.023,.02],HITAM)
    b([(0,h+.125,0),(0,h+.15,-.004)],[.027,.02],HITAM);b([(.008,h+.145,-.012),(.008,h+.158,-.014)],.006,(.5,.02,.02));b([(-.011,h+.145,-.004),(-.011,h+.155,-.005)],.007,LOGAM);b([(0,h+.1,.02),(0,h+.085,.036)],.006,(.5,.02,.02))
# di balik stik muka-mukanya tetap dihadapkan ke mata, karena titik dihitung dari mata lalu dikurangi pangkal waktu ditulis
STIK={'stikTengah':(0,-.72,.3),'stikSamping':(.325,-.545,.3),'gas':(-.33,-.57,.22)}
stik('stikTengah',0);stik('stikSamping',1)
mulai('gas');o=np.array(STIK['gas']);batang(o+[(0,0,0),(0,.11,0)],.011,LOGAM,10);kotak(o+(0,.135,0),(.095,.055,.075),HITAM,tumpul=.3);kotak(o+(0,.135,-.042),(.03,.02,.014),(.5,.02,.02));batang(o+[(.05,.14,0),(.062,.14,0)],.012,LOGAM,10)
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
batang([(0,-.2,1.05),(0,.145,.42)],.022,HITAM,8) # SR-71: tiang di tengah kaca depan
# --- tulis GLB
bin=bytearray();V=[];AC=[]
def view(b,t=None):
    while len(bin)%4:bin.append(0)
    V.append({'buffer':0,'byteOffset':len(bin),'byteLength':len(b),**({'target':t} if t else{})});bin.extend(b);return len(V)-1
def acc(a,ct,ty,**k):AC.append({'bufferView':view(a.tobytes(),34963 if ty=='SCALAR' else 34962),'componentType':ct,'count':len(a),'type':ty,**k});return len(AC)-1
nodes=[];ms=[]
for nama,t in MESH.items():
    o=np.array(STIK.get(nama,(0,0,0)))*[-1,1,1];pr=[]
    for mt,k in enumerate(('padat','kaca')):
        if not t[k]:continue
        D=[np.concatenate([x[i] for x in t[k]]).reshape(-1,(3,3,2,4)[i]) for i in range(4)];D[0]=D[0]-o
        u,i=np.unique(np.concatenate(D,1).astype('f4').round(4),axis=0,return_inverse=True);assert len(u)<65536
        col=(u[:,8:12].clip(0,1)*65535).round().astype('<u2')
        pr.append({'attributes':{'POSITION':acc(u[:,:3].copy(),5126,'VEC3',min=u[:,:3].min(0).tolist(),max=u[:,:3].max(0).tolist()),'NORMAL':acc(u[:,3:6].copy(),5126,'VEC3'),'TEXCOORD_0':acc(u[:,6:8].copy(),5126,'VEC2'),'COLOR_0':acc(col,5123,'VEC4',normalized=True)},'indices':acc(i.ravel().astype('<u2'),5123,'SCALAR'),'material':mt})
    ms.append({'primitives':pr});nodes.append({'name':nama,'mesh':len(ms)-1,**({'translation':o.tolist()} if o.any() else{})})
f=io.BytesIO();tex.resize((1024,1024),Image.LANCZOS).save(f,'JPEG',quality=88);iv=view(f.getvalue())
while len(bin)%4:bin.append(0)
mat=lambda**k:{'pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicFactor':0,'roughnessFactor':.75},'doubleSided':True,**k}
g={'asset':{'version':'2.0','copyright':'Kokpit FlightBowok'},'scene':0,'scenes':[{'nodes':list(range(len(nodes)))}],'nodes':nodes,'meshes':ms,'materials':[mat(),mat(alphaMode='BLEND')],'accessors':AC,'bufferViews':V,'buffers':[{'byteLength':len(bin)}],'images':[{'bufferView':iv,'mimeType':'image/jpeg'}],'samplers':[{'minFilter':9987,'magFilter':9729}],'textures':[{'source':0,'sampler':0}]}
j=json.dumps(g).encode();j+=b' '*(-len(j)%4)
open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','src','kokpit.glb'),'wb').write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(bin))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(bin),b'BIN\0')+bin)
print(len(bin)/1e6,'MB',{n:sum(len(x[0]) for k in t.values() for x in k) for n,t in MESH.items()})

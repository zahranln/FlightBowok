# Cat untuk pesawat bohmerang: tekstur warna 4096, peta timbul, dan peta kilap. Dipakai build_jet.py dan build_lain.py
import io,numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter as blur,distance_transform_edt as edt,label
H=4096
def normal(p):
    n=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-9)
def jpg(a,q):
    t=io.BytesIO();Image.fromarray(np.clip(a,0,255).astype('uint8')).save(t,'JPEG',quality=q,subsampling=0);return t.getvalue()
def timbul(h): # peta tinggi -> peta timbul, +Y ke atas gambar
    gy,gx=np.gradient(h);nz=1/np.sqrt(1+gx*gx+gy*gy);return np.stack([-gx*nz,gy*nz,nz],-1)*127.5+127.5
def lukis(parts,uvof,S,base,patch,seed,garis,jelaga):
    """S: piksel per meter. garis(panel,M): menggambar garis panel, M = piksel yang ada pesawatnya.
    jelaga: piksel z mulai gelap, piksel x garis tengah, x mesin (m), letak mesin. Hasil: tiga JPEG warna, timbul, kilap"""
    rng=np.random.default_rng(seed)
    def noise(sz,sx):r=blur(rng.standard_normal((H//4,H//4)),(sz*S/4,sx*S/4),mode='wrap');return np.array(Image.fromarray((r/r.std()).astype('f4')).resize((H,H),Image.BICUBIC)) # ukuran bercak dalam meter
    # kulit luar: muka paling atas (atau paling samping) di tiap piksel, supaya rangka di dalam tidak ikut tergambar
    P=np.concatenate([p for p,_ in parts.values()]);uv=np.concatenate([uvof(p) for p,_ in parts.values()]);fn=normal(P);side=np.abs(fn[:,0])>.72
    dep=np.where(side[:,None],np.abs(P[...,0]),P[...,1]);ti=Image.fromarray(np.full((H//4,H//4),-9.,'f4'));td=ImageDraw.Draw(ti)
    for i in np.argsort(dep.mean(1)):td.polygon([tuple(a/4) for a in uv[i]],fill=float(dep[i].max()))
    top=np.array(ti);skin=lambda q,y:y>top[int(np.clip(q[1]/4,0,H//4-1)),int(np.clip(q[0]/4,0,H//4-1))]-.12
    mask=Image.new('L',(H,H));md=ImageDraw.Draw(mask);lines=Image.new('L',(H*2,H*2));ld=ImageDraw.Draw(lines);e={};key=np.round(P,3);no=np.concatenate([np.full(len(p),i) for i,(p,_) in enumerate(parts.values())])
    for i in range(len(P)):
        md.polygon([tuple(a) for a in uv[i]],fill=255)
        for a,b in((0,1),(1,2),(2,0)):e.setdefault((no[i],*sorted((tuple(key[i,a]),tuple(key[i,b])))),[]).append((i,a,b))
    for v in e.values():
        if len(v)==1 or abs(fn[v[0][0]]@fn[v[1][0]])<.93:
            for i,a,b in v:
                mid=(P[i,a]+P[i,b])/2
                if fn[i,1]>-.2 and skin((uv[i,a]+uv[i,b])/2,abs(mid[0]) if side[i] else mid[1]):ld.line([tuple(uv[i,a]*2),tuple(uv[i,b]*2)],fill=150,width=5)
    M=np.array(mask)>0;tepi=edt(M);ins=tepi>.16*S
    # garis panel dan paku keling
    pan=Image.new('L',(H,H));pd=ImageDraw.Draw(pan);riv=Image.new('L',(H,H));rd=ImageDraw.Draw(riv)
    def panel(pts,rivet=True):
        pd.line(pts,fill=255,width=3,joint='curve')
        for a,b in zip(pts,pts[1:]) if rivet else ():
            a,b=np.array(a),np.array(b);l=np.linalg.norm(b-a);t=(b-a)/(l+1e-9);o=np.array([-t[1],t[0]])*11
            for d in np.arange(9,l-4,18):
                for s in(1,-1):x,y=a+t*d+o*s;rd.ellipse([x-1.7,y-1.7,x+1.7,y+1.7],fill=255)
    garis(panel,M)
    pan=np.array(pan)/255.*ins;riv=np.array(riv)/255.*ins;ln=np.array(lines.resize((H,H),Image.LANCZOS))/255.
    groove=np.maximum(pan,np.clip(ln*1.6,0,1))*M
    # warna: dua warna kamuflase, tiap panel sedikit beda, aus di tepi, jelaga dekat knalpot
    c=1/(1+np.exp(-(noise(.95,.7)-.15)*14))[...,None]
    img=np.array(base,float)*(1-c)+np.array(patch,float)*c
    img[blur(((tepi<.16*S)&M).astype(float),2)>.5]=np.add(base,patch)/2
    lab,k=label(M&(groove<.3));tint=rng.normal(0,.035,k+1);tint[0]=0;tone=tint[lab]
    mott=noise(.10,.10)*.018+noise(.012,.012)*.018+noise(.5,.02)*.014
    edge=np.clip(blur(groove,5)*2.2,0,1)
    z0,xc,ex=jelaga;zz=(z0-np.arange(H))/S;xx=np.abs(np.arange(H)-xc)/S
    soot=np.clip(np.clip(zz/1.8,0,1)[:,None]*np.exp(-(np.clip(xx-ex,0,9)/.35)**2)[None]*(.75+.12*noise(.35,.04)),0,1)
    img*=((1+tone+mott)*(1-.10*edge)*(1-.45*groove)*(1-.12*riv)*(1-.38*soot))[...,None]
    h=blur(-groove*1.9-riv*.35,1)+noise(.25,.25)*.35
    ro=np.clip(.47+tone*1.6+noise(.3,.06)*.035+mott+.15*edge+.25*soot,.25,.9)
    return jpg(img,88),jpg(timbul(h),88),jpg(np.stack([ro*0,ro*255,ro*0+.3*255],-1)[::2,::2],85)

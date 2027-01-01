# Model unduhan Sketchfab -> src/mig29.glb dst. Tekstur aslinya dipakai dan dipertajam; yang tidak punya peta timbul dibuatkan dari gambarnya. File sumber tidak ikut di repo, taruh sendiri di jet/
# pakai: python jet/build_unduhan.py [nama...]
import os,sys,json,struct,io,glob,numpy as np
from PIL import Image,ImageDraw,ImageFilter
from scipy.ndimage import gaussian_filter as blur
from build_lain import pieces,flame,MATS
from sirip import potong
from cat import jpg,timbul
HERE=os.path.dirname(os.path.abspath(__file__));BOH=lambda p:np.stack([-p[...,2],p[...,1],p[...,0]],-1)*18.92/189.95 # skala sama dengan koleksi bohmerang
near=lambda c,x0,x1,z0,z1:x0<abs(c[0])<x1 and z0<c[2]<z1
def roda_f15(a,b):c=(a+b)/2;return a[1]<1.72 and (near(c,.68,1.6,-.8,.55) and b[1]<1.83 or near(c,-1,.3,4.2,7.25) and b[1]<2.37)
def roda_sr71(a,b):c=(a+b)/2;return max(b-a)<2.2 and (a[1]<-.9 and near(c,1.9,2.8,-7.1,-5.9) or a[1]<-1.45 and near(c,-1,.6,4.7,7.9))
# file: nama berkas, xf: sumbu asli -> x kiri, y atas, z depan (meter). up, down: node roda. roda: pemilih potongan roda kalau nodenya campur
# ekor: kotak pembatas sirip kiri yang bergerak (sebelum digeser), eng: x, y, z ujung nosel dan jari-jari, kulit: awalan nama material badan yang dibuatkan peta timbul
JETS={
 'mig29':dict(file='mig-29_*',xf=BOH,up=(14,),down=(16,18),ekor=((1.7,-.45,-5.5),(4.1,.3,-1.9)),eng=(.91,-.3,-3.83,.4),hapus=()),
 'su57':dict(file='sukhoi_su-57*',xf=BOH,up=(14,),down=(16,18),ekor=((2.0,-.4,-7.95),(5.2,.35,-4.2)),eng=(1.47,-.08,-7.35,.39),hapus=()),
 'f15':dict(file='mcdonnell*f-15*',xf=lambda p:np.stack([-p[...,0],p[...,1]-2.4,-p[...,2]],-1),roda=lambda a,b:roda_f15(a+[0,2.4,0],b+[0,2.4,0]),utuh=(28,29,37,71),ekor=((1.68,-.4,-7.6),(4.4,-.1,-4.1)),eng=(.685,-.09,-6.12,.33),hapus=(),kulit='body'),
 'sr71':dict(file='lockheed_sr-71*',xf=lambda p:np.stack([p[...,2],p[...,1],-p[...,0]],-1),roda=roda_sr71,utuh=(),ekor=((5,-.9,-14.7),(8.5,-.5,-12.6)),eng=(4.2,-.33,-14.06,.7),hapus=(34,),kulit='DefaultWhite_texture'), # 34: parasut rem
}
def load(name,file,xf,hapus,**_): # node -> (titik, arah, uv, material)
    f=glob.glob(os.path.join(os.environ.get('SUMBER',HERE),file+'.glb'));assert len(f)==1,f'{name}: butuh tepat satu berkas {file}.glb di jet/, ada {len(f)}'
    b=open(f[0],'rb').read();n=struct.unpack('<I',b[12:16])[0];g=json.loads(b[20:20+n]);B=b[28+n:];out={}
    def acc(i):
        a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];c={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']];t=np.dtype({5125:'<u4',5123:'<u2',5126:'<f4'}[a['componentType']])
        return np.ndarray((a['count'],c),t,B,v.get('byteOffset',0)+a.get('byteOffset',0),(v.get('byteStride') or t.itemsize*c,t.itemsize))
    def go(i,m):
        x=g['nodes'][i];assert not {'translation','rotation','scale'}&set(x)
        if 'matrix' in x:m=m@np.array(x['matrix'],float).reshape(4,4).T
        for q in g['meshes'][x['mesh']]['primitives'] if 'mesh' in x and i not in hapus else ():
            A=q['attributes'];I=acc(q['indices']).ravel()
            if len(I)<3:continue
            I=I.reshape(-1,3);z=xf(np.zeros(3));N=xf(acc(A['NORMAL'])@m[:3,:3].T)-z
            out[i]=(xf(acc(A['POSITION'])@m[:3,:3].T+m[:3,3])[I],(N/(np.linalg.norm(N,axis=1,keepdims=True)+1e-9))[I],acc(A['TEXCOORD_0'])[I],q['material'])
        for c in x.get('children',[]):go(c,m)
    for r in g['scenes'][0]['nodes']:go(r,np.eye(4))
    return g,B,out
def panel_sr71(I): # catnya polos 2048: diperbesar, lalu diberi garis panel bersusun bata. Baris atas dan lingkaran roda dibiarkan
    I=I.resize((4096,4096),Image.LANCZOS);p=Image.new('L',I.size);d=ImageDraw.Draw(p);rng=np.random.default_rng(71);a=np.array(I,float)
    for j,y in enumerate(range(600,3760,62)):
        d.line([(0,y),(4096,y)],fill=255,width=2);x=j%2*55
        while x<4096:
            d.line([(x,y),(x,y+62)],fill=255,width=2);d.rectangle([x+2,y+2,x+200,y+60],fill=int(rng.integers(0,90)));x+=int(rng.integers(95,150))
    d.ellipse([1860,1420,2360,1900],fill=45);p=np.array(p,float);g=p>200;t=np.where(g,45,p)-45;t[:600]=t[3760:]=0;n=blur(rng.standard_normal((4096,4096)),2);n/=n.std();n[:600]=0
    a=a*(1+t/45*.10+n*.03)[...,None]*(1-.45*g)[...,None];return Image.fromarray(np.clip(a,0,255).astype('uint8')),g*-1.
def build(name,**J):
    g,B,src=load(name,**J);P={} # bagian -> material -> potongan
    lo,hi=map(np.array,J['ekor']);hits=dict(stabL=0,stabR=0)
    def put(k,mt,*v):P.setdefault(k,{}).setdefault(mt,[]).append(v)
    for i,(p,n,uv,mt) in src.items():
        k=np.full(len(p),'body ' if i not in J.get('down',()) else 'gearDown',object)
        if i in J.get('up',()):k[:]='gearUp'
        elif k[0]=='body ':
            k[:]='body';L=pieces(p);q=L.max()+1;a=np.full((q,3),9e9);b=-a;np.minimum.at(a,L,p.min(1));np.maximum.at(b,L,p.max(1))
            for s,nm in((1,'stabL'),(-1,'stabR')):
                a2,b2=(a,b) if s>0 else (np.c_[-b[:,0],a[:,1:]],np.c_[-a[:,0],b[:,1:]]);m=((a2>lo).all(1)&(b2<hi).all(1))[L];k[m]=nm;hits[nm]+=m.sum()
            if 'roda' in J and i not in J['utuh']:k[np.array([bool(J['roda'](*ab)) for ab in zip(a,b)])[L]]='gearDown'
        for q in set(k):m=k==q;put(q,mt,p[m],n[m],uv[m])
    assert min(hits.values())>20,(name,hits)
    P={k:{m:[np.concatenate(z) for z in zip(*v)] for m,v in d.items()} for k,d in P.items()}
    # titik berat di atas roda utama, roda depan disejajarkan
    gd=np.concatenate([v[0] for v in P['gearDown'].values()]).reshape(-1,3);a=np.abs(gd[:,0])>.9;low=gd[a,1].min();oz=gd[a&(gd[:,1]<low+.05),2].mean();dep=gd[~a&(gd[:,2]>oz+2)][:,1].min()
    for v in P['gearDown'].values():q=v[0];q[...,1]+=(low-dep)*np.where((np.abs(q[...,0])<.9)&(q[...,2]>oz+2),np.clip((-.6-q[...,1])/(-1.2-dep),0,1),0)
    bin=bytearray();V=[];AC=[];nodes=[];ms=[];mats=g['materials']+[MATS[7]]
    def view(b,t=None):
        bin.extend(bytes(-len(bin)%4));V.append({'buffer':0,'byteOffset':len(bin),'byteLength':len(b),**({'target':t} if t else{})});bin.extend(b);return len(V)-1
    def acc(a,ct,ty,t):
        x={'bufferView':view(a.tobytes(),t),'componentType':ct,'count':len(a),'type':ty}
        if ty=='VEC3':x['min'],x['max']=a.min(0).tolist(),a.max(0).tolist()
        AC.append(x);return len(AC)-1
    def prim(at,mat):
        at={q:v.reshape(-1,v.shape[-1]) for q,v in at.items()};u,i=np.unique(np.concatenate(list(at.values()),1).astype('f4').round(4),axis=0,return_inverse=True);o=0;A={}
        for q,v in at.items():w=v.shape[1];A[q]=acc(u[:,o:o+w].copy(),5126,f'VEC{w}',34962);o+=w
        return {'attributes':A,'indices':acc(i.ravel().astype('u4'),5125,'SCALAR',34963),'material':mat}
    def node(k,prims,pos):nodes.append({'name':k,'mesh':len(ms),'translation':[float(x) for x in pos]});ms.append({'primitives':prims})
    for k,d in P.items():
        o=np.array([0,0,oz])
        if k[:4]=='stab':
            s=1 if k=='stabL' else -1;v=np.concatenate([z[0] for z in d.values()]).reshape(-1,3);x0=np.abs(v[:,0]).min();r=v[np.abs(v[:,0])<x0+.4];o=np.array([s*x0,r[:,1].mean(),r[:,2].max() if name=='sr71' else (r[:,2].min()+r[:,2].max())/2]) # SR-71: elevon, engselnya di tepi depan
        node(k,[prim({'POSITION':p-o,'NORMAL':n.round(2),'TEXCOORD_0':uv},m) for m,(p,n,uv) in d.items()],o-[0,0,oz])
    ex,ey,ez,er=J['eng'];fl=[flame(er*.95,er*13,[.25,.35,1,.55],[1,.25,.05,0]),flame(er*.57,er*7.6,[1,.8,.5,.95],[.3,.45,1,0])]
    for k,s in(('flameL',1),('flameR',-1)):node(k,[prim({'POSITION':np.concatenate([f[0] for f in fl]),'COLOR_0':np.concatenate([f[1] for f in fl])},len(mats)-1)],[s*ex,ey,ez-oz+.15])
    im=[];tex=lambda m,k:g['textures'][m[k]['index']]['source'];kokpit={tex(m,k) for q in g['materials'] if q['name'].startswith('cock') for m in(q,q['pbrMetallicRoughness']) for k in m if k.endswith('Texture')};data={tex(m,k) for q in g['materials'] for m in(q,q.get('pbrMetallicRoughness',{})) for k in('normalTexture','metallicRoughnessTexture') if k in m}
    kulit=[m for m in g['materials'] if 'kulit' in J and m['name'].startswith(J['kulit'])];tinggi={tex(m['pbrMetallicRoughness'],'baseColorTexture'):None for m in kulit}
    for i,x in enumerate(g['images']):
        v=g['bufferViews'][x['bufferView']];o=v.get('byteOffset',0);I=Image.open(io.BytesIO(B[o:o+v['byteLength']]));t=I.mode=='RGBA' or 'transparency' in I.info;I=I.convert('RGBA' if t else 'RGB')
        if i in kokpit:I.thumbnail((512,512),Image.LANCZOS) # kokpitnya hampir tidak kelihatan dari luar
        elif name=='sr71' and i in tinggi:I,tinggi[i]=panel_sr71(I)
        elif i in tinggi and I.size[0]>=1024:L=np.array(I.convert('L'),float);L-=blur(L,6);tinggi[i]=np.sign(L)*np.clip(np.abs(L)-5,0,25)/25 # garis gelap = celah panel; beda tipis cuma derau cat
        if i not in data and not t:I=I.filter(ImageFilter.UnsharpMask(1.5,60,2))
        o=io.BytesIO();I.save(o,**(dict(format='PNG') if t else dict(format='JPEG',quality=90 if i in tinggi or not kulit else 86)));im.append({'bufferView':view(o.getvalue()),'mimeType':'image/png' if t else 'image/jpeg'})
    for m in kulit:
        i=tex(m['pbrMetallicRoughness'],'baseColorTexture');h=tinggi[i]
        if h is None:continue
        if not isinstance(h,int):im.append({'bufferView':view(jpg(timbul(blur(h*1.8,.8)),85)),'mimeType':'image/jpeg'});g['textures'].append({'source':len(im)-1,'sampler':0});h=tinggi[i]=len(g['textures'])-1
        m['normalTexture']={'index':h}
    bin.extend(bytes(-len(bin)%4));e=g['asset']['extras']
    j=json.dumps({'asset':{'version':'2.0','copyright':f"{e['title']}, {e['author']}, {e['license']}, dipisah dan dipertajam"},'extensionsUsed':sorted({'KHR_materials_unlit',*g.get('extensionsUsed',[])}),'scene':0,'scenes':[{'nodes':list(range(len(nodes)))}],'nodes':nodes,'meshes':ms,'materials':mats,'accessors':AC,'bufferViews':V,'buffers':[{'byteLength':len(bin)}],'images':im,'samplers':g.get('samplers',[{}]),'textures':g['textures']}).encode();j+=b' '*(-len(j)%4)
    open(os.path.join(HERE,'..','src',name+'.glb'),'wb').write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(bin))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(bin),b'BIN\0')+bin)
    print(name,f'{len(bin)/1e6:.1f} MB','hg',round(float(-low),2),'oz',round(float(oz),2),'roda depan',round(float(dep),2),{k:sum(len(v[0]) for v in d.values()) for k,d in P.items()})
if __name__=='__main__':
    for k in sys.argv[1:] or JETS:build(k,**JETS[k]);potong(k)

# Memotong flap, aileron, dan kemudi ekor tegak dari GLB jadi, lalu menjadikannya node sendiri. Dipanggil di akhir ketiga build_*.py.
# Tiap sirip: dua ujung engsel sisi kiri (x, y, z, tepat di tengah tebal sayap), dicocokkan dengan garis panel di tekstur. Sisi kanan dicerminkan.
# Sumbu X node = garis engsel (sayap: ke kiri, ekor tegak: ke atas), jadi game.html cukup memutar di sumbu X: positif = ujung belakang naik / ke kanan
import json,struct,sys,os,numpy as np
S={
 'jet':dict(flap=((2.99,.02,-2.62),(4.48,.02,-2.15)),ail=((4.53,.01,-2.5),(5.85,-.03,-2.1)),rud=((1.67,.7,-4.14),(2.93,3.1,-3.14))),
 'f14':dict(flap=((2.35,.3,-.45),(9,.38,-1.385)),rud=((1.43,.3,-5.17),(1.625,2.48,-6.33))), # aslinya memang tanpa aileron
 'f15':dict(flap=((2.06,.23,-1.93),(3.83,.2,-1.93)),ail=((4.05,.195,-2),(5.54,.16,-2.55)),rud=((1.715,.46,-5.06),(1.705,1.9,-5.43))),
 'f16':dict(ail=((1.05,.05,-.87),(3.46,.09,-1.26)),rud=((0,1.15,-3.93),(0,3.04,-5.25))), # aileron merangkap flap
 'f18':dict(flap=((1.27,.37,-1.17),(4.32,.22,-1.48)),ail=((4.36,.215,-1.48),(6.31,.125,-1.75)),rud=((1,.64,-3.77),(1.6,2.37,-4.42))),
 'f35':dict(flap=((2.05,-.12,-2.14),(4.42,-.07,-1.52)),ail=((4.52,-.085,-1.94),(6.45,-.015,-1.5)),rud=((1.67,.78,-3.95),(2.33,2.62,-5))),
 'mig29':dict(flap=((1.85,.12,-1.43),(3.55,.045,-1.9)),ail=((3.58,.04,-1.9),(4.87,-.015,-2.28)),rud=((1.765,.73,-4.45),(1.88,1.78,-4.75))),
 'su57':dict(flap=((3.3,-.1,-2.85),(4.91,-.035,-2.5)),ail=((4.95,-.025,-2.5),(6.31,-.05,-2.78)),rud=((2.57,.46,-3.6),(3.33,2.1,-3.9))),
 'sr71':dict(elev=((.95,-.745,-8),(2.75,-.73,-7.55)),rud=((3.94,.96,-5.6),(3.5,2.7,-6))),
}
BELAKANG={'f16':-1.95,'f18':-2.46,'mig29':-2.75} # bagian badan di belakang sayap ini setinggi sayap, jadi dibatasi z-nya
# nosel yang bisa membelok: node asal, titik engsel kiri, jari-jari yang diambil, z potongan (None: diambil utuh, kecuali batang di luar x 1,11), jari-jari kerah bulat penutup celahnya
NOSEL={'jet':('nozzle',(.64,0,-4.3),.66,None,0),'su57':('body',(1.43,-.1,-4.83),.68,-4.83,.565)}
UTUH={'su57','sr71'} # ekor tegaknya berputar seluruhnya, bukan cuma bagian belakang
def belah(T,n,d): # segitiga (k,3,8) dipotong bidang n.p=d -> bagian depan, bagian belakang
    D=T[:,:,:3]@n-d;D[np.abs(D)<1e-4]=0;a=(D>=0).all(1);b=(D<=0).all(1)&~a;F=[T[a]];B=[T[b]]
    for t,e in zip(T[~a&~b],D[~a&~b]):
        f,g=[],[]
        for i in range(3):
            j=(i+1)%3
            if e[i]>=0:f.append(t[i])
            if e[i]<=0:g.append(t[i])
            if e[i]*e[j]<0:v=t[i]+(t[j]-t[i])*e[i]/(e[i]-e[j]);f.append(v);g.append(v)
        for p,o in((f,F),(g,B)):o.append(np.array([[p[0],p[i],p[i+1]] for i in range(1,len(p)-1)]))
    return np.concatenate(F),np.concatenate(B)
def tutup(P,n,d): # menutup lubang bekas potongan: pinggirnya dijadikan satu bidang cembung
    v=P.reshape(-1,8);v=v[np.abs(v[:,:3]@n-d)<2e-4]
    if len(v)<3:return np.zeros((0,3,8))
    a=np.cross(n,[0,0,1.] if abs(n[2])<.8 else [1.,0,0]);a/=np.linalg.norm(a);q=np.c_[v[:,:3]@a,v[:,:3]@np.cross(n,a)];o=sorted(range(len(q)),key=lambda i:tuple(q[i].round(4)));h=[]
    for r in(o,o[::-1]):
        k=[]
        for i in r:
            while len(k)>1 and np.linalg.det([q[k[-1]]-q[k[-2]],q[i]-q[k[-1]]])<=1e-9:k.pop()
            k.append(i)
        h+=k[:-1]
    w=v[h].copy();w[:,3:6]=n;return np.array([[w[0],w[i],w[i+1]] for i in range(1,len(w)-1)]).reshape(-1,3,8)
def potong(name):
    f=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','src',name+'.glb');b=open(f,'rb').read();k=struct.unpack('<I',b[12:16])[0];g=json.loads(b[20:20+k]);B=b[28+k:];nodes=g['nodes'];N={x['name']:x for x in nodes}
    assert 'rudL' not in N and 'rud' not in N,name+' sudah dipotong, jalankan skrip build-nya dulu'
    def baca(i):
        a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];c={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];return np.frombuffer(B,'<u4' if a['componentType']==5125 else '<f4',a['count']*c,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,c)
    G={} # isi tiap node yang bisa dipotong: [bahan, segitiga], di koordinat pesawat
    for q in('body','wingL','wingR',*(['nozzle'] if name=='jet' else [])):
        if q in N:G[q]=[[p['material'],np.concatenate([baca(p['attributes'][z]) if z in p['attributes'] else np.zeros((g['accessors'][p['attributes']['POSITION']]['count'],2)) for z in('POSITION','NORMAL','TEXCOORD_0')],1).astype(float)[baca(p['indices']).ravel()].reshape(-1,3,8)+np.r_[N[q].get('translation',[0,0,0]),[0]*5]] for p in g['meshes'][N[q]['mesh']]['primitives']]
    baru=[]
    for jenis,ujung in S[name].items():
        for s,akhir in((1,'L'),(-1,'R')):
            A,Z=(np.array(u)*[s,1,1] for u in ujung);tegak=jenis=='rud';i,o=(1,0) if tegak else (0,1) # i: arah engsel, o: arah tebal
            if A[i]>Z[i]:A,Z=Z,A
            if A[0]==0 and s<0:continue # ekor tegak tunggal
            nama=jenis+(akhir if A[0] else '');asal='wing'+akhir if name=='f14' and jenis=='flap' else 'body'
            x=(Z-A)/np.linalg.norm(Z-A);e=np.eye(3)[i];bid=[(e,A[i]),(-e,-Z[i])]
            if not(tegak and name in UTUH):n=np.cross(x,np.eye(3)[o]);n*=-np.sign(n[2]);n/=np.linalg.norm(n);bid.append((n,n@A))
            jadi=[]
            for r in G[asal]:
                T=r[1];p=T[:,:,:3];m=(np.abs(p[...,o]-A[o]-(p[...,i]-A[i])*x[o]/x[i])<.2).all(1)&(tegak|(p[...,2]>BELAKANG.get(name,-99)).all(1));sisa=[T[~m]];T=T[m] # cuma yang setebal sayap: rudal dan badan tidak ikut
                for n,d in bid:T,w=belah(T,n,d);sisa.append(w)
                r[1]=np.concatenate(sisa)
                if len(T):jadi.append([r[0],T])
            assert jadi,(name,nama)
            semua=np.concatenate([t for _,t in jadi]);mat=max(jadi,key=lambda r:len(r[1]))[0]
            for n,d in bid:
                c=tutup(semua,n,d)
                if len(c):jadi.append([mat,c*[1,1,1,-1,-1,-1,1,1]]);G[asal].append([mat,c])
            z=np.array([0,0,1])-x[2]*x;z/=np.linalg.norm(z);R=np.stack([x,np.cross(z,x),z],1);c=(A+Z)/2 # kolom R = sumbu node
            for r in jadi:r[1]=np.concatenate([(r[1][...,:3]-c)@R,r[1][...,3:6]@R,r[1][...,6:]],-1)
            w=np.sqrt(max(0,1+np.trace(R)))/2;t=c-np.array(N[asal].get('translation',[0,0,0])) if asal[:4]=='wing' else c
            baru.append((nama,asal,jadi,t,[(R[2,1]-R[1,2])/4/w,(R[0,2]-R[2,0])/4/w,(R[1,0]-R[0,1])/4/w,w]));print(name,nama,len(semua),'segitiga',semua.reshape(-1,8)[:,:3].min(0).round(2),semua.reshape(-1,8)[:,:3].max(0).round(2))
    if name in NOSEL: # L dan R, apinya jadi anak nosel supaya ikut membelok
        asal,c0,jari,zp,kerah=NOSEL[name]
        for s,akhir in((1,'L'),(-1,'R')):
            c=np.array(c0)*[s,1,1];jadi=[]
            for r in G[asal]:
                m=(np.hypot(r[1][:,:,0]-c[0],r[1][:,:,1]-c[1])<jari).all(1)&(zp!=None or (np.abs(r[1][:,:,0])<1.11).all(1));T,w=(belah(r[1][m],np.array([0,0,-1.]),-zp) if zp else (r[1][m],r[1][:0]));r[1]=np.concatenate([r[1][~m],w])
                if len(T):jadi.append([r[0],T])
            semua=np.concatenate([t for _,t in jadi]);mat=max(jadi,key=lambda r:len(r[1]))[0]
            if kerah:
                v=max(jadi,key=lambda r:len(r[1]))[1].reshape(-1,8);uv=v[np.argmin(np.abs(v[:,2]-zp)),6:]
                q=lambda i,j:(lambda d:np.r_[c+d*kerah,d,uv])(np.array([np.cos(a:=i*.12)*np.cos(b:=j*np.pi/16),np.cos(a)*np.sin(b),-np.sin(a)]))
                G[asal].append([mat,np.array([t for i in range(-1,4) for j in range(32) for t in((q(i,j),q(i,j+1),q(i+1,j)),(q(i,j+1),q(i+1,j+1),q(i+1,j)))])])
            for r in jadi:r[1]=r[1]-np.r_[c,[0]*5]
            baru.append(('noz'+akhir,asal,jadi,c,[0,0,0,1.]));print(name,'noz'+akhir,len(semua),'segitiga',semua.reshape(-1,8)[:,:3].min(0).round(2),semua.reshape(-1,8)[:,:3].max(0).round(2))
    bin=bytearray();V=[];AC=[]
    def view(d,t=None):bin.extend(bytes(-len(bin)%4));V.append({'buffer':0,'byteOffset':len(bin),'byteLength':len(d),**({'target':t} if t else{})});bin.extend(d);return len(V)-1
    def acc(a,ct,ty,t):
        y={'bufferView':view(a.tobytes(),t),'componentType':ct,'count':len(a),'type':ty}
        if ty=='VEC3':y['min'],y['max']=a.min(0).tolist(),a.max(0).tolist()
        AC.append(y);return len(AC)-1
    def prims(L,geser=0):
        o=[]
        for m in dict.fromkeys(r[0] for r in L):
            v=np.concatenate([r[1] for r in L if r[0]==m]).reshape(-1,8)-np.r_[np.zeros(3)+geser,[0]*5];v[:,3:6]/=np.linalg.norm(v[:,3:6],axis=1,keepdims=True)+1e-9;v[:,3:6]=v[:,3:6].round(2);u,i=np.unique(v.astype('f4').round(4),axis=0,return_inverse=True)
            if len(v):o.append({'attributes':{q:acc(u[:,a:z].copy(),5126,f'VEC{z-a}',34962) for q,a,z in(('POSITION',0,3),('NORMAL',3,6),('TEXCOORD_0',6,8))},'indices':acc(i.ravel().astype('u4'),5125,'SCALAR',34963),'material':m})
        return o
    for x in nodes:
        M=g['meshes'][x['mesh']]
        if x['name'] in G:M['primitives']=prims(G[x['name']],x.get('translation',[0,0,0]));continue
        for p in M['primitives']:
            for d,q in[(p['attributes'],q) for q in p['attributes']]+[(p,'indices')]:y=g['accessors'][d[q]];d[q]=acc(baca(d[q]),y['componentType'],y['type'],g['bufferViews'][y['bufferView']].get('target'))
    for nama,asal,L,t,r in baru:
        g['meshes'].append({'primitives':prims(L)});nodes.append({'name':nama,'mesh':len(g['meshes'])-1,'translation':t.tolist(),'rotation':[float(a) for a in r]})
        (N[asal].setdefault('children',[]) if asal[:4]=='wing' else g['scenes'][0]['nodes']).append(len(nodes)-1)
        if nama[:3]=='noz':api=N['flame'+nama[3]];i=nodes.index(api);g['scenes'][0]['nodes'].remove(i);nodes[-1]['children']=[i];api['translation']=(np.array(api['translation'])-t).tolist()
    for x in g.get('images',[]):v=g['bufferViews'][x['bufferView']];o=v.get('byteOffset',0);x['bufferView']=view(B[o:o+v['byteLength']])
    bin.extend(bytes(-len(bin)%4));g.update(accessors=AC,bufferViews=V,buffers=[{'byteLength':len(bin)}]);j=json.dumps(g,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
    open(f,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(bin))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(bin),b'BIN\0')+bin)
if __name__=='__main__':
    for k in sys.argv[1:] or S:potong(k)

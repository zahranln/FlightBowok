import os,json,struct,numpy as np
def load(p=os.path.join(os.path.dirname(__file__),'koleksi-bohmerang.glb'),ids=(58,59,61,63,65,67,69)): # bawaan: F-22
    b=open(p,'rb').read();n=struct.unpack('<I',b[12:16])[0];g=json.loads(b[20:20+n]);B=b[28+n:]
    def acc(i):
        a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];c={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']]
        return np.frombuffer(B,'<u4' if a['componentType']==5125 else '<f4',a['count']*c,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,c)
    out={}
    for i in ids:
        q=g['meshes'][g['nodes'][i]['mesh']]['primitives'][0]
        P,N=[acc(q['attributes'][k]) for k in('POSITION','NORMAL')]
        M=lambda a:np.stack([-a[:,1],-a[:,2],a[:,0]],1)
        out[i]=(M(P)*18.92/189.95,M(N),acc(q['attributes']['TEXCOORD_0']),acc(q['indices']).reshape(-1,3))
    return out

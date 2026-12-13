"""Keep each glTF primitive inside the engine's 16-bit vertex limit."""
import json, struct, sys
from pathlib import Path
import numpy as np

def split(path):
    data = path.read_bytes()
    n = struct.unpack_from('<I',data,12)[0]
    doc = json.loads(data[20:20+n])
    blob = data[28+n:]
    prim=doc['meshes'][0]['primitives'][0]
    def array(i):
        a=doc['accessors'][i]
        v=doc['bufferViews'][a['bufferView']]
        t=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']])
        k={'SCALAR':1,'VEC3':3,'VEC2':2,'VEC4':4}[a['type']]
        return np.ndarray((a['count'],k),dtype=t,buffer=blob,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',t.itemsize*k),t.itemsize))
    attrs={k:array(v) for k,v in prim['attributes'].items()}
    indices=array(prim['indices']).reshape(-1,3)
    pieces=[]
    for tri in np.array_split(indices,6 if path.stem=='island' else 3):
        ids,idx=np.unique(tri.flatten(),return_inverse=True)
        assert len(ids)<=65535
        pieces.append((ids,idx))
    out=bytearray()
    doc['accessors']=[];doc['bufferViews']=[]
    def store(x,k):
        out.extend(bytes((-len(out))%4))
        i=len(doc['accessors'])
        doc['bufferViews'].append(dict(buffer=0,byteOffset=len(out),byteLength=x.nbytes))
        out.extend(x.tobytes())
        a=dict(bufferView=i,componentType=5123 if k=='SCALAR' else 5126,count=len(x),type=k)
        if k=='VEC3':a.update(min=x.min(axis=0).tolist(),max=x.max(axis=0).tolist())
        doc['accessors'].append(a)
        return i
    ps=[]
    for ids,idx in pieces:
        attr={k:store(a[ids],'VEC'+str(a.shape[1])) for k,a in attrs.items()}
        ps.append(dict(attributes=attr,indices=store(idx.astype('<u2'),'SCALAR')))
    doc['meshes'][0]['primitives']=ps
    doc['buffers']=[dict(byteLength=len(out))]
    b=json.dumps(doc,separators=(',',':')).encode()
    b+=b' '*((-len(b))%4);out+=bytes((-len(out))%4)
    (Path(__file__).parents[2]/'assets/models'/path.name).write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(b)+len(out),len(b),b'JSON')+b+struct.pack('<I4s',len(out),b'BIN\0')+out)
    print(path.name,[len(x[0]) for x in pieces])
for name in sys.argv[1:]:split(Path(name))

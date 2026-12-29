"""Lettore minimo di file EDM v10 (nodi, padri, connettori con matrice nel mondo e argomenti della catena).
Uso: python tools/edm10.py file.edm, oppure edm10.load(file) -> nodi, padri, connettori [(nome, nodo)], world(nodo), chain(nodo)"""
import struct,sys
import numpy as np
def load(fn):
    b=open(fn,'rb').read(); u=lambda p:struct.unpack_from('<I',b,p)[0]
    p=5;n=u(p);p+=4;S=[s.decode('latin1') for s in b[p:p+n].split(b'\0')];tab=p+n
    ty={i:s.split('::')[-1] for i,s in enumerate(S)}
    kinds={'Node','TransformNode','ArgRotationNode','ArgPositionNode','ArgVisibilityNode','ArgAnimationNode','ArgScaleNode'}
    def st(p):
        L=u(p); return b[p+4:p+4+L].decode('latin1'),p+4+L
    def node(p):
        k=ty.get(u(p)) if u(p)<len(S) and S[u(p)].startswith('model::') else None
        if k not in kinds: return None
        if u(p+4)>200: return None
        nm,p=st(p+4); ver,pr=u(p),u(p+4); p+=8
        if pr: return None
        M=np.eye(4); args=set(); move=set()
        if k=='Node': pass
        elif k=='TransformNode': M=np.array(struct.unpack_from('<16d',b,p)).reshape(4,4).T; p+=128
        elif k=='ArgVisibilityNode':
            c=u(p);p+=4
            for _ in range(c):
                args.add(u(p)); m=u(p+4); p+=8+16*m
        else:
            M=np.array(struct.unpack_from('<16d',b,p)).reshape(4,4).T; p+=128
            pos=struct.unpack_from('<3d',b,p); p+=24
            q1=struct.unpack_from('<4d',b,p);p+=32
            q2=struct.unpack_from('<4d',b,p);p+=32
            sc=struct.unpack_from('<3d',b,p);p+=24
            def Q(q):
                x,y,z,w=q; R=np.eye(4)
                R[:3,:3]=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]
                return R
            Tm=np.eye(4);Tm[:3,3]=pos
            M=M@Tm@Q(q1)
            Sc=np.diag(list(sc)+[1.]); M=M@Q(q2)@Sc@np.linalg.inv(Q(q2)) if abs(np.linalg.det(Q(q2)[:3,:3]))>.5 else M
            for size in (32,40,56):       # posizione, rotazione, scala
                c=u(p);p+=4
                for _ in range(c):
                    a=u(p); args.add(a); m=u(p+4); p+=8
                    if not m:                             # canale senza chiavi (animazione della sola scala)
                        if size==56: m2=u(p); p+=4+32*m2
                        continue
                    K=np.frombuffer(b,'<f8',m*size//8,p).reshape(m,-1)[:,1:]
                    if m>1 and np.ptp(K,axis=0).max()>1e-6: move.add(a)       # chiavi diverse fra loro: si muove davvero
                    p+=size*m
                    if size==56: m2=u(p); p+=4+32*m2
        return dict(k=k,name=nm,M=M,args=args,move=move),p
    best=None
    q=tab
    while q<min(len(b),tab+300000):       # conteggio + primo nodo plausibile
        c=u(q)
        if 2<c<20000 and u(q+4)<len(S) and ty.get(u(q+4)) in kinds:
            p=q+4; L=[]
            try:
                while len(L)<c:
                    r=node(p)
                    if not r: break
                    L.append(r[0]);p=r[1]
            except struct.error: pass
            if len(L)==c: best=(L,p);break
        q+=1
    if not best:
        # diagnosi
        q=tab; bm=0
        while q<min(len(b),tab+300000):
            if u(q)<len(S) and ty.get(u(q)) in kinds:
                p=q;c=0;lastk=None
                try:
                    while True:
                        r=node(p)
                        if not r: break
                        c+=1;p=r[1];lastk=r[0]
                except struct.error: pass
                if c>bm: bm=c; print('max',c,'da',q,'prec',u(q-4),'fine',p,lastk and (lastk['k'],lastk['args']),b[p:p+60])
            q+=1
        sys.exit()
    L,p=best
    par=struct.unpack_from('<%di'%len(L),b,p); 
    C=S.index('model::Connector'); con=[]
    p2=p+4*len(L)
    while p2<len(b)-20 and not(u(p2)==C and 2<u(p2+4)<60): p2+=1
    while u(p2)==C:
        nm,p2=st(p2+4); pr=u(p2+4); assert pr==0,(nm,pr); con.append((nm,u(p2+8))); p2+=16
    def world(i):
        M=np.eye(4)
        while i>=0:
            M=L[i]['M']@M; i=par[i]
        return M
    def chain(i):
        a=[]
        while i>=0: a+=sorted(L[i]['args']); i=par[i]
        return a
    return L,par,con,world,chain
if __name__=='__main__':
    L,par,con,world,chain=load(sys.argv[1])
    print('nodi',len(L),'connettori',len(con))
    for nm,i in con:
        M=world(i); s=np.linalg.norm(M[:3,:3],axis=0)
        print(nm,L[i]['k'],'pos',np.round(M[:3,3],4),'scala',np.round(s,4),'arg',chain(i))

"""Lettore di EDM v10 che valuta le animazioni: nodi, scheletri, visibilita' e vertici con le ossa, per qualunque valore degli argomenti.
Uso: python tools/edm_anim.py file.edm ... elenca gli argomenti; da script Edm(file).points(parte, {arg: valore}) da' i vertici in assi DCS (X avanti, Y su, Z a destra)"""
import struct,re,os,sys
import numpy as np
def Q(q):
    x,y,z,w=q; n=x*x+y*y+z*z+w*w
    if n<1e-9: return np.eye(4)
    x,y,z,w=np.array(q)/n**.5
    R=np.eye(4); R[:3,:3]=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]
    return R
def T(v):
    M=np.eye(4); M[:3,3]=v; return M
def interp(K,t):
    k=K[:,0]
    if t<=k[0]: return K[0,1:]
    if t>=k[-1]: return K[-1,1:]
    i=np.searchsorted(k,t)-1; a=(t-k[i])/(k[i+1]-k[i]) if k[i+1]>k[i] else 0
    A,B=K[i,1:],K[i+1,1:]
    if len(A)==4 and A@B<0: B=-B
    return A*(1-a)+B*a
class Edm:
    def __init__(s,fn):
        s.fn=fn; b=s.b=open(fn,'rb').read(); u=s.u=lambda p:struct.unpack_from('<I',b,p)[0]
        n=u(5); s.S=S=[x.decode('latin1') for x in b[9:9+n].split(b'\0')]; tab=9+n
        s.model_types=[x for x in S if x.startswith('model::')]
        s.ty={i:x.split('::')[-1] for i,x in enumerate(S) if x.startswith('model::')}
        s.KIN={'Node','RootNode','TransformNode','ArgRotationNode','ArgPositionNode','ArgVisibilityNode','ArgAnimationNode','ArgScaleNode','LodNode','Bone','ArgAnimatedBone','BillboardNode'}
        q=tab; best=None
        while q<len(b)-8:
            c=u(q)
            if 1<=c<20000 and u(q+4) in s.ty and s.ty[u(q+4)]=='Node' or (1<=c<20000 and u(q+4) in s.ty and s.ty[u(q+4)] in s.KIN and s.ty[u(q+4)]!='RootNode'):
                L=[];p=q+4
                try:
                    while len(L)<c:
                        r=s.node(p)
                        if r is None: break
                        L.append(r[0]);p=r[1]
                except (struct.error,ValueError): pass
                if len(L)==c: best=(L,p);break
                if len(L)>3: s.fail=(q,c,len(L),p,b[p:p+80])
            q+=1
        if not best: raise ValueError('nodi: '+str(getattr(s,'fail',None)))
        s.L,p=best; s.par=struct.unpack_from('<%di'%len(s.L),b,p); s.after=p+4*len(s.L)
        s.parts=s.render()
    def st(s,p):
        L=s.u(p); 
        if L>300: raise ValueError
        return s.b[p+4:p+4+L].decode('latin1'),p+4+L
    def base(s,p):
        nm,p=s.st(p); ver,npr=s.u(p),s.u(p+4); p+=8
        if npr: raise ValueError('props')
        return nm,p
    def anim(s,p):
        b=s.b;u=s.u
        M=np.array(struct.unpack_from('<16d',b,p)).reshape(4,4).T; p+=128
        pos=struct.unpack_from('<3d',b,p);p+=24
        q1=struct.unpack_from('<4d',b,p);p+=32
        q2=struct.unpack_from('<4d',b,p);p+=32
        sc=struct.unpack_from('<3d',b,p);p+=24
        ch={'pos':[],'rot':[],'sca':[]}
        for key,size in (('pos',32),('rot',40)):
            c=u(p);p+=4
            for _ in range(c):
                a,m=u(p),u(p+4);p+=8
                ch[key].append((a,np.frombuffer(b,'<f8',m*size//8,p).reshape(m,size//8))); p+=size*m
        c=u(p);p+=4
        for _ in range(c):
            a,m=u(p),u(p+4);p+=8
            p+=40*m; m2=u(p);p+=4
            ch['sca'].append((a,np.frombuffer(b,'<f8',m2*4,p).reshape(m2,4)));p+=32*m2
        return dict(M=M,pos=pos,q1=q1,q2=q2,sc=sc,ch=ch),p
    def node(s,p):
        b,u=s.b,s.u; k=s.ty.get(u(p))
        if k not in s.KIN: return None
        nm,p=s.base(p+4); d=dict(k=k,name=nm)
        if k in('Node',): pass
        elif k=='TransformNode': d['M']=np.array(struct.unpack_from('<16d',b,p)).reshape(4,4).T;p+=128
        elif k=='Bone':
            d['M']=np.array(struct.unpack_from('<16d',b,p)).reshape(4,4).T;p+=128
            d['inv']=np.array(struct.unpack_from('<16d',b,p)).reshape(4,4).T;p+=128
        elif k=='ArgVisibilityNode':
            c=u(p);p+=4; it=[]
            for _ in range(c):
                a,m=u(p),u(p+4);p+=8; it.append((a,[struct.unpack_from('<dd',b,p+16*i) for i in range(m)]));p+=16*m
            d['vis']=it
        elif k=='LodNode':
            c=u(p);p+=4; d['lod']=[struct.unpack_from('<4f',b,p+16*i) for i in range(c)]; p+=16*c
        else:
            A,p=s.anim(p); d.update(A)
            if k=='ArgAnimatedBone': d['inv']=np.array(struct.unpack_from('<16d',b,p)).reshape(4,4).T;p+=128
        return d,p
    def local(s,i,args):
        n=s.L[i]
        if 'ch' in n:
            M=n['M']; pos=np.array(n['pos'],float); R=Q(n['q1']); Sc=np.diag(list(n['sc'])+[1.])
            Tm=T(pos)
            for a,K in n['ch']['pos']:
                if len(K): Tm=Tm@T(interp(K,args.get(a,0)))
            for a,K in n['ch']['rot']:
                if len(K): R=R@Q(interp(K,args.get(a,0)))
            S2=np.eye(4)
            for a,K in n['ch']['sca']:
                if len(K): S2=S2@np.diag(list(interp(K,args.get(a,0)))+[1.])
            return M@Tm@R@S2@Sc
        return n.get('M',np.eye(4))
    def world(s,i,args,memo=None):
        M=np.eye(4)
        while i>=0: M=s.local(i,args)@M; i=s.par[i]
        return M
    def visible(s,i,args):
        while i>=0:
            for a,r in s.L[i].get('vis',[]):
                v=args.get(a,0)
                if not any(x<=v<y for x,y in r): return False      # estremo alto escluso: a 1.0 il 114 e il 420 (0..1) nascondono; "fino in fondo" l'esportatore lo scrive 1.0001
            i=s.par[i]
        return True
    def args(s):
        o={}
        for n in s.L:
            for a,r in n.get('vis',[]): o.setdefault(a,set()).add('vis '+str([(round(max(x,-9),4),round(min(y,9),4)) for x,y in r]))
            for k,c in n.get('ch',{}).items():
                for a,K in c:
                    if len(K)>1 and np.ptp(K[:,1:],axis=0).max()>1e-6: o.setdefault(a,set()).add('%s'%k); o[a].add('K %.3f..%.3f'%(K[0,0],K[-1,0]))
        return o
    def render(s):
        b,u=s.b,s.u; out=[]
        K=s.S.index('RENDER_NODES'); 
        types={i for i,x in s.ty.items() if x in('RenderNode','SkinNode','SegmentsNode')}
        p=None
        for m in re.finditer(re.escape(struct.pack('<I',K)),b[s.after:]):
            q=s.after+m.start()
            if u(q+4)<20000 and u(q+8) in types: p=q;break
        if p is None: return out
        c=u(p+4);p+=8
        for _ in range(c):
            k=s.ty.get(u(p))
            if k not in('RenderNode','SkinNode'): out.append(('?',k,p)); break
            nm,p=s.base(p+4); pre=u(p); mat=u(p+4); n=u(p+8); p+=12
            if k=='RenderNode':
                if n==1: par=[(u(p),0,struct.unpack_from('<i',b,p+4)[0])];p+=8
                else: par=[struct.unpack_from('<IIi',b,p+12*i) for i in range(n)];p+=12*n
            else:
                par=list(struct.unpack_from('<%dI'%n,b,p));p+=4*n; p+=4
            nv,st=struct.unpack_from('<II',b,p);p+=8
            V=np.frombuffer(b,'<f4',nv*st,p).reshape(nv,st);p+=nv*st*4
            kind,ni=b[p],u(p+1);p+=9
            t={0:'<u1',1:'<u2',2:'<u4'}[kind]
            out.append(dict(k=k,name=nm,mat=mat,par=par,V=V,I=np.frombuffer(b,t,ni,p).reshape(-1,3)));p+=ni*int(t[2])
        return out
    def runs(s,part):
        """parte rigida: [(nodo, indici dei triangoli)]. Con piu' nodi la colonna 3 del vertice dice a quale appartiene [check_damage.py]"""
        I,par=part['I'],part['par']
        if len(par)==1: return [(par[0][0],I)]
        w=part['V'][I[:,0],3].astype(int)
        return [(nd,I[w==j]) for j,(nd,_,_) in enumerate(par) if (w==j).any()]
    def points(s,part,args):
        V=part['V']; P=np.c_[V[:,:3],np.ones(len(V))]
        if part['k']=='RenderNode':
            o=[P[np.unique(ix)]@s.world(nd,args).T for nd,ix in s.runs(part) if s.visible(nd,args)]
            o=[q[:,:3] for q in o]
            return np.concatenate(o) if o else np.zeros((0,3))
        bones=part['par']
        if not s.visible(bones[0],args): return np.zeros((0,3))
        # quattro indici nei byte della colonna 3 (0 = par[1]: par[0] e' il nodo che comanda la visibilita'), pesi nelle prime quattro colonne che sommano a 1 [verificato su EDM nostri]
        ix=np.frombuffer(np.ascontiguousarray(V[:,3]).tobytes(),'<u1').reshape(-1,4).astype(int)
        W=next((V[:,c:c+4] for c in range(V.shape[1]-4,6,-1) if np.all(np.abs(V[:,c:c+4].sum(1)-1)<1e-2) and V[:,c:c+4].min()>=-1e-4),None)
        if W is None: return None
        bones=bones[1:]
        if ix.max()>=len(bones): return None
        MM=np.stack([s.world(x,args)@s.L[x].get('inv',np.eye(4)) for x in bones])
        R=np.zeros((len(V),4))
        for c in range(4): R+=W[:,c:c+1]*np.einsum('nij,nj->ni',MM[ix[:,c]],P)
        return R[:,:3]
if __name__=='__main__':
    for f in sys.argv[1:]:
        try:
            e=Edm(f); print('==',os.path.basename(f),'nodi',len(e.L),'parti',len(e.parts))
            for a,v in sorted(e.args().items()): print('   arg',a,sorted(v)[:12])
        except Exception as x: print('==',os.path.basename(f),'ERR',repr(x)[:400])

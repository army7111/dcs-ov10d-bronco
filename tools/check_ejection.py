"""Controllo degli oggetti dell'eiezione (blender/scripts/ejection.py): file e nomi citati, argomenti, assi, misure, posizione sul velivolo.
Uso: python tools/check_ejection.py [cartella del modulo]"""
import os,re,sys
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from edm_anim import Edm
ROOT=os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
MOD=sys.argv[1] if len(sys.argv)>1 else os.path.join(ROOT,'mod','OV-10D')
SH=os.path.join(MOD,'Shapes')
bad=[]
def ok(c,what):
    print(('  ok   ' if c else '  NO   ')+what)
    if not c: bad.append(what)
def pts(e,args,keep=lambda p:True):
    o=[]
    for p in e.parts:
        if isinstance(p,dict) and keep(p):
            q=e.points(p,args)
            assert q is not None,'vertici con ossa illeggibili'
            o.append(q)
    return np.concatenate(o) if o else np.zeros((0,3))
def bones(p,e,word): return p['k']=='SkinNode' and any(word in e.L[i]['name'] for i in p['par'])
man=lambda e:lambda p:bones(p,e,'Uomo :')
sail=lambda e:lambda p:bones(p,e,'Funi :')
pads=lambda p:p['k']=='RenderNode'
SEATS,MAN,DOWN=('ov10_seat_pilot','ov10_seat_observer'),'ov10_crew_parachute','ov10_parachute_down'
dds={f.lower() for f in os.listdir(os.path.join(MOD,'Textures'))}
total=0; E={}
print('file')
for n in SEATS+(MAN,DOWN):
    f=os.path.join(SH,n+'.lods')
    refs=re.findall(r'"([^"]+\.edm)",\s*([\d.]+)',open(f).read()) if os.path.exists(f) else []
    ok(len(refs)==3 and refs[0][0]==n+'.edm' and [float(d) for _,d in refs]==sorted(float(d) for _,d in refs),n+'.lods: tre livelli in ordine')
    size=[]
    for r,_ in refs:
        p=os.path.join(SH,r)
        if not os.path.exists(p): ok(False,'manca '+r); continue
        total+=os.path.getsize(p); e=E[r[:-4]]=Edm(p)
        size.append(sum(len(q['I']) for q in e.parts if isinstance(q,dict)))
        ok(all(isinstance(q,dict) for q in e.parts),r+': tutte le parti leggibili')
        tex={x.lower() for x in e.S if re.match(r'ov10[a-z]?_\w+_(diff|roughmet|normal)$',x)}
        ok(tex and all(t+'.dds' in dds for t in tex),r+': texture presenti ('+', '.join(sorted(tex))+')')
    ok(size==sorted(size,reverse=True) and len(size)==3 and size[2]<size[0]/8,n+': triangoli '+' > '.join(map(str,size)))
ok(total<25e6,'peso degli EDM %.1f MB (limite 25 col resto)'%(total/1e6))
print('sedili')
for n,side in zip(SEATS,(-1,1)):
    for lod in ('','_lod1','_lod2'):
        e=E[n+lod]; A=e.args()
        ok(set(A)=={0,3,10},'%s argomenti %s'%(n+lod,sorted(A)))
        a,b=pts(e,{0:0}),pts(e,{0:1})
        ok(len(pts(e,{0:0},man(e)))>0 and len(pts(e,{0:1},man(e)))==0 and len(b)>0,n+lod+': con arg 0 = 1 resta il sedile senza uomo')
        ok(len(pts(e,{0:1,3:.2},sail(e)))==0,n+lod+': con arg 0 = 1 niente paracadute')
        # la vista in prima persona usa il LOD0; oltre 100 m puo' restare qualche faccia del collo
        ok(len(pts(e,{10:1},man(e)))<len(pts(e,{},man(e))) and pts(e,{10:1},man(e))[:,1].max()<pts(e,{},man(e))[:,1].max()-(.09 if lod else .15),n+lod+': arg 10 nasconde la testa')
        ok(len(pts(e,{},sail(e)))==0 and len(pts(e,{3:.2},sail(e)))>0,n+lod+': paracadute nascosto ad arg 3 = 0, fuori a 0.2')
        m=np.r_[b.min(0),b.max(0)]                                 # Seat_front e Seat_rear di ov10d_exterior.blend, tolto "pos"
        ok(np.abs(m-(-.403,-.559,-.231,.281,.498,.231)).max()<.02,n+lod+': sedile dove sta sul velivolo (scarto %.3f m)'%np.abs(m-(-.403,-.559,-.231,.281,.498,.231)).max())
        ok(-.45<a[:,0].min() and a[:,0].max()<.95 and -.95<a[:,1].min() and .50<a[:,1].max()<.62 and np.abs(a[:,2]).max()<.40,n+lod+': misure x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f'%tuple(np.c_[a.min(0),a.max(0)].ravel()))
        w=pts(e,{},man(e)); ok(w[w[:,1]>.35][:,0].mean()<w[w[:,1]<-.45][:,0].mean(),n+lod+': guarda verso +X (piedi davanti alla testa)')
    # contenitore del paracadute: sta solo da un lato, dietro. Lo riconosce la texture verde scuro: qui basta l'asimmetria dei vertici
    b=pts(E[n],{0:1}); q=b[(b[:,0]<-.1)&(b[:,1]>-.3)&(b[:,1]<.25)&(np.abs(b[:,2])>.17)]
    L,R=(q[:,2]<0).sum(),(q[:,2]>0).sum()
    ok((R-L)*side>0,n+': contenitore del paracadute a %s [NATOPS 1-43] (vertici sinistra %d, destra %d)'%('destra' if side>0 else 'sinistra',L,R))
print('uomo col paracadute')
for lod in ('','_lod1','_lod2'):
    n=MAN+lod; e=E[n]; A=e.args(); M=man(e); C=sail(e)
    ok(set(A)=={3,5,6,8,10},'%s argomenti %s'%(n,sorted(A)))
    for t in (0,1):
        a=pts(e,{3:t}); ok(abs(a[:,1].min()+1)<.03 and .7<a[:,1].max()<1.0 and len(pts(e,{3:t},C))==0,n+': arg 3 = %d in piedi, suola %.3f, casco %.2f, senza paracadute'%(t,a[:,1].min(),a[:,1].max()))
    a=pts(e,{3:.3},C); d=np.ptp(a[a[:,1]>7],axis=0)
    ok(5.4<d[0]<6.6 and 5.4<d[2]<6.6 and 8.5<a[:,1].max()<11,n+': a 0.30 vela larga %.2f x %.2f m, cima a %.2f'%(d[0],d[2],a[:,1].max()))
    h=pts(e,{3:.3},M); ok(h[:,1].max()>.75 and h[:,1].min()<-.75,n+': appeso, da %.2f a %.2f'%(h[:,1].min(),h[:,1].max()))
    low=min((pts(e,{3:t})[:,1].min(),t) for t in np.arange(.345,.96,.01)); ok(low[0]>-1.12,n+': da terra in poi il punto piu\' basso e\' %.2f (arg 3 = %.2f)'%low)
    foot=[pts(e,{3:t},lambda p:M(p) or pads(p))[:,1].min() for t in np.arange(.36,1,.01)]; ok(max(abs(x+1) for x in foot)<.06,n+': a terra tocca sempre il suolo (%.3f..%.3f)'%(min(foot),max(foot)))
    s=pts(e,{3:.5},M); ok(np.ptp(s[:,1])<.95 and s[:,0].min()<-1.0,n+': a 0.50 supino con la testa indietro (x %.2f..%.2f)'%(s[:,0].min(),s[:,0].max()))
    for a_,end in ((5,.2333),(6,.2833)):
        z=[pts(e,{a_:t},M)[:,1].min() for t in np.linspace(0,end,15)]; d=np.abs(pts(e,{a_:end},M)-pts(e,{},M)).max()
        ok(max(abs(x+1) for x in z)<.06 and d<.08,n+': arg %d, piedi a terra, finisce in piedi (scarto %.3f)'%(a_,d))
    s=pts(e,{8:.2267},M); ok(np.ptp(s[:,1])<.65,n+': arg 8 finisce disteso (alto %.2f m)'%np.ptp(s[:,1]))
    # niente salti fra un fotogramma e l'altro
    V=[pts(e,{3:t},M) for t in np.arange(0,1.0001,1/300)]; j=max((np.abs(b-a).max(),i) for i,(a,b) in enumerate(zip(V,V[1:])))
    ok(j[0]<.40,n+': massimo spostamento fra due fotogrammi %.2f m (arg 3 = %.3f)'%(j[0],j[1]/300))
    S=[pts(e,{3:t},C) for t in np.arange(.05,.955,1/300)]; j=max((np.abs(b-a).max(),i) for i,(a,b) in enumerate(zip(S,S[1:])))
    ok(j[0]<.8,n+': massimo spostamento della vela %.2f m (arg 3 = %.3f)'%(j[0],.05+j[1]/300))
    names=[x for x in ('LEGS','BODY','SHOULDERS') if x not in e.S and x.encode() not in e.b]; ok(not names,n+': linee di collisione '+(' '.join(names) and 'mancano '+' '.join(names) or 'LEGS BODY SHOULDERS'))
print('paracadute a terra')
for lod in ('','_lod1','_lod2'):
    e=E[DOWN+lod]; a=pts(e,{}); b=pts(E[MAN+lod],{3:.955},lambda p:not man(E[MAN+lod])(p))
    ok(not e.args(),DOWN+lod+': nessun argomento')
    ok(a[:,1].min()>-1.12 and a[:,1].max()<-.1 and a[:,0].max()<0,DOWN+lod+': x %.1f..%.1f, y %.2f..%.2f'%(a[:,0].min(),a[:,0].max(),a[:,1].min(),a[:,1].max()))
    ok(np.abs(a.min(0)-b.min(0)).max()<.12 and np.abs(a.max(0)-b.max(0)).max()<.12,DOWN+lod+': coincide con la fine dell\'animazione')
print('OV-10D.lua')
lua=re.sub(r'--[^\n]*','',open(os.path.join(MOD,'OV-10D.lua'),encoding='utf-8',errors='replace').read())
names=re.findall(r'(ejection_seat_name|pilot_name|drop_parachute_name)\s*=\s*"([^"]+)"',lua)
if not names: print('  --   non cita ancora questi modelli')
for k,v in names: ok(v in SEATS+(MAN,DOWN),'%s = "%s" esiste'%(k,v))
seats=[v for k,v in names if k=='ejection_seat_name']
if seats: ok(tuple(seats)==SEATS,'ordine: pilota, osservatore')
print('\n%s'%('TUTTO A POSTO' if not bad else 'PROBLEMI: %d\n  '%len(bad)+'\n  '.join(bad)))
sys.exit(bool(bad))

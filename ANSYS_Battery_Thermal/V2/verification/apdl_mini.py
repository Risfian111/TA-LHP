"""Penerjemah APDL kecil untuk menguji bagian POST1 berkas .dat V2 tanpa ANSYS. Perintah yang tidak dikenal menghasilkan galat.
Hanya mendukung perintah yang dipakai post_dat_v2.inp. Bukan pengganti ANSYS."""
import os, re
import numpy as np


class Apdl:
    """baris: baris POST1. X (n,3), t (nset), U (nset, n) suhu C, E (ne,8), tipe (ne), V (ne), cm: komponen -> himpunan tipe, k: konduktivitas per tipe."""

    def __init__(s, baris, X, t, U, E, tipe, V, cm, k, out="."):
        s.L=baris; s.X=X; s.t=t; s.U=U; s.E=E; s.ty=tipe; s.VE=V; s.cm=cm; s.kk=k; s.out=out; s.log=[]; s.P={}; s.A={}; s.k=None; s.et={}; s.f=None; s.semua()
    def semua(s): s.es=np.ones(len(s.E),bool); s.ns=np.ones(len(s.X),bool)
    def node(s,x,y,z): i=np.flatnonzero(s.ns); return float(i[((s.X[i]-[x,y,z])**2).sum(1).argmin()]+1)
    def ev(s,x):
        x=x.strip().upper()
        if not x: return 0.0
        env={'__builtins__':{},'ABS':abs,'NODE':s.node,**s.P,**{k:(lambda *i,k=k:float(s.A[k][tuple(int(round(j))-1 for j in i)])) for k in s.A}}
        for w in re.findall(r'[A-Z_][A-Z0-9_]*',re.sub(r'\d\.?\d*E[+-]?\d+','',x)):
            if w not in env: raise SystemExit('parameter belum didefinisikan: '+w+' pada '+x)
        return float(eval(x,env))
    def isi(s,l,v):
        l=l.strip().upper(); m=re.match(r'^(\w+)\((.*)\)$',l)
        if m: i=tuple(int(round(s.ev(q)))-1 for q in m.group(2).split(',')); assert min(i)>=0,l; s.A[m.group(1)][i]=v
        else: assert re.match(r'^[A-Z]\w{0,31}$',l),l; s.P[l]=float(v)
    def fluks(s):
        if s.k not in s.et.setdefault('tf',{}):
            T=s.U[s.k][s.E]; P=s.X[s.E]; g=np.zeros((len(s.E),3)); w=[(0,1,2,3,4,5,6,7)]
            dx=[P[:,[1,2,5,6]].mean(1)-P[:,[0,3,4,7]].mean(1),P[:,[2,3,6,7]].mean(1)-P[:,[0,1,4,5]].mean(1),P[:,4:].mean(1)-P[:,:4].mean(1)]; dt=[T[:,[1,2,5,6]].mean(1)-T[:,[0,3,4,7]].mean(1),T[:,[2,3,6,7]].mean(1)-T[:,[0,1,4,5]].mean(1),T[:,4:].mean(1)-T[:,:4].mean(1)]
            G=np.linalg.solve(np.stack(dx,1)+1e-12*np.eye(3),np.stack(dt,1)[...,None])[...,0]; kk=s.kk[s.ty-1]; q=np.linalg.norm(kk*G,axis=1); n=np.zeros(len(s.X)); c=n.copy(); np.add.at(n,s.E.ravel(),np.repeat(q,8)); np.add.at(c,s.E.ravel(),1); s.et['tf'][s.k]=n/np.maximum(c,1)
        return s.et['tf'][s.k]
    def fmt(s,f,v):
        v=iter(v); toks=re.findall(r"'[^']*'|\d*\([^()]*\)|[EF]\d+\.\d+|\d+X",f.strip()[1:-1]); o=''
        def satu(t):
            if t[0]=="'": return t[1:-1]
            if t[-1]=='X': return ' '*int(t[:-1])
            w,d=map(int,t[1:].split('.')); x=next(v)
            if t[0]=='F': r='%.*f'%(d,x); r=r+'.' if d==0 else r
            else:
                r='%.*E'%(d-1,x); a,b=r.split('E'); neg=a.startswith('-'); a=a.lstrip('-').replace('.',''); r=('-' if neg else '')+'0.'+a+'E%+03d'%(int(b)+1 if x else 0)
            assert len(r)<=w,(t,x); return r.rjust(w)
        for t in toks:
            g=re.match(r'^(\d*)\((.*)\)$',t)
            if g: o+=''.join(satu(q) for _ in range(int(g.group(1) or 1)) for q in re.findall(r"'[^']*'|[EF]\d+\.\d+|\d+X",g.group(2)))
            else: o+=satu(t)
        return o
    def cond(s,q):
        a,b=s.ev(q[1]),s.ev(q[3]); assert q[4].strip().upper()=='THEN'; return {'EQ':a==b,'NE':a!=b,'GT':a>b,'LT':a<b,'GE':a>=b,'LE':a<=b}[q[2].strip().upper()]
    def lompat(s,i,buka,tutup,juga=()):
        n=0
        while True:
            i+=1; w=s.L[i].strip().upper().split(',')[0]
            if w==buka: n+=1
            elif w==tutup:
                if n==0: return i
                n-=1
            elif n==0 and w in juga: return i
    def jalan(s):
        i=0; do=[]
        while i<len(s.L):
            l=s.L[i].split('!')[0].strip() if not s.L[i].strip().startswith('(') else s.L[i].strip()
            if not l: i+=1; continue
            assert len(l)<=640; l=re.sub(r'%(\w+)%',lambda m:'%d'%s.P[m.group(1).upper()] if float(s.P[m.group(1).upper()]).is_integer() else repr(s.P[m.group(1).upper()]),l); q=[x.strip() for x in re.split(r',(?![^(]*\))',l)]; c=q[0].upper()
            if re.match(r'^[A-Za-z]\w*(\([^=]*\))?\s*=',l): a,b=l.split('=',1); s.isi(a,s.ev(b))
            elif c=='*DO': s.isi(q[1],s.ev(q[2])); do.append([i,q[1].upper(),s.ev(q[3])]); 
            elif c=='*ENDDO':
                d=do[-1]; s.P[d[1]]+=1
                if s.P[d[1]]<=d[2]: i=d[0]
                else: do.pop()
            elif c=='*IF':
                if not s.cond(q): i=s.lompat(i,'*IF','*ENDIF',('*ELSE',))
            elif c=='*ELSE': i=s.lompat(i,'*IF','*ENDIF')
            elif c=='*ENDIF': pass
            elif c=='*DIM': assert q[2].upper()=='ARRAY'; s.A[q[1].upper()]=np.zeros((int(s.ev(q[3])),int(s.ev(q[4]))))
            elif c=='*GET':
                e,n,it,i2=(q[2:]+['']*4)[:4]; e,it,i2=e.upper(),it.upper(),i2.upper()
                if e=='ACTIVE' and it=='SET': v={'NSET':s.k+1,'TIME':s.t[s.k]}[i2]
                elif e=='SSUM' and it=='ITEM': v=s.sum[i2]
                elif e=='SORT': v={'MAX':s.so.max(),'MIN':s.so.min()}[it]
                elif e=='NODE' and it=='TEMP': v=s.U[s.k][int(s.ev(n))-1]
                else: raise SystemExit('*GET tidak dikenal: '+l)
                s.isi(q[1],v)
            elif c=='SET': s.k=len(s.t)-1 if q[1].upper()=='LAST' else int(s.ev(q[7]))-1; assert q[1].upper()=='LAST' or q[1:7]==['']*6; assert 0<=s.k<len(s.t)
            elif c=='ALLSEL': s.semua()
            elif c=='CMSEL': assert q[1].upper()=='S' and q[3].upper()=='ELEM'; s.es=np.isin(s.ty,list(s.cm[q[2].upper()]))
            elif c=='ESEL': assert [x.upper() for x in q[1:4]]==['S','TYPE','']; s.es=(s.ty>=s.ev(q[4]))&(s.ty<=s.ev(q[5]))
            elif c=='NSLE': assert q[1].upper()=='S'; s.ns=np.zeros(len(s.X),bool); s.ns[np.unique(s.E[s.es])]=True
            elif c=='ETABLE': s.et[q[1].upper()]=np.where(s.es,{'TEMP':s.U[s.k][s.E].mean(1),'VOLU':s.VE}[q[2].upper()],0)
            elif c=='SMULT': s.et[q[1].upper()]=s.et[q[2].upper()]*s.et[q[3].upper()]
            elif c=='SSUM': s.sum={k:v[s.es].sum() for k,v in s.et.items() if k!='tf'}
            elif c=='NSORT': s.so=(s.U[s.k] if q[1].upper()=='TEMP' else s.fluks() if [x.upper() for x in q[1:3]]==['TF','SUM'] else 1/0)[s.ns]
            elif c=='*CFOPEN': assert s.f is None; s.f=open(os.path.join(s.out,q[1]+'.'+q[2]),'w')
            elif c=='*CFCLOS': s.f.close(); s.f=None
            elif c=='*VWRITE':
                i+=1; f=s.L[i].strip(); assert f[0]=='(' and f[-1]==')' and len(f)<=80,(len(f),f); a=re.findall(r'\w+\([^)]*\)|\w+',l[7:])
                if a and '(' in a[0]:
                    n,_=a[0].split('('); kol=[int(s.ev(x[x.index(',')+1:-1]))-1 for x in a]
                    for r in s.A[n.upper()]: s.f.write(s.fmt(f,[r[k] for k in kol])+'\n')
                else: s.f.write(s.fmt(f,[s.ev(x) for x in a])+'\n')
            elif c in ('PLNSOL','EPLOT'): s.log.append('%-16s t=%7.1f s, %5d elemen %s, %5d simpul, maks %s'%(','.join(q),s.t[s.k],s.es.sum(),sorted(set(s.ty[s.es]))[:8],s.ns.sum(),'%.3f'%(s.U[s.k] if q[1:2]==['TEMP'] else s.fluks())[s.ns].max() if c=='PLNSOL' else '-'))
            elif c in ('FINISH','/POST1','/GRAPHICS','/SHOW','/GFILE','/RGB','/PLOPTS','/VUP','/VIEW','/AUTO','/TITLE'): assert c!='/TITLE' or len(l)<=79
            else: raise SystemExit('perintah tidak dikenal: '+l)
            i+=1
        assert not do and s.f is None

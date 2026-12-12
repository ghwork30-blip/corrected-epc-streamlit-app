"""Independent EPC audit: no property identifiers are written to the outputs.
Run with --allow-partial only for a documented incomplete extract.
The original manuscript cohort is reconstructed from an exact SHA-256-identified prefix.
A larger available file is a sensitivity test, not an independent sample.
"""
import argparse, csv, io, hashlib, json, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter
from itertools import combinations, product
from fractions import Fraction as F
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from numba import njit
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
PREFIX_BYTES=192561152
PREFIX_HASH="503094cff95d2b8e06a3b0445bfcb77385762decbc83387b27dfa009ec7da279"
FIELDS=['certificate_number','uprn','uprn_source','inspection_date','lodgement_date','report_type','property_type','total_floor_area','energy_consumption_current','co2_emissions_current','local_authority','number_habitable_rooms','transaction_type','main_fuel','construction_age_band','built_form','current_energy_rating']
def read_stream(f):
    r=csv.reader(f,strict=True); hd=next(r); ix=[hd.index(c) for c in FIELDS]; rows=[]; bad=[]; err=None
    try:
        for i,row in enumerate(r,1):
            if len(row)!=len(hd): bad.append((i,len(row))); continue
            rows.append([row[k] for k in ix])
    except csv.Error as e:
        if 'unexpected end of data' not in str(e): raise
        err=str(e)
    return pd.DataFrame(rows,columns=FIELDS),{'fields':len(hd),'bad':bad,'error':err}
def prep(u):
    v=u.copy()
    for c in ['inspection_date','lodgement_date']: v[c]=pd.to_datetime(v[c],errors='coerce')
    for c in ['total_floor_area','energy_consumption_current','co2_emissions_current','number_habitable_rooms']:v[c]=pd.to_numeric(v[c],errors='coerce')
    return v

@njit
def inv_count(x,y):
 n=len(x); bit=np.zeros(n+1,np.int64);D=0;eligible=0;processed=0;i=0
 while i<n:
  j=i+1
  while j<n and x[j]==x[i]:j+=1
  for k in range(i,j):
   t=y[k]; q=0
   while t>0:
    q+=bit[t];t-=t&-t
   D+=processed-q
  eligible+=(j-i)*processed
  for k in range(i,j):
   t=y[k]
   while t<=n:
    bit[t]+=1;t+=t&-t
  processed+=j-i;i=j
 return D,eligible

def pair(v,report=None,start=None,end=None,assessor=False,rooms=False,cap=None,tight=False,gap=365,latest=False):
 a=v.loc[v.uprn.str.fullmatch('[1-9][0-9]*') & (v.inspection_date<=v.lodgement_date) & v.total_floor_area.between(20 if tight else 10,300 if tight else 1000) & v.energy_consumption_current.between(1,1000 if tight else 2000) & v.property_type.isin(['House','Flat','Maisonette','Bungalow']) & v.report_type.isin(['2','3'])].copy()
 if report:a=a[a.report_type==report]
 if start:a=a[a.inspection_date>=start]
 if end:a=a[(a.inspection_date<=end)&(a.lodgement_date<=end)]
 if assessor:a=a[a.uprn_source=='Energy Assessor']
 valid=len(a)
 keys=['uprn','inspection_date']
 distinct=a.drop_duplicates(keys+['total_floor_area','energy_consumption_current','property_type','report_type'])
 conflicts=distinct.loc[distinct.duplicated(keys,keep=False),keys].drop_duplicates()
 a=a.merge(conflicts.assign(conflict=True),on=keys,how='left')
 a=a.loc[a.conflict.isna()].sort_values(keys+['lodgement_date','certificate_number']).drop_duplicates(keys,keep='last')
 nd=len(a)
 a=a[a.duplicated('uprn',keep=False)]
 repeated=a.uprn.nunique()
 if latest:a=a.groupby('uprn').tail(2)
 m=a.drop_duplicates('uprn').merge(a.drop_duplicates('uprn',keep='last'),on='uprn',suffixes=('_0','_1'))
 m['gap']=(m.inspection_date_1-m.inspection_date_0).dt.days
 m=m[(m.gap>=gap)&(m.property_type_0==m.property_type_1)&(m.report_type_0==m.report_type_1)].copy()
 m['A0']=m.total_floor_area_0;m['A1']=m.total_floor_area_1
 m['I0']=m.energy_consumption_current_0;m['I1']=m.energy_consumption_current_1
 m['E0']=m.A0*m.I0;m['E1']=m.A1*m.I1
 m['r']=1-m.I1/m.I0;m['g']=m.A1/m.A0-1;m['d']=m.E0-m.E1;m['S']=m.d/m.E0
 if rooms:m=m[(m.number_habitable_rooms_0>0)&(m.number_habitable_rooms_0==m.number_habitable_rooms_1)]
 if cap is not None:m=m[m.g.abs()<=cap+1e-10]
 return m,dict(valid_records=valid,conflicting_dates=len(conflicts),unique_dates=nd,repeated_properties=repeated,matched=len(m))

def rank(r,d):
 x=np.round(np.array(r),10);y=np.round(np.array(d),8)
 order=np.argsort(x,kind='stable'); yr=np.unique(y,return_inverse=True)[1]+1
 D,N=inv_count(x[order],yr[order])
 return int(D),int(N),100*D/N if N else np.nan

def stats(m):
 z=m[m.r>1e-10]; D,N,rr=rank(z.r,z.d); k=len(z)//6
 d=z.d.to_numpy();r=np.round(z.r.to_numpy(),10)
 a=np.argsort(-d,kind='stable')[:k];b=np.lexsort((-d,-r))[:k];c=np.lexsort((d,-r))[:k]
 opt=d[a].sum()
 return dict(n=len(m),improvers=len(z),increase=int((z.d<-1e-8).sum()),increase_pct=100*(z.d<-1e-8).mean(),same=int((z.d.abs()<=1e-8).sum()),discordant=D,eligible=N,rate=rr,fixed=rank(z.r,z.E0*z.r)[2],equal=rank(z.r,z.S)[2],k=k,optimum=opt,best=d[b].sum(),worst=d[c].sum(),loss_min=100*(opt-d[b].sum())/opt,loss_max=100*(opt-d[c].sum())/opt,overlap=len(np.intersect1d(a,b)))

def direct_regret(d,w,idx):
 v=(d+w).copy();v[idx]=d[idx]-w[idx]
 return np.sort(v)[-len(idx):].sum()-v[idx].sum()

def exact_select(d,w,k):
 L=d-w;U=d+w;n=len(d)
 lo=np.sort(L)[-k];hi=np.sort(U)[-k]
 ends=np.unique(np.r_[L,U]);ends=ends[(ends>=lo)&(ends<=hi)]
 best=float('inf');chosen=None
 for t in ends:
  # Select largest benefit L+clipped difference, equivalent to min marginal
  score=L+np.clip(U-t,0,U-L)
  idx=np.argpartition(score,-k)[-k:]
  val=k*t+np.maximum(U-t,0).sum()-score[idx].sum()
  if val<best:best=val;chosen=idx.copy()
 check=direct_regret(d,w,chosen)
 assert abs(best-check)<1e-4
 return chosen,check,len(ends)

def robust(m):
 z=m[m.r>1e-10];d=z.d.to_numpy();r=np.round(z.r.to_numpy(),10);total=(z.E0+z.E1).to_numpy();k=len(d)//6
 opt=np.argsort(-d,kind='stable')[:k];ip=np.lexsort((-d,-r))[:k]
 out=[]
 for eps in [0,.02,.05,.10]:
  w=eps*total;idx,val,n=exact_select(d,w,k)
  out.append(dict(epsilon=eps,k=k,thresholds=n,worst_abs=float(direct_regret(d,w,opt)),worst_int=float(direct_regret(d,w,ip)),worst_robust=float(val),nominal_robust=float(d[idx].sum()),overlap=len(np.intersect1d(opt,idx))))
 return out

def boot_ind(m,B=200,seed=20261210):
 z=m[m.r>1e-10];rr=z.r.to_numpy();dd=z.d.to_numpy();rng=np.random.default_rng(seed)
 a=[]
 for _ in range(B):
  ids=rng.integers(len(z),size=len(z))
  a.append([100*(dd[ids]<-1e-8).mean(),rank(rr[ids],dd[ids])[2]])
 return np.quantile(a,[.025,.5,.975],axis=0).tolist()

def carbon(m):
 z=m[m.r>1e-10];z=z[z.co2_emissions_current_0.between(0,100)&z.co2_emissions_current_1.between(0,100)].copy()
 c=(z.co2_emissions_current_0-z.co2_emissions_current_1).to_numpy();d=z.d.to_numpy();r=np.round(z.r.to_numpy(),10);k=len(z)//6
 co=np.argsort(-c,kind='stable')[:k];en=np.argsort(-d,kind='stable')[:k];ip=np.lexsort((-d,-r))[:k]
 return dict(n=len(z),k=k,carbon_opt=float(c[co].sum()),energy_priority=float(c[en].sum()),intensity_priority=float(c[ip].sum()),rank_rate=rank(d,c)[2],spearman=float(spearmanr(d,c).statistic))

def area_bands(m):
 z=m[m.r>1e-10].copy()
 z['area_band']=pd.cut(z.g,[-np.inf,-.10,-.02,.02,.10,.25,np.inf],labels=['< -10%','-10 to -2%','-2 to +2%','+2 to +10%','+10 to +25%','> +25%'])
 b=z.groupby('area_band',observed=True).agg(n=('d','size'),increased=('d',lambda a:(a<-1e-8).sum()),median_r=('r','median'),median_s=('S','median')).reset_index()
 b['increase_pct']=100*b.increased/b.n
 return b

def curves(m):
 z=m[m.r>1e-10];d=z.d.to_numpy();r=np.round(z.r.to_numpy(),10)
 opt=np.cumsum(np.sort(d)[::-1]);best=np.cumsum(d[np.lexsort((-d,-r))]);worst=np.cumsum(d[np.lexsort((d,-r))]);k=np.arange(1,len(d)+1)
 return pd.DataFrame(dict(k=k,fraction=k/len(d),optimum=opt,best=best,worst=worst,loss_min=np.where(opt>0,100*(opt-best)/opt,np.nan),loss_max=np.where(opt>0,100*(opt-worst)/opt,np.nan)))

def exact_ranks(m):
 z=m[m.r>1e-10]
 # convert parsed numbers to exact decimals as rendered by source numeric data
 a0=list(map(lambda x:F(str(x)),z.A0));a1=list(map(lambda x:F(str(x)),z.A1))
 i0=list(map(lambda x:F(str(x)),z.I0));i1=list(map(lambda x:F(str(x)),z.I1))
 r=[1-b/a for a,b in zip(i0,i1)]
 d=[a*b-c*e for a,b,c,e in zip(a0,i0,a1,i1)]
 rr={a:i+1 for i,a in enumerate(sorted(set(r)))};dd={a:i+1 for i,a in enumerate(sorted(set(d)))}
 x=np.array([rr[a] for a in r]);y=np.array([dd[a] for a in d]);order=np.argsort(x,kind='stable')
 D,N=inv_count(x[order],y[order])
 return dict(n=len(z),discordant=int(D),eligible=int(N),rate=float(100*D/N),tie_r=len(z)*(len(z)-1)//2-int(N),absolute_ties=sum(c*(c-1)//2 for c in __import__('collections').Counter(d).values()),joint_ties=sum(c*(c-1)//2 for c in __import__('collections').Counter(zip(r,d)).values()))

def quadrants(m):
 r=m.r;d=m.d
 return dict(both_improve=int(((r>1e-10)&(d>1e-8)).sum()),intensity_only=int(((r>1e-10)&(d<-1e-8)).sum()),annual_only=int(((r<-1e-10)&(d>1e-8)).sum()),both_worse=int(((r<-1e-10)&(d<-1e-8)).sum()),ties=int(((r.abs()<=1e-10)|(d.abs()<=1e-8)).sum()))

def figures(out,mo,m,mq,oldrows,newrows,go,ao,pco,ro):
 figdir=out/'figures';figdir.mkdir(exist_ok=True)
 plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
 def save(fig,name):
  fig.tight_layout();fig.savefig(figdir/(name+'.pdf'),bbox_inches='tight');fig.savefig(figdir/(name+'.png'),dpi=300,bbox_inches='tight');plt.close(fig)
 # Original fingerprint-matched cohort, not newer prefix.
 x=100*mo.r;y=100*mo.S;ok=x.between(-100,100)&y.between(-100,100)
 fig,ax=plt.subplots(figsize=(5.4,4))
 h=ax.hexbin(x[ok],y[ok],gridsize=48,bins='log',mincnt=1,cmap='viridis')
 ax.axvline(0,color='k',lw=.8);ax.axhline(0,color='k',lw=.8);ax.plot([-100,100],[-100,100],ls='--',c='0.5',lw=.8)
 ax.set(xlabel='Intensity improvement r (%)',ylabel='Annual relative saving S (%)',xlim=(-100,100),ylim=(-100,100),title=f'{ok.sum():,} of {len(mo):,} pairs within plot window')
 fig.colorbar(h,ax=ax,label='Property pairs per hexagon (log scale)');save(fig,'divergence')
 fig,ax=plt.subplots(figsize=(5.4,3.2))
 ax.bar(np.arange(len(ao)),ao.increase_pct)
 ax.set_xticks(np.arange(len(ao)),ao.area_band.astype(str),rotation=25,ha='right')
 ax.set(ylabel='Annual increase among\nintensity improvers (%)',xlabel='Reported area change',ylim=(0,52))
 for i,a in ao.iterrows():ax.text(i,a.increase_pct+.6,f'{a.increase_pct:.1f}%\nn={a.n:,}',ha='center',fontsize=7)
 save(fig,'area_bands')
 fig,ax=plt.subplots(figsize=(6.3,4.0));yy=np.arange(len(oldrows))
 ax.scatter([a['rate'] for a in oldrows],yy,label='Strict rank reversal',marker='o')
 ax.scatter([a['increase_pct'] for a in oldrows],yy,label='Intensity improves, annual energy rises',marker='s')
 ax.set_yticks(yy,[a['spec'] for a in oldrows]);ax.invert_yaxis();ax.set(xlabel='Rate (%)',xlim=(0,26));ax.legend(loc='lower right',fontsize=7);ax.grid(axis='x',alpha=.2);save(fig,'sensitivity')
 fig,ax=plt.subplots(figsize=(5.4,2.8));yy=np.arange(len(go))
 ax.barh(yy,[a['rate'] for a in go]);ax.set_yticks(yy,[f"{a['group']} (n={a['improvers']:,})" for a in go]);ax.set(xlabel='Strict pairwise reversals (%) within subgroup',xlim=(0,25))
 for i,a in enumerate(go):ax.text(a['rate']+.2,i,f"{a['rate']:.1f}%",va='center',fontsize=8)
 save(fig,'typology')
 fig,ax=plt.subplots(figsize=(5.4,3.2));x=100*pco.fraction
 ax.fill_between(x,pco.loss_min,pco.loss_max,alpha=.25,label='Tie-dependent range')
 ax.plot(x,pco.loss_min,lw=1,label='Best intensity ties');ax.plot(x,pco.loss_max,lw=.8,label='Worst intensity ties')
 ax.axvline(100/6,ls='--',color='0.4',lw=.8);ax.set(xlabel='Selected share of intensity-improving properties (%)',ylabel='Nominal opportunity loss (%)',xlim=(0,100),ylim=(0,100));ax.legend(fontsize=7);save(fig,'portfolio')
 fig,ax=plt.subplots(figsize=(5.4,3.2));a=pd.DataFrame(ro);eps=100*a.epsilon
 ax.plot(eps,a.worst_int/1e6,'o-',label='Intensity (favorable ties)')
 ax.plot(eps,a.worst_abs/1e6,'s-',label='Nominal absolute-saving optimum')
 ax.plot(eps,a.worst_robust/1e6,'x--',label='Exact minimax regret',ms=8)
 ax.set(xlabel='Assumed energy perturbation bound (%)',ylabel='Worst regret (GWh/year)');ax.set_xticks(eps);ax.legend(fontsize=7);ax.grid(alpha=.2);save(fig,'minimax')
 fig,ax=plt.subplots(figsize=(5.4,3.8));x=mq.SUPERF_UTILE_RISCALDATA;y=mq.EP_GL_NREN;ok=(x<=250)&(y<=600)
 h=ax.hexbin(x[ok],y[ok],gridsize=46,mincnt=1,bins='log',cmap='viridis')
 ax.set(xlabel='Reported heated floor area (m²)',ylabel='Non-renewable primary intensity (kWh/m²/year)',xlim=(10,250),ylim=(0,600),title=f'{ok.sum():,} of {len(mq):,} screened certificates within window')
 fig.colorbar(h,ax=ax,label='Certificates per hexagon (log scale)');save(fig,'milan_context')
 # separate sensitivity chart: paired, nested samples, not independent
 fig,ax=plt.subplots(figsize=(6.2,4.0));yy=np.arange(len(oldrows))
 a=[x['rate'] for x in oldrows];b=[x['rate'] for x in newrows]
 for i in yy:ax.plot([a[i],b[i]],[i,i],color='0.7',lw=1,zorder=1)
 ax.scatter(a,yy,label='Original prefix: 181,196 records',marker='o',zorder=2)
 ax.scatter(b,yy,label='Larger prefix: 229,640 records',marker='s',zorder=2)
 ax.set_yticks(yy,[x['spec'] for x in oldrows]);ax.invert_yaxis();ax.set(xlabel='Strict pairwise ranking reversals (%)',xlim=(10,23));ax.legend(fontsize=7,loc='lower left');ax.grid(axis='x',alpha=.2);save(fig,'prefix_sensitivity')

SPECS=[('Main', {}), ('RdSAP', {'report': '2'}), ('2019-2025', {'report': '2', 'start': '2019-10-01', 'end': '2025-06-14'}), ('Assessor UPRN', {'report': '2', 'assessor': True}), ('Stable rooms', {'report': '2', 'rooms': True}), ('Area <=10%', {'report': '2', 'cap': 0.1}), ('Area <=2%', {'report': '2', 'cap': 0.02}), ('Tighter', {'report': '2', 'tight': True}), ('Gap >=3 years', {'report': '2', 'gap': 1095}), ('Latest two', {'report': '2', 'latest': True})]

def milan_read(it):
    with zipfile.ZipFile(it) as zz:
        assert zz.testzip() is None
        name=next(s for s in zz.namelist() if s.endswith('.csv'))
        with zz.open(name) as f: ih=pd.read_csv(f,sep=';',nrows=0).columns.tolist()
        ic=['COD_APE','DATA_INS','RESIDENZIALE','NON_RESIDENZIALE','COMUNE','SUPERF_UTILE_RISCALDATA','EP_GL_NREN','RISTRUTTURAZIONE_IMPORTANTE','RIQUALIFICAZIONE_ENERGETICA']
        with zz.open(name) as f: mi=pd.read_csv(f,sep=';',usecols=ic,dtype=str)
    mi0=mi[(mi.COMUNE=='MILANO')&(mi.RESIDENZIALE=='true')&(mi.NON_RESIDENZIALE=='false')].copy()
    for col in ['SUPERF_UTILE_RISCALDATA','EP_GL_NREN']:mi0[col]=pd.to_numeric(mi0[col],errors='coerce')
    mq=mi0[mi0.SUPERF_UTILE_RISCALDATA.between(10,1000)&mi0.EP_GL_NREN.between(1,2000)].copy()
    annual=mq.SUPERF_UTILE_RISCALDATA*mq.EP_GL_NREN
    mil=dict(total=len(mi),fields=len(ih),res_city=len(mi0),screened=len(mq),unique_certificate=mi.COD_APE.nunique(),area_median=mq.SUPERF_UTILE_RISCALDATA.median(),intensity_median=mq.EP_GL_NREN.median(),annual_median=annual.median(),area_max=mi0.SUPERF_UTILE_RISCALDATA.max(),major_renovation=int(mq.RISTRUTTURAZIONE_IMPORTANTE.eq('true').sum()),energy_renovation=int(mq.RIQUALIFICAZIONE_ENERGETICA.eq('true').sum()),sha256=hashlib.file_digest(it.open('rb'),'sha256').hexdigest())
    return mq,mil
def read_source_rows_xlsx(f):
 ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
 with zipfile.ZipFile(f) as z:
  strings=[]
  if 'xl/sharedStrings.xml' in z.namelist():
   strings=[''.join(t.text or '' for t in s.findall('.//m:t',ns)) for s in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si',ns)]
  tree=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
  vals=[[None]*6 for _ in range(260)]
  for c in tree.findall('.//m:c',ns):
   addr=c.attrib['r']; col=''.join(a for a in addr if a.isalpha());row=int(''.join(a for a in addr if a.isdigit()))
   if col not in 'ABCDEF' or len(col)!=1 or row>260:continue
   elem=c.find('m:v',ns);kind=c.attrib.get('t')
   if kind=='inlineStr':value=''.join(t.text or '' for t in c.findall('.//m:t',ns))
   elif elem is None:continue
   elif kind=='s':value=strings[int(elem.text)]
   elif kind in ['str','e']:value=elem.text
   else:value=float(elem.text)
   vals[row-1][ord(col)-65]=value
 return vals


def source_case(root):
    # Source-cell audit using the original workbook values, not prior derived results.
    reg=[];ls=[]
    names=['before-intervension.xlsx','after1st-intervension.xlsx','afetr2nd-intervension.xlsx']
    for i,name in enumerate(names):
        f=root/name
        vals=read_source_rows_xlsx(f)
        rr=[181,192,190][i]; h=[184,195,193][i]; dhw=[225,236,234][i]; ch=[186,197,195][i]; cw=[227,238,236][i]
        a=vals[4][3]; q=vals[rr-1][3]; e=vals[38][3]; vol=vals[7][3]
        for j in [5,8,11,19,39,40,42,rr,h,dhw,ch,cw]:
            row=vals[j-1];reg.append(dict(file=name,sheet='Sheet1',cell=f'D{j}',label=row[1],code=row[0],unit=row[2],value=row[3]))
        ls.append(dict(scenario=i,area=a,volume=vol,heating=q,intensity=e,primary=vals[h-1][3]+vals[dhw-1][3],annual_nren=a*e,carbon=a*(vals[ch-1][3]+vals[cw-1][3])))
    return reg,ls
def tests():
    rng=np.random.default_rng(42)
    for j in range(100):
        d=rng.integers(-15,40,7).astype(float);w=rng.integers(0,20,7).astype(float);k=int(rng.integers(1,7))
        sel,val,_=exact_select(d,w,k)
        oracle=min(direct_regret(d,w,np.array(s)) for s in combinations(range(7),k))
        assert abs(val-oracle)<1e-8
    for j in range(50):
        x=rng.integers(0,10,40);y=rng.integers(-10,30,40)
        i,jj=np.triu_indices(40,1);D,N,_=rank(x,y)
        assert D==((x[i]-x[jj])*(y[i]-y[jj])<0).sum() and N==(x[i]!=x[jj]).sum()
    syn=[(r,s*(r-g*(1-r))) for s,g,r in product(map(F,['.5','1','2']),map(F,['0','.1','.25','.5']),map(F,['.2','.35','.5','.65','.8']))]
    assert len(syn)==60 and sum((a[0]-b[0])*(a[1]-b[1])<0 for a,b in combinations(syn,2))==250
    assert sum(a[0]!=b[0] for a,b in combinations(syn,2))==1440
def run(args):
    out=args.out;out.mkdir(exist_ok=True,parents=True)
    with args.uk.open('rb') as f: prefix=f.read(PREFIX_BYTES)
    if hashlib.sha256(prefix).hexdigest()!=PREFIX_HASH:
        raise ValueError('Original manuscript prefix fingerprint mismatch; do not substitute a different extract.')
    with io.TextIOWrapper(io.BytesIO(prefix),encoding='utf-8-sig',newline='') as f: uo,integrity_old=read_stream(f)
    del prefix
    with args.uk.open(encoding='utf-8-sig',newline='') as f: u,integrity=read_stream(f)
    if (integrity['bad'] or integrity['error']) and not args.allow_partial:
        raise ValueError('Malformed/truncated input; re-download or use --allow-partial only for labelled exploratory work.')
    assert len(uo)==181196
    assert u.certificate_number.duplicated().sum()==0
    assert u.local_authority.eq('E08000003').all()
    v=prep(u);vo=prep(uo)
    mo,fo=pair(vo);m,flow=pair(v);so=stats(mo);main=stats(m)
    oldrows=[];newrows=[]
    for label,opts in SPECS:
        for vv,rr in [(vo,oldrows),(v,newrows)]:
            mm,_=pair(vv,**opts);rr.append(dict(spec=label,**stats(mm)))
    tests()
    ro=robust(mo);rn=robust(m);bo=boot_ind(mo);bn=boot_ind(m)
    co=carbon(mo);cn=carbon(m)
    mq,mil=milan_read(args.milan)
    ao=area_bands(mo);an=area_bands(m);pco=curves(mo);pcn=curves(m)
    go=[dict(group=n,**stats(a)) for n,a in mo.groupby('property_type_0')]
    gn=[dict(group=n,**stats(a)) for n,a in m.groupby('property_type_0')]
    ex_o=exact_ranks(mo);ex_n=exact_ranks(m)
    reg,ls=source_case(args.workbooks)
    for name,df in [('source_cells',pd.DataFrame(reg)),('la_salle',pd.DataFrame(ls)),('sensitivity_original',pd.DataFrame(oldrows)),('sensitivity_larger',pd.DataFrame(newrows)),('subgroups_original',pd.DataFrame(go)),('subgroups_larger',pd.DataFrame(gn)),('portfolio_original',pco),('portfolio_larger',pcn),('area_bands_original',ao),('area_bands_larger',an),('minimax_original',pd.DataFrame(ro)),('minimax_larger',pd.DataFrame(rn))]:
        df.to_csv(out/(name+'.csv'),index=False)
    data=dict(hashes={'manchester_current':hashlib.file_digest(args.uk.open('rb'),'sha256').hexdigest(),'manchester_original_prefix':PREFIX_HASH,'milan':mil['sha256']},bytes={'original_prefix':PREFIX_BYTES,'larger':args.uk.stat().st_size},complete_records={'original_prefix':len(vo),'larger':len(v)},malformed_larger=integrity['bad'],old_flow=fo,new_flow=flow,original=so,larger=main,exact_ranking_original=ex_o,exact_ranking_larger=ex_n,bootstrap_original=bo,bootstrap_larger=bn,carbon_original=co,carbon_larger=cn,quadrants_original=quadrants(mo),quadrants_larger=quadrants(m),minimax_original=ro,minimax_larger=rn,milan=mil,la_salle=ls,source_missing={k:int(n) for k,n in u.eq('').sum().items()},rank_tests=50,minimax_tests=100)
    (out/'results.json').write_text(json.dumps(data,indent=2,default=lambda x:x.item() if hasattr(x,'item') else str(x)))
    figures(out,mo,m,mq,oldrows,newrows,go,ao,pco,ro)
    print(json.dumps({'original':so,'larger':main,'integrity_original':integrity_old,'integrity_larger':integrity},indent=2))
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--uk',type=Path,required=True)
    ap.add_argument('--milan',type=Path,required=True)
    ap.add_argument('--workbooks',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--allow-partial',action='store_true')
    run(ap.parse_args())

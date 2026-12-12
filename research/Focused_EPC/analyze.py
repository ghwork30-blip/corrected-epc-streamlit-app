import csv,io,zipfile,hashlib,json,sys
from pathlib import Path
import pandas as pd,numpy as np
from scipy.stats import spearmanr,kendalltau
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
out=Path(__file__).resolve().parent; data=Path(sys.argv[1]);figs=out.parent.parent/'Figures'/'NEFA_focused';figs.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(out.parent/'NEFA_external'));import verify_epc as old
R={}; integrity={}
def read(pattern,sep,cols):
 path=next(data.glob(pattern));rows=[];h=hashlib.sha256()
 with zipfile.ZipFile(path) as z:
  name=z.namelist()[0]
  with z.open(name) as f:
   for b in iter(lambda:f.read(2**20),b''):h.update(b)
  with z.open(name) as f:
   rd=csv.reader(io.TextIOWrapper(f,encoding='utf-8-sig',errors='strict',newline=''),delimiter=sep,strict=True);header=next(rd);ix=[header.index(c) for c in cols]
   for i,r in enumerate(rd,1):
    if len(r)!=len(header):raise ValueError((i,len(r)))
    rows.append([r[j] for j in ix])
  integrity[path.name]=dict(rows=len(rows),columns=len(header),sha256_csv=h.hexdigest(),bytes=z.getinfo(name).file_size,malformed=0,crc_pass=True)
 return pd.DataFrame(rows,columns=cols)
def num(d,cols):
 for c in cols:d[c]=pd.to_numeric(d[c],errors='coerce')
def save(f,n):
 f.tight_layout();f.savefig(figs/(n+'.pdf'),bbox_inches='tight');f.savefig(figs/(n+'.png'),dpi=240,bbox_inches='tight');plt.close(f)
def quant(x):return list(map(float,np.quantile(x,[.25,.5,.75])))
def dump():
 R['integrity']=integrity;(out/'results.json').write_text(json.dumps(R,indent=2,default=lambda x:x.item()))
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
cols=['COD_APE','RESIDENZIALE','NON_RESIDENZIALE','COMUNE','ANNO_COSTRUZIONE','SUPERF_UTILE_RISCALDATA','VOLUME_LORDO_RISCALDATO','SUPERFICIE_DISPERDENTE','RAPPORTO_SV','EP_H_ND','EP_GL_NREN','EP_GL_REN','EMISSIONI_CO2','CI_TIPO_IMPIANTO_1','INTERO_EDIFICIO','UNITA_IMMOBILIARE','RISTRUTTURAZIONE_IMPORTANTE','RIQUALIFICAZIONE_ENERGETICA']
m=read('ds623*.zip',';',cols);num(m,cols[5:13]);m=m.rename(columns=dict(zip(cols[5:13],['A','V','Surf','SV','H','I','Ren','CO2'])))
b=m[(m.RESIDENZIALE.str.lower()=='true')&(m.NON_RESIDENZIALE.str.lower()=='false')&(m.COMUNE=='MILANO')];a=b[b.A.between(10,1000)&b.I.between(1,2000)].copy()
R['milan_base']=dict(raw=len(m),unique=m.COD_APE.nunique(),residential=len(b),screened=len(a),median_area=a.A.median(),median_I=a.I.median(),median_annual=(a.A*a.I).median(),major_flag=(a.RISTRUTTURAZIONE_IMPORTANTE.str.lower()=='true').sum(),energy_flag=(a.RIQUALIFICAZIONE_ENERGETICA.str.lower()=='true').sum())
g=a[a.V.between(20,10000)&a.Surf.between(1,20000)&a.H.between(0,2000)].copy();g['C']=g.Surf/g.V;g['VA']=g.V/g.A;g=g[g.C.between(.02,5)&g.VA.between(1,15)];w=g[g.SV.notna()].copy();w['err']=(w.C-w.SV).abs();t=w[w.err<=np.maximum(.001,.01*w.C)].copy()
s=t.ANNO_COSTRUZIONE;yr=pd.to_numeric(s.str.extract(r'(\d{4})')[0],errors='coerce');yr=yr.where(~s.str.contains('Prima',case=False),1929);yr=yr.where(~s.str.contains('Dopo',case=False),2007);t['age']=pd.cut(yr,[-np.inf,1945,1976,2006,np.inf]).astype(str);t['unit']=np.where(t.UNITA_IMMOBILIARE.str.lower()=='true','unit',np.where(t.INTERO_EDIFICIO.str.lower()=='true','whole','other'))
X=pd.concat([pd.DataFrame({'logC':np.log(t.C),'logA':np.log(t.A)}),pd.get_dummies(t[['age','unit']],drop_first=True,dtype=float)],axis=1);X.insert(0,'constant',1.);y=np.log1p(t.H.to_numpy());coef=np.linalg.lstsq(X.to_numpy(float),y,rcond=None)[0];pr=X.to_numpy(float)@coef
R['geometry']=dict(pre_agreement=len(g),reported_sv=len(w),n=len(t),agreement_pct=100*len(t)/len(w),median_error=w.err.median(),quantiles={c:quant(t[c]) for c in ['A','V','Surf','C','H']},spearman=spearmanr(t.C,t.H).statistic,spearman_without_agreement=spearmanr(g.C,g.H).statistic,coefficients=dict(zip(X.columns,coef)),r2=1-((y-pr)**2).sum()/((y-y.mean())**2).sum(),doubling_pct=100*(2**coef[1]-1))
bins=t.groupby(pd.qcut(t.C,5,duplicates='drop'),observed=True).agg(n=('H','size'),C=('C','median'),H=('H','median'),q25=('H',lambda z:z.quantile(.25)),q75=('H',lambda z:z.quantile(.75)));bins.to_csv(out/'geometry_bins.csv')
f,ax=plt.subplots(figsize=(7,3.3));ax.hist(t.C,bins=np.linspace(0,2,61));ax.set(xlabel='Heat-loss surface / gross volume (1/m)',ylabel='Certificates',title=f'{(t.C<=2).sum():,} of {len(t):,} certificates shown');save(f,'compactness')
f,ax=plt.subplots(figsize=(7,4));lim=t.C.between(0,2)&t.H.between(0,400);h=ax.hexbin(t.C[lim],t.H[lim],gridsize=48,bins='log',mincnt=1);f.colorbar(h,ax=ax,label='Certificates per bin (log scale)');ax.plot(bins.C,bins.H,'o-',label='Full-cohort quintile medians');ax.set(xlabel='Surface/volume (1/m)',ylabel='Useful heating (kWh/m²/year)',title=f'{lim.sum():,} of {len(t):,} within window');ax.legend();save(f,'heating_geometry')
q=a[a.H.between(0,2000)].copy();hm=q.H.median();im=q.I.median();q['class']=np.select([(q.H<=hm)&(q.I<=im),(q.H>hm)&(q.I<=im),(q.H<=hm)&(q.I>im)],['low H / low I','high H / low I','low H / high I'],default='high H / high I');ct=q.groupby('class').agg(n=('I','size'),H=('H','median'),I=('I','median'),heatpump=('CI_TIPO_IMPIANTO_1',lambda x:(x=='Pompa di calore').sum()),known=('CI_TIPO_IMPIANTO_1',lambda x:(x.str.strip()!='').sum())).reset_index();ct.to_csv(out/'heating_classes.csv',index=False)
R['heating']=dict(n=len(q),median_H=hm,median_I=im,spearman=spearmanr(q.H,q.I).statistic,classes=ct.to_dict('records'),la_salle_H_proxy=[21752.93/137.49,7081.55/141.20,6844.15/138.72])
f,ax=plt.subplots(figsize=(7,4));lim=q.H.between(0,400)&q.I.between(0,600);h=ax.hexbin(q.H[lim],q.I[lim],gridsize=48,bins='log',mincnt=1);f.colorbar(h,ax=ax,label='Certificates per bin (log scale)');ax.axvline(hm,ls='--',c='0.3');ax.axhline(im,ls='--',c='0.3');ax.scatter(R['heating']['la_salle_H_proxy'],[252.4531,8.9282,8.6215],marker='D',edgecolor='k',label='La Salle (area proxy)',zorder=5);ax.set(xlabel='Useful heating (kWh/m²/year)',ylabel='Non-renewable primary (kWh/m²/year)',title=f'{lim.sum():,} of {len(q):,} within window');ax.legend();save(f,'thermal_primary')
f,ax=plt.subplots(figsize=(7,3.3));x=np.arange(4);ax.bar(x-.18,ct.H,.36,label='Useful heating');ax.bar(x+.18,ct.I,.36,label='Non-renewable primary');ax.set_xticks(x,ct['class'],rotation=15);ax.set_ylabel('kWh/m²/year');ax.legend();save(f,'heating_classes');dump();print('Milan done',R['milan_base'],flush=True)
extra=['mainheat_description','walls_description','roof_description','windows_description','current_energy_efficiency','floor_description','hotwater_description','mainheatcont_description','glazed_type'];fields=list(dict.fromkeys(old.FIELDS+extra));u=read('8f5*.zip',',',fields);v=old.prep(u);num(v,['current_energy_efficiency']);assert (v.local_authority=='E08000003').all();m,flow=old.pair(v);st=old.stats(m);z=m[m.r>1e-10];x=np.round(z.r.to_numpy(),10);d=np.round(z.d.to_numpy(),8)
def ties(a):
 c=np.unique(a,return_counts=True)[1].astype(np.int64);return int((c*(c-1)//2).sum())
n=len(x);N=n*(n-1)//2;tx=ties(x);ty=ties(d);c=np.unique(np.column_stack([x,d]),axis=0,return_counts=True)[1].astype(np.int64);tb=int((c*(c-1)//2).sum());D=round((N-tx-ty+tb-kendalltau(x,d).statistic*np.sqrt(float(N-tx)*float(N-ty)))/2);assert D==st['discordant'] and N-tx==st['eligible'];R['manchester_base']=dict(flow=flow,analysis=st,quadrants=old.quadrants(m),carbon=old.carbon(m),independent_kendall_count=D,raw=len(v),unique_certificates=v.certificate_number.nunique());dump();print('Manchester main done',st,flush=True)
# Select most recent adjacent pair 30-730 days apart within restricted report-code 2 interval BEFORE stability tests.
keys=['uprn','inspection_date'];desc=['property_type','built_form','main_fuel','mainheat_description','walls_description','roof_description','windows_description','floor_description','hotwater_description','mainheatcont_description','glazed_type'];a=v[v.uprn.str.fullmatch('[1-9][0-9]*')&(v.inspection_date<=v.lodgement_date)&v.total_floor_area.between(10,1000)&v.energy_consumption_current.between(1,2000)&v.property_type.isin(['House','Flat','Maisonette','Bungalow'])&(v.report_type=='2')&(v.inspection_date>=pd.Timestamp('2019-10-01'))&(v.lodgement_date<=pd.Timestamp('2025-06-14'))].copy();before=len(a)
for c in desc:a[c]=a[c].str.strip().str.lower().str.replace(r'\s+',' ',regex=True)
metrics=['total_floor_area','energy_consumption_current','current_energy_efficiency','co2_emissions_current','number_habitable_rooms'];conf=a.drop_duplicates(keys+desc+metrics);bad=conf.loc[conf.duplicated(keys,keep=False),keys].drop_duplicates();a=a.merge(bad.assign(bad=True),on=keys,how='left');a=a[a.bad.isna()].sort_values(keys+['lodgement_date','certificate_number']).drop_duplicates(keys,keep='last');unique=len(a);cols=keys+metrics+['uprn_source']+desc;b=a[cols];prev=b.groupby('uprn',sort=False)[cols[1:]].shift();p=pd.concat([prev.add_suffix('_0'),b.add_suffix('_1')],axis=1);p['gap']=(p.inspection_date_1-p.inspection_date_0).dt.days;p=p[p.gap.between(30,730)].drop_duplicates('uprn_1',keep='last').copy();p['g']=p.total_floor_area_1/p.total_floor_area_0-1;p['dI']=p.energy_consumption_current_1-p.energy_consumption_current_0;p['pctI']=100*p.dI/p.energy_consumption_current_0;p['dE']=p.total_floor_area_1*p.energy_consumption_current_1-p.total_floor_area_0*p.energy_consumption_current_0;p['dScore']=p.current_energy_efficiency_1-p.current_energy_efficiency_0;p['dCO2']=p.co2_emissions_current_1-p.co2_emissions_current_0
base=(p.property_type_0==p.property_type_1)&p.number_habitable_rooms_0.gt(0)&(p.number_habitable_rooms_0==p.number_habitable_rooms_1);stable=base.copy()
for c in desc[1:7]:stable &= p[c+'_0'].notna()&~p[c+'_0'].isin(['','no data!','unknown','not recorded','n/a','none'])&(p[c+'_0']==p[c+'_1'])
main=stable&p.g.abs().le(.02+1e-12);strict=main.copy()
for c in desc[7:]:strict &= p[c+'_0'].notna()&~p[c+'_0'].isin(['','no data!','unknown','not recorded','n/a'])&(p[c+'_0']==p[c+'_1'])
masks={'All adjacent pairs':np.ones(len(p),bool),'Type, rooms, area ≤2%':base&p.g.abs().le(.02+1e-12),'Main: stable descriptions':main,'Exact reported area':main&p.g.abs().le(1e-12),'Gap ≤365 days':main&p.gap.le(365),'Assessor UPRN both':main&(p.uprn_source_0=='Energy Assessor')&(p.uprn_source_1=='Energy Assessor'),'Extra stable descriptions':strict};rows=[]
for name,mask in masks.items():
 t=p[mask];rec=dict(spec=name,n=len(t),abs_pct_over10=100*(t.pctI.abs()>10).mean())
 for c in ['dI','pctI','dE','dScore','dCO2']:
  w=t[c].dropna();rec.update({c+'_n':len(w),c+'_median':w.median(),c+'_median_abs':w.abs().median(),c+'_q05':w.quantile(.05),c+'_q95':w.quantile(.95)})
 rows.append(rec)
stab=pd.DataFrame(rows);stab.to_csv(out/'repeatability.csv',index=False);t=p[main];R['repeatability']=dict(date_eligible=before,conflicting_groups=len(bad),unique_dates=unique,adjacent_pairs=len(p),n=len(t),median_gap=t.gap.median(),rows=rows);dump()
f,ax=plt.subplots(figsize=(7,4));avg=(t.energy_consumption_current_0+t.energy_consumption_current_1)/2;ax.scatter(avg,t.dI,s=8,alpha=.3);ax.axhline(0,c='0.3',ls='--');ax.axhline(t.dI.median(),c='0.1');ax.set(xlabel='Mean intensity (kWh/m²/year)',ylabel='Later minus earlier intensity (kWh/m²/year)',title=f'Near-stable reported characteristics (n={len(t):,})');save(f,'agreement')
f,ax=plt.subplots(figsize=(7,4));ax.barh(np.arange(len(stab)),stab.abs_pct_over10);ax.set_yticks(np.arange(len(stab)),[f'{s} (n={n:,})' for s,n in zip(stab.spec,stab.n)]);ax.invert_yaxis();ax.set_xlabel('Absolute intensity change >10% (%)');save(f,'repeatability_sensitivity');print('Repeatability done',len(t),flush=True)
R['bootstrap']={'B':1000,'seed':20261210,'intervals':old.boot_ind(m,B=1000)};dump();print('bootstrap done',R['bootstrap'],flush=True)

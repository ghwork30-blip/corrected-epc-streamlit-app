"""Supplementary certificate-class descriptors and workbook-based Italian comparison."""
from pathlib import Path
import sys,json,zipfile
import pandas as pd,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
out=Path(__file__).parent;root=Path(sys.argv[1]);sys.path.insert(0,str(out.parent/'NEFA_external'));from verify_epc import read_source_rows_xlsx
names=['before-intervension.xlsx','after1st-intervension.xlsx','afetr2nd-intervension.xlsx'];ls=[]
for n in names:
 v=read_source_rows_xlsx(root/n);ls.append({'file':n,'area_D5':v[4][3],'heating_intensity_D42':v[41][3],'nren_D39':v[38][3],'heat_loss_surface_D11':v[10][3],'net_volume_D8':v[7][3],'gross_volume_D9':v[8][3],'gross_volume_D9_label':v[8][1],'reported_form_ratio_D13':v[12][3],'reconstructed_form_ratio_D11_D9':v[10][3]/v[8][3]})
# CENED official schema identifiers; source-specific CO2 values are not compared to La Salle service-level emissions.
fields=['RESIDENZIALE','NON_RESIDENZIALE','COMUNE','SUPERF_UTILE_RISCALDATA','EP_H_ND','EP_GL_NREN','EP_GL_REN','EMISSIONI_CO2','CI_TIPO_IMPIANTO_1','CI_VETTORE_ENERGETICO_1']
z=next(root.glob('ds623*.zip'));d=pd.read_csv(z,sep=';',usecols=fields,dtype=str,keep_default_na=False)
for c in fields[3:8]:d[c]=pd.to_numeric(d[c],errors='coerce')
d=d[(d.RESIDENZIALE.str.lower()=='true')&(d.NON_RESIDENZIALE.str.lower()=='false')&(d.COMUNE=='MILANO')&d.SUPERF_UTILE_RISCALDATA.between(10,1000)&d.EP_GL_NREN.between(1,2000)&d.EP_H_ND.between(0,2000)].copy();hm=d.EP_H_ND.median();im=d.EP_GL_NREN.median();d['class']=np.select([(d.EP_H_ND<=hm)&(d.EP_GL_NREN<=im),(d.EP_H_ND>hm)&(d.EP_GL_NREN<=im),(d.EP_H_ND<=hm)&(d.EP_GL_NREN>im)],['low H / low I','high H / low I','low H / high I'],default='high H / high I');rows=[]
for name,t in d.groupby('class'):
 r={'class':name,'n':len(t)}
 for c,upper in [('EP_GL_REN',2000),('EMISSIONI_CO2',1000)]:
  v=t[c][t[c].between(0,upper)];r[c+'_n']=len(v);r[c+'_median']=float(v.median())
 rows.append(r)
pd.DataFrame(rows).to_csv(out/'heating_additional_descriptors.csv',index=False);(out/'thermal_detail.json').write_text(json.dumps({'milan':rows,'case_study':ls,'n':len(d),'medians':[hm,im]},indent=2));print(rows,ls,flush=True)
# directly exported intensity values rather than dividing rounded annual values by area
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42});f,ax=plt.subplots(figsize=(7,3.8));labels=['La Salle S0','La Salle S1','La Salle S2','Milan median'];hv=[x['heating_intensity_D42'] for x in ls]+[hm];iv=[x['nren_D39'] for x in ls]+[im];x=np.arange(4);w=.36;ax.bar(x-w/2,hv,w,label='Useful heating');ax.bar(x+w/2,iv,w,label='Non-renewable primary');ax.set_xticks(x,labels);ax.set_ylabel('kWh/m²/year');ax.legend();f.tight_layout();figs=out.parent.parent/'Figures'/'NEFA_focused';f.savefig(figs/'heating_benchmark.pdf',bbox_inches='tight');f.savefig(figs/'heating_benchmark.png',dpi=240,bbox_inches='tight')

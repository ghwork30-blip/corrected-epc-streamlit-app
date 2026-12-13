"""NEFA V2: thesis companion; deploy using streamlit run app.py."""
import io
from pathlib import Path
import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from nefa.calculations import (comparison,reference_area,compactness,annual_from_intensity,
                               pct_reduction,carbon_from_carriers,sensitivity)
from nefa.data_loader import ROOT,DATA,ASSETS,case_rows,load_json,export_json

st.set_page_config(page_title='NEFA | Building energy assessment',page_icon='🏠',layout='wide')
PAGES=['Overview','La Salle Case Study','Architectural Geometry','EPC Interpretation and NEFA','Milan Residential Benchmarking','Manchester EPC Assessment Consistency','Energy and Operational Carbon','Sensitivity Analysis','Data and Downloads','Scientific Methodology and References']
METRICS={'heating':('Useful space heating','kWh/year','kWh/m²/year'), 'primary':('Total primary energy (heating + DHW)','kWh/year','kWh/m²/year'), 'annual_nren':('Reconstructed non-renewable primary energy','kWh/year','kWh/m²/year'), 'carbon':('Calculated service CO₂','kgCO₂/year','kgCO₂/m²/year')}
DISCLAIMER='Academic interpretation tool, not an official EPC/APE calculation or regulatory compliance check. It does not replace accredited assessors, TerMus or certified simulation, or measured operational monitoring.'
COLORS=['#315D80','#147F83','#A26C38']
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':120,'pdf.fonttype':42})

@st.cache_data
def load_case():return case_rows()
@st.cache_data
def load_research():return load_json('results.json')

def fmt(v,unit='',digits=2):return 'N/A' if v is None or pd.isna(v) else f'{v:,.{digits}f} {unit}'.strip()

def table(df):st.dataframe(df,use_container_width=True,hide_index=True)

def downloads(df,name,metadata=None):
    a,b=st.columns(2)
    a.download_button('Download CSV',df.to_csv(index=False).encode('utf-8'),file_name=name+'.csv',mime='text/csv',key=name+'_csv')
    payload={'dataset':'NEFA V2.0 / December 2026 thesis snapshot','metadata':metadata or {},'records':__import__('json').loads(df.to_json(orient='records'))}
    b.download_button('Download JSON',export_json(payload),file_name=name+'.json',mime='application/json',key=name+'_json')

def figure(fig,name):
    fig.tight_layout(); st.pyplot(fig,use_container_width=True)
    a,b=st.columns(2)
    for col,ext,mime in [(a,'png','image/png'),(b,'pdf','application/pdf')]:
        buf=io.BytesIO();fig.savefig(buf,format=ext,dpi=240,bbox_inches='tight');col.download_button(f'Download {ext.upper()}',buf.getvalue(),name+'.'+ext,mime,key=name+'_'+ext)
    plt.close(fig)

def asset(name,caption):
    png=ASSETS/(name+'.png');pdf=ASSETS/(name+'.pdf')
    if not png.exists():st.info('Source figure unavailable.');return
    st.image(str(png),caption=caption,use_container_width=True)
    a,b=st.columns(2)
    a.download_button('PNG figure',png.read_bytes(),png.name,'image/png',key=name+'_assetpng')
    if pdf.exists():b.download_button('Vector PDF',pdf.read_bytes(),pdf.name,'application/pdf',key=name+'_assetpdf')

def bar(values,labels,ylabel,name):
    fig,ax=plt.subplots(figsize=(7,3.3));bars=ax.bar(labels,values,color=[COLORS[i%3] for i in range(len(values))]);ax.set_ylabel(ylabel);ax.bar_label(bars,fmt='%.2f',padding=3,fontsize=9);ax.margins(y=.18);figure(fig,name)

def metrics(items):
    # Two columns keep long quantities legible on narrower screens.
    for start in range(0,len(items),2):
        for col,(label,value) in zip(st.columns(2),items[start:start+2]):col.metric(label,value)

def case_frame(rows,keys):
    return pd.DataFrame([{'Scenario':r['scenario'],'Configuration':r['name'],**{title:r[key] for key,title in keys.items()}} for r in rows])

def scenario_pair(key):
    choices={r['scenario']+' · '+r['name']:r for r in CASE}
    mode=st.radio('Assessment mode',['La Salle scenarios','Custom building'],horizontal=True,key=key+'_mode')
    if mode=='La Salle scenarios':
        a,b=st.columns(2);x=a.selectbox('Initial configuration',list(choices),index=0,key=key+'_initial');y=b.selectbox('Comparison configuration',list(choices),index=1,key=key+'_final');return choices[x],choices[y],{'project':'La Salle, Italy','initial':x,'final':y,'area_basis':'AreaN proxy; signed APE denominator not confirmed','source':'Original TerMus exports; S1 and S2 are alternatives'}
    st.caption('Custom entries are user assumptions. Zero is a valid quantity; absent values remain missing. Enter only comparable assessment boundaries.')
    name=st.text_input('Project name','Custom building',key=key+'_name');location=st.text_input('Location','',key=key+'_loc')
    rows=[]
    for col,side in zip(st.columns(2),['Initial','Final']):
        with col:
            st.subheader(side);a=st.number_input('Reference floor area (m²)',min_value=.01,value=100. if side=='Initial' else 120.,key=key+side+'area')
            row={'scenario':side,'name':side,'area':a}
            for k,(label,unit,_) in METRICS.items():
                if k=='annual_nren':continue
                include=st.checkbox('Enter '+label,value=(k=='heating'),key=key+side+k+'enable')
                row[k]=st.number_input(f'{label} ({unit})',min_value=0.,value=10000. if k=='heating' else 0.,key=key+side+k) if include else None
            include=st.checkbox('Enter reported EPgl,nren',value=False,key=key+side+'epenable');row['epgl']=st.number_input('Reported EPgl,nren (kWh/m²/year)',min_value=0.,value=100.,key=key+side+'ep') if include else None
            row['annual_nren']=annual_from_intensity(row['epgl'],a) if row['epgl'] is not None else None
            rows.append(row)
    return *rows,{'project':name,'location':location,'area_basis':'User supplied','source':'User-defined assumptions'}

def ref_input(a,b,key):
    method=st.selectbox('Fixed reference area',['Initial','Final','Average','Custom'],key=key+'_method');custom=st.number_input('Custom reference area (m²)',min_value=.01,value=a,key=key+'_custom') if method=='Custom' else None
    return reference_area(a,b,method,custom)

def comparison_table(a,b,ref):
    rec=[]
    for k,(label,unit,intunit) in METRICS.items():
        if a.get(k) is None and b.get(k) is None:continue
        rec.append({'Indicator':label,'Annual unit':unit,'Intensity unit':intunit,**comparison(a.get(k),b.get(k),a['area'],b['area'],ref)})
    return pd.DataFrame(rec)

def overview():
    st.title('Geometry-aware building energy assessment')
    st.markdown('**NEFA — Normalized Energy and Floor-Area Framework**  \nVersion 2.0 · Thesis companion · December 2026')
    st.write('Compare calculated annual quantities with area-normalized indicators, interpret architectural geometry, and examine residential EPC evidence without treating certification as measured operation.')
    metrics([('La Salle configurations','3'),('Milan source certificates',f"{R['milan_base']['raw']:,}"),('Milan screened residential certificates',f"{R['milan_base']['screened']:,}"),('Manchester source certificates',f"{R['manchester_base']['raw']:,}"),('Manchester matched properties',f"{R['manchester_base']['flow']['matched']:,}"),('Short-interval stability-screened pairs',f"{R['repeatability']['n']:,}")])
    st.subheader('From building physics to assessment interpretation')
    st.markdown('**La Salle** — the primary engineering case: envelope, heat pump, photovoltaics and two alternative retrofits.\n\n**Milan** — separate Italian certificate context for useful heating, geometry and non-renewable primary energy.\n\n**Manchester** — repeated administrative assessments and conditional disagreement between intensity and annual energy.')
    st.info('The external pages display precomputed full-dataset aggregates. The custom calculator and sensitivity page calculate live from your inputs. No record-level addresses are shipped.')
    st.markdown('Developed for the research of **Ghazaleh Ghanbari**, University of Genova · DICCA · MSc Engineering for Building Retrofitting. Not an official university software product.')

def lasalle():
    st.title('La Salle | Retrofit alternatives')
    st.caption('Source: three original TerMus XLSX exports. S1 and S2 are alternative scenarios, not successive interventions. APE class labels are thesis-reported.')
    choice=st.radio('Scenario view',['All three','S0 vs S1','S0 vs S2','S1 vs S2'],horizontal=True)
    idx={'All three':[0,1,2],'S0 vs S1':[0,1],'S0 vs S2':[0,2],'S1 vs S2':[1,2]}[choice];rows=[CASE[i] for i in idx]
    keys={'area':'Net area (m²)','net_volume':'Net volume (m³)','gross_volume':'Gross volume (m³)','surface':'Heat-loss surface (m²)','sv':'S/V (1/m)','heating':'Useful heating (kWh/year)','heating_index':'Exported useful heating intensity (kWh/m²/year)','primary':'Total primary H+DHW (kWh/year)','epgl':'Reported EPgl,nren (kWh/m²/year)','annual_nren':'Reconstructed nren (kWh/year)','carbon':'Service CO₂ (kg/year)','carbon_intensity':'Service CO₂ intensity (kg/m²/year)','grid_import':'Grid imports (kWh/year)','energy_class':'Reported class','source':'Workbook'}
    df=case_frame(rows,keys);table(df);downloads(df,'la_salle_scenarios',{'area_basis':'AreaN proxy','carbon':'Heating and DHW service intensities × AreaN','energy_class':'Thesis labels'})
    labels=[r['scenario'] for r in rows];k=st.selectbox('Chart quantity',list(METRICS),format_func=lambda x:METRICS[x][0]);bar([r[k] for r in rows],labels,METRICS[k][1],'lasalle_energy')
    st.subheader('Pairwise calculated reductions (%)')
    pairs=[(rows[0],r) for r in rows[1:]];table(pd.DataFrame([{'Comparison':a['scenario']+' → '+b['scenario'],**{METRICS[k][0]:pct_reduction(a[k],b[k]) for k in METRICS},'Reported EPC intensity':pct_reduction(a['epgl'],b['epgl'])} for a,b in pairs]))
    st.caption('Net floor area is used as a proxy for the signed EPC denominator. Exported useful heating intensity and annual/area may differ slightly owing to rounding.')

def geometry():
    st.title('Architectural geometry')
    df=case_frame(CASE,{'area':'Net floor area (m²)','net_volume':'Net volume (m³)','gross_volume':'Gross volume (m³)','surface':'Heat-loss surface (m²)','sv':'Reconstructed S/V (1/m)','reported_sv':'Exported S/V (1/m)'})
    table(df);downloads(df,'geometry_case');bar([r['sv'] for r in CASE],[r['scenario'] for r in CASE],'Surface / gross volume (1/m)','case_compactness')
    st.subheader('Custom geometry comparison')
    rows=[]
    for col,side in zip(st.columns(2),['Initial','Final']):
        with col:
            st.write(side);r={'State':side}
            for k,label,default in [('area','Net floor area (m²)',137.49),('net','Net volume (m³)',304.4),('gross','Gross volume (m³)',528.62),('surface','Heat-loss surface (m²)',303.07)]:r[k]=st.number_input(label,min_value=.01,value=default*(1 if side=='Initial' else 1.1),key='geo'+side+k)
            r['S/V (1/m)']=compactness(r['surface'],r['gross']);rows.append(r)
    custom_df=pd.DataFrame(rows).rename(columns={'area':'Net area (m²)','net':'Net volume (m³)','gross':'Gross volume (m³)','surface':'Heat-loss surface (m²)'});table(custom_df);downloads(custom_df,'custom_geometry',{'source':'User inputs'});metrics([('Floor area change',fmt(100*(rows[1]['area']/rows[0]['area']-1),'%')),('Gross volume change',fmt(100*(rows[1]['gross']/rows[0]['gross']-1),'%')),('Net volume change',fmt(100*(rows[1]['net']/rows[0]['net']-1),'%'))])
    q=R['geometry']['quantiles']['C'];st.write(f'Milan reference S/V quartiles: {q[0]:.3f}, {q[1]:.3f}, {q[2]:.3f} m⁻¹ (screened certificates, not unique buildings).')
    st.caption('Climate, insulation, ventilation and thermal bridges also affect heating; contextual comparison does not imply causation or matched climate.')
    asset('compactness','Milan distribution, precomputed from the screened cohort.')

def epc():
    st.title('EPC interpretation | NEFA calculator');a,b,meta=scenario_pair('epc');ref=ref_input(a['area'],b['area'],'epc')
    df=comparison_table(a,b,ref);st.caption(f'Fixed reference area: {ref:.2f} m². A positive reduction means a decrease; a positive area change means expansion. N/A means undefined or missing.')
    if df.empty:st.info('Enter at least one annual or reported EPC quantity.');return
    metrics([('Area change',fmt(df.iloc[0]['area_change_pct'],'%')),('Denominator-only area effect',fmt(df.iloc[0]['area_only_effect_pct'],'%'))])
    tabs=st.tabs(['Annual quantities','Normalized and fixed area','Interpretation','Charts and downloads'])
    with tabs[0]:table(df[['Indicator','Annual unit','annual_initial','annual_final','annual_difference','absolute_reduction_pct']]);st.write(f"Reported EPgl,nren (separate): {fmt(a.get('epgl'))} → {fmt(b.get('epgl'))} kWh/m²/year")
    with tabs[1]:table(df[['Indicator','Intensity unit','intensity_initial','intensity_final','fixed_initial','fixed_final','denominator_only_intensity','intensity_reduction_pct','fixed_reduction_pct']]);st.info('Fixed-reference indicators are supplementary; they do not amend official EPC/APE values.')
    with tabs[2]:
        table(df[['Indicator','absolute_reduction_pct','intensity_reduction_pct','area_only_effect_pct','intensity_minus_absolute_pp','classification']]);st.latex(r'S=r-g+rg');st.caption('Intensity minus annual reduction is a percentage-point difference, not a measured error or independent physical savings contribution.')
        for row in df.to_dict('records'):st.write('**'+row['Indicator']+':** '+row['classification'])
        st.write('Suggested thesis wording: The comparison uses calculated annual quantities and area-normalized indicators. A common reference area isolates the mathematical normalization effect; it does not replace certification or validate measured savings.')
    with tabs[3]:
        metric=st.selectbox('Quantity to visualize',list(df.Indicator),key='epc_chart_quantity');z=df[df.Indicator==metric].iloc[0]
        if pd.notna(z.annual_initial) and pd.notna(z.annual_final):
            bar([z.annual_initial,z.annual_final],['Initial','Final'],z['Annual unit'],'nefa_annual')
            fig2,ax2=plt.subplots(figsize=(7,3.3));xx=np.arange(2)
            ax2.bar(xx-.18,[z.intensity_initial,z.intensity_final],.36,label='Area-normalized',color=COLORS[0]);ax2.bar(xx+.18,[z.fixed_initial,z.fixed_final],.36,label='Fixed reference',color=COLORS[1]);ax2.set_xticks(xx,['Initial','Final']);ax2.set_ylabel(z['Intensity unit']);ax2.legend();figure(fig2,'nefa_intensities')
        fig,ax=plt.subplots(figsize=(8,4));x=np.arange(len(df));
        for i,(k,label) in enumerate([('absolute_reduction_pct','Annual'),('intensity_reduction_pct','Intensity'),('fixed_reduction_pct','Fixed area')]):
            ax.bar(x+(i-1)*.25,pd.to_numeric(df[k],errors='coerce'),.25,label=label,color=COLORS[i])
        ax.set_xticks(x,[f'M{i+1}' for i in range(len(df))]);ax.set_ylabel('Reduction (%)');ax.axhline(0,c='0.4',lw=.8);ax.legend();figure(fig,'nefa_reductions');st.caption(' · '.join(f'M{i+1}: {name}' for i,name in enumerate(df.Indicator)));downloads(df,'nefa_comparison',{**meta,'initial_area_m2':a['area'],'final_area_m2':b['area'],'reference_area_m2':ref})

def milan():
    st.title('Milan | Residential certificate benchmarking');m=R['milan_base'];g=R['geometry'];h=R['heating']
    st.caption('Precomputed DS623 CENED+2 analysis. Certificate records, not unique dwellings. No stable property identifier was established.')
    metrics([('Source certificates',f"{m['raw']:,}"),('Exclusively residential Milano',f"{m['residential']:,}"),('Numerically screened',f"{m['screened']:,}"),('Median heated area',fmt(m['median_area'],'m²')),('Median EPgl,nren',fmt(m['median_I'],'kWh/m²/year')),('Median reconstructed annual nren',fmt(m['median_annual'],'kWh/year'))])
    st.write('Screen: Milano, exclusively residential, heated area 10–1,000 m², non-renewable intensity 1–2,000 kWh/m²/year. Geometry analysis adds positive volume, surface, heating, plausible ratios and reported S/V agreement.')
    t1,t2,t3=st.tabs(['Compactness','Thermal vs primary','La Salle context'])
    with t1:
        metrics([('Geometry cohort',f"{g['n']:,}"),('Spearman association',fmt(g['spearman'],digits=3)),('Median S/V',fmt(g['quantiles']['C'][1],'m⁻¹',3)),('Descriptive adjusted model R²',fmt(g['r2'],digits=3))]);asset('heating_geometry','Screened geometry/heating density and cohort quintile medians. Association, not causation.')
        d=pd.read_csv(DATA/'geometry_bins.csv');table(d);downloads(d,'milan_geometry_bins',{'C':'1/m','H,q25,q75':'kWh/m²/year'})
        with st.expander('Adjusted descriptive model'):st.write('Outcome log(1 + useful heating intensity); predictors log S/V, log area, construction-period and unit/whole-building indicators. No causal inference.');table(pd.DataFrame(list(g['coefficients'].items()),columns=['Term','Coefficient']))
    with t2:
        metrics([('Useful heating median',fmt(h['median_H'],'kWh/m²/year')),('Non-renewable primary median',fmt(h['median_I'],'kWh/m²/year'))]);d=pd.DataFrame(h['classes']);d['share_pct']=100*d.n/h['n'];d['heatpump_share_known_pct']=100*d.heatpump/d.known;table(d);downloads(d,'milan_thermal_classes',{'H,I':'kWh/m²/year','thresholds':'Full screened medians; descriptive not regulatory','heatpump':'First listed system only'})
        asset('thermal_primary','Milan joint density and La Salle area-product proxies. The figure window is stated in its title.');asset('heating_classes','Medians by four descriptive categories.')
        st.caption('Heating-system entries concern the first listed generator, not every system. Renewable and CO₂-equivalent indicators are certificate calculations.')
        d2=pd.read_csv(DATA/'heating_additional_descriptors.csv');table(d2);downloads(d2,'milan_thermal_descriptors')
    with t3:
        asset('heating_benchmark','Directly exported La Salle heating and non-renewable primary indices versus separate Milan medians.');st.write('La Salle scenarios are not a climate-matched Milan sample. No percentile ranking is inferred from medians alone.')

def manchester():
    st.title('Manchester | Repeated EPC assessment consistency');b=R['manchester_base'];a=b['analysis'];t=R['repeatability']
    st.caption('Precomputed domestic EPC research. Reported UK primary energy is not Italian non-renewable primary energy; annual quantities are reconstructed, not measured.')
    metrics([('Source certificates',f"{b['raw']:,}"),('Matched properties',f"{a['n']:,}"),('Intensity improvers',f"{a['improvers']:,}"),('Annual increase among improvers',fmt(a['increase_pct'],'%')),('Strict pairwise reversal rate',fmt(a['rate'],'%'))])
    st.subheader('Matching and disagreement');table(pd.DataFrame(list(b['flow'].items()),columns=['Screening measure','Count']));st.write('Earliest/latest eligible unique-date assessments per UPRN; at least 365 days apart, same property type and report code. Conflicting same-date groups excluded.');d=pd.DataFrame(list(b['quadrants'].items()),columns=['Direction','Properties']);table(d);downloads(d,'manchester_quadrants');asset('quadrants','Reported intensity and reconstructed annual energy disagreements.')
    st.subheader('Short-interval consistency');metrics([('Most recent eligible adjacent pairs',f"{t['adjacent_pairs']:,}"),('Main stability-screened pairs',f"{t['n']:,}"),('Median interval',fmt(t['median_gap'],'days',0)),('Median absolute intensity change',fmt(t['rows'][2]['pctI_median_abs'],'%')),('Changes above 10% (absolute)',fmt(t['rows'][2]['abs_pct_over10'],'%'))]);st.write('Report code 2 proxy, 2019-10-01 to 2025-06-14; 30–730 day gaps. Main screen: same property type, rooms, built form, fuel, heating, walls, roof, glazing descriptions and area within ±2%. Descriptions do not establish physical stability or unchanged calculation version.')
    asset('agreement','Mean-intensity versus later-minus-earlier difference; main screened cohort. Not an estimate of pure assessor error.');asset('repeatability_sensitivity','Sensitivity to alternative comparability screens.')
    d=pd.DataFrame(t['rows']);table(d[['spec','n','pctI_median_abs','abs_pct_over10','dScore_median_abs','dCO2_median_abs']]);downloads(d,'manchester_consistency',{'pctI':'percent','dI':'kWh/m²/year','dE':'kWh/year','dScore':'points','dCO2':'tonnes/year'})
    with st.expander('Ranking and conditional equal-slot selection'):
        st.write(f"Strict reversals: {a['discordant']:,} / {a['eligible']:,} unequal-intensity comparisons. At k={a['k']:,}, conditional energy decision loss is {a['loss_min']:.2f}–{a['loss_max']:.2f}%. Not a monetary-budget optimization.");c=b['carbon'];st.write(f"Conditional carbon loss relative to carbon-priority selection: {100*(1-c['intensity_priority']/c['carbon_opt']):.2f}%.");table(pd.read_csv(DATA/'recomputed_minimax.csv'));asset('selection','Conditional equal-slot portfolio comparison.')

def carbon():
    st.title('Energy and operational carbon');a,b,meta=scenario_pair('carbon');ref=ref_input(a['area'],b['area'],'carbon');df=comparison_table(a,b,ref)
    if not df.empty:table(df[['Indicator','Annual unit','annual_initial','annual_final','Intensity unit','intensity_initial','intensity_final','fixed_initial','fixed_final','absolute_reduction_pct']]);downloads(df,'energy_carbon_comparison',{**meta,'reference_area_m2':ref})
    st.caption('La Salle carbon is calculated heating and domestic hot water service CO₂, reconstructed using the net area proxy. Not a whole-life or embodied-carbon inventory.')
    st.subheader('Optional carrier-specific calculation');st.caption('Enter delivered annual energy and matching emission factors. Illustrative user assumptions; no official or forecast factors are supplied.')
    rows=[]
    for col,carrier in zip(st.columns(2),['Gas','Electricity']):
        with col:
            st.write(carrier);e=st.number_input('Delivered energy (kWh/year)',min_value=0.,value=0.,key='carrier'+carrier+'e');f=st.number_input('Emission factor (kgCO₂/kWh)',min_value=0.,value=0.,format='%.4f',key='carrier'+carrier+'f');rows.append((e,f))
    st.metric('Conditional annual carbon',fmt(carbon_from_carriers(rows),'kgCO₂/year'));downloads(pd.DataFrame([{'Carrier':c,'Delivered kWh/year':e,'kgCO₂/kWh':f,'kgCO₂/year':e*f} for c,(e,f) in zip(['Gas','Electricity'],rows)]),'custom_carrier_carbon',{'source':'User inputs; not measured'})

def sensitivity_page():
    st.title('Sensitivity | Geometry and normalization');st.caption('Deterministic mathematical scenarios, not predicted real renovations.');c1,c2=st.columns(2);a0=c1.number_input('Initial area (m²)',min_value=.01,value=100.);a1=c2.number_input('Final area (m²)',min_value=.01,value=150.);e0=c1.number_input('Initial annual energy (kWh/year)',min_value=.01,value=20000.);mode=st.radio('Specify improvement as',['Intensity reduction','Annual energy reduction'],horizontal=True);ref=ref_input(a0,a1,'sens')
    if mode=='Intensity reduction':
        r=st.slider('Assumed intensity reduction (%)',-100.,100.,20.,1.);res=sensitivity(a0,a1,e0,r,ref)
    else:
        sr=st.slider('Assumed annual energy reduction (%)',-100.,100.,20.,1.);res=comparison(e0,e0*(1-sr/100),a0,a1,ref);r=res['intensity_reduction_pct']
    metrics([('Annual energy reduction',fmt(res['absolute_reduction_pct'],'%')),('Final annual energy',fmt(res['annual_final'],'kWh/year')),('Break-even intensity reduction',fmt(res['threshold_pct'],'%')),('Fixed-area reduction',fmt(res['fixed_reduction_pct'],'%'))]);st.write('**'+res['classification']+'**');st.latex(r'r_{\mathrm{break\text{-}even}}=g/(1+g)')
    g=np.linspace(-.75,2,111);rr=np.linspace(-1,1,101);G,Q=np.meshgrid(g,rr);S=100*(Q-G+Q*G);fig,ax=plt.subplots(figsize=(7,4.4));im=ax.pcolormesh(100*G,100*Q,S,cmap='RdBu',shading='auto',vmin=-100,vmax=100);ax.plot(100*g,100*g/(1+g),color='black',label='Annual break-even');gg=100*(a1/a0-1)
    if -75<=gg<=200 and -100<=r<=100:ax.scatter(gg,r,c='gold',edgecolors='black',label='Your scenario')
    else:st.info('Your selected area/intensity change is outside the chart window; exact results remain above.')
    ax.set(xlabel='Area change (%)',ylabel='Intensity reduction (%)',ylim=(-100,100));fig.colorbar(im,ax=ax,label='Annual reduction (%)');ax.legend(loc='lower right');figure(fig,'normalization_heatmap')
    rows=[{'assumed_intensity_reduction_pct':float(x),**sensitivity(a0,a1,e0,float(x),ref)} for x in np.linspace(-100,100,21)];d=pd.DataFrame(rows);table(d[['assumed_intensity_reduction_pct','annual_final','absolute_reduction_pct','classification']]);downloads(d,'sensitivity_grid',{'initial_area_m2':a0,'final_area_m2':a1,'initial_energy_kWh':e0,'reference_area_m2':ref,'selected_scenario':res})

def data_page():
    st.title('Data and downloads');st.caption('Aggregate-only research package. No raw address or UPRN files are included.')
    names=['la_salle_verified.csv','case_source_verification.json','results.json','geometry_bins.csv','heating_classes.csv','heating_additional_descriptors.csv','repeatability.csv','recomputed_sensitivity.csv','recomputed_area_bands.csv','recomputed_minimax.csv','verification_matrix.csv','data_dictionary.csv','empirical_rerun_checks.json','provenance.json']
    for name in names:
        p=DATA/name
        if p.exists():st.download_button(name,p.read_bytes(),name,'application/json' if name.endswith('.json') else 'text/csv',key='data_'+name)
    st.subheader('Original sources');st.markdown('[Milan DS623](https://dati.comune.milano.it/dataset/bad3edcf-18ca-49af-9396-1422f70d3f68) · [England and Wales EPC data](https://get-energy-performance-data.communities.gov.uk/)');st.json(load_json('provenance.json'))

def methodology():
    st.title('Scientific methodology and references');st.write('NEFA is a complementary interpretation framework. The application separates annual quantities, area intensities and common-reference indicators.')
    for x in [r'I_0=E_0/A_0,\quad I_1=E_1/A_1',r'S=1-E_1/E_0,\quad r=1-I_1/I_0,\quad g=A_1/A_0-1',r'S=r-g+rg,\quad D=1-A_0/A_1',r'I_{\rm ref}=E/A_{\rm ref},\quad C=S_{\rm env}/V_{\rm gross}']:st.latex(x)
    st.write('Percentage reductions are undefined at a zero baseline. Area must be strictly positive. Fixed-area reduction equals annual reduction for positive comparable baselines. Zero annual energy is allowed; negative energy is outside this calculator’s demand boundary.')
    st.markdown((ROOT/'docs/METHODOLOGY.md').read_text());st.download_button('Bibliography (BibTeX)',(ROOT/'docs/references.bib').read_bytes(),'references.bib','text/plain');st.markdown('**Thesis:** Assessing Deep Energy Retrofit Performance in Residential Buildings: Energy, CO₂ Emissions, and Geometry-Aware Evaluation of EPC Indicators. *A Case Study in La Salle, Italy, under the Superbonus 110% Scheme, with Complementary Empirical Analysis of Residential EPC Datasets*.')

st.sidebar.title('NEFA / 2.0');st.sidebar.caption('Normalized Energy and Floor-Area Framework');page=st.sidebar.radio('Research modules',PAGES);st.sidebar.markdown('**Ghazaleh Ghanbari**  \nUniversity of Genova · DICCA');st.sidebar.caption('Academic research tool · not certification software')
st.warning(DISCLAIMER)
try:CASE=load_case();R=load_research()
except (OSError,ValueError,KeyError) as exc:st.error(f'Research data could not be loaded: {exc}');st.stop()
HANDLERS=dict(zip(PAGES,[overview,lasalle,geometry,epc,milan,manchester,carbon,sensitivity_page,data_page,methodology]));HANDLERS[page]()
st.divider();st.caption('NEFA v2.0 · Calculated and reported assessment data · No claim of measured energy savings or official certification.')

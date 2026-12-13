"""NEFA 3.0 — accessible, thesis-aligned building performance interpretation.
Run: streamlit run app.py
The user interface calculates custom comparisons live. Research views use frozen aggregates.
"""
from pathlib import Path
import io, json, zipfile
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from nefa.calculations import (comparison,reference_area,compactness,annual_from_intensity,
    pct_reduction,carbon_from_carriers,sensitivity,carbon_projection,interpret_result)
from nefa.data_loader import ROOT,DATA,case_rows,load_json,export_json

st.set_page_config(page_title='NEFA | Building performance',page_icon='🏠',layout='wide',initial_sidebar_state='expanded')
NAV=['Home','Building calculator','La Salle retrofit','Research evidence','Methods & downloads']
TEAL='#167C73'; NAVY='#193743'; SLATE='#698598'; GOLD='#B48142'
METRICS={
 'Non-renewable primary energy (EPC)':('annual_nren','epgl','kWh/year','kWh/m²/year','annual non-renewable primary energy'),
 'Useful space heating':('heating','heating_index','kWh/year','kWh/m²/year','annual useful heating'),
 'Total primary energy (heating + DHW)':('primary','primary_index','kWh/year','kWh/m²/year','annual total primary energy'),
 'Operational carbon (heating + DHW)':('carbon','carbon_intensity','kg CO₂/year','kg CO₂/m²/year','annual modelled carbon')}
DISCLAIMER='Academic interpretation tool · not an official EPC, energy simulation or measured-performance assessment.'

st.markdown('''<style>
.block-container {max-width: 1280px; padding-top: 2rem; padding-bottom: 3rem;}
[data-testid="stSidebar"] {border-right: 1px solid #DCE7E5;}
[data-testid="stMetric"] {border:1px solid #DCE7E5; border-radius:12px; padding:16px; background:#fff;}
[data-testid="stMetricLabel"] {white-space:normal;}
[data-testid="stMetricValue"] {font-size:clamp(1.35rem, 2.8vw, 2rem);}
[data-testid="stVerticalBlockBorderWrapper"] {border-radius:14px;}
.stButton button {min-height:44px; border-radius:8px;}
.stDownloadButton button {min-height:42px;}
.nefa-hero {background:#193743;color:#fff;padding:clamp(22px,4vw,48px);border-radius:18px;margin:0 0 1.4rem;}
.nefa-hero h1 {font-size:clamp(1.9rem,4vw,3rem);line-height:1.13;color:#fff;letter-spacing:-.035em;margin:.6rem 0 1rem;}
.nefa-hero p {color:#D8E6E7;font-size:1.03rem;line-height:1.6;max-width:760px;margin:0;}
.nefa-kicker {font-size:.77rem;letter-spacing:.13em;font-weight:700;color:#9DDBCD;}
</style>''',unsafe_allow_html=True)

@st.cache_data
def load_snapshot():
    return case_rows(),load_json('results.json'),load_json('case_source_verification.json')
try:
    CASE,R,SOURCE=load_snapshot()
except (OSError,ValueError,KeyError) as exc:
    st.error(f'Could not load the packaged research data: {exc}');st.stop()
C={r['scenario']:r for r in CASE}

def number(v,d=2):return 'Not defined' if v is None or pd.isna(v) else f'{v:,.{d}f}'
def change_label(v):
    if v is None:return 'Not defined'
    return f'{abs(v):.2f}% '+('lower' if v>1e-9 else 'higher' if v< -1e-9 else 'change')
def heading(kicker,title,description):
    st.caption(kicker.upper());st.title(title);st.write(description)
def table(df,**kwargs):st.dataframe(df,use_container_width=True,hide_index=True,**kwargs)
def readcsv(name):return pd.read_csv(DATA/name)
def download(df,name,meta=None):
    a,b=st.columns(2)
    a.download_button('Download CSV',df.to_csv(index=False).encode(),name+'.csv','text/csv',key=name+'_csv',use_container_width=True)
    obj={'release':'NEFA 3.0','metadata':meta or {},'records':json.loads(df.to_json(orient='records',double_precision=12))}
    b.download_button('Download JSON',export_json(obj),name+'.json','application/json',key=name+'_json',use_container_width=True)
def bar(labels,values,unit,key,colors=None,decimals=2):
    # Horizontal bars keep the labels and units legible on a small screen.
    fmt=f',.{decimals}f'
    fig=go.Figure(go.Bar(x=values,y=labels,orientation='h',marker_color=colors or [SLATE]+[TEAL]*(len(values)-1),text=[number(v,decimals) for v in values],textposition='auto',hovertemplate='%{y}<br>%{x:'+fmt+'} '+unit+'<extra></extra>'))
    fig.update_layout(height=max(210,66*len(labels)+78),margin=dict(l=12,r=22,t=8,b=48),font=dict(color=NAVY,size=12),paper_bgcolor='white',plot_bgcolor='white',showlegend=False,xaxis=dict(title=unit,gridcolor='#E5EEEC',rangemode='tozero'),yaxis=dict(autorange='reversed',automargin=True))
    st.plotly_chart(fig,use_container_width=True,key=key,config={'displaylogo':False,'modeBarButtonsToRemove':['lasso2d','select2d']})
def pair_chart(df,index,columns,unit,key):
    fig=go.Figure()
    for k,color in zip(columns,[SLATE,TEAL,GOLD]):fig.add_bar(name=k,x=df[index],y=df[k],marker_color=color,hovertemplate='%{x}<br>%{y:,.2f} '+unit+'<extra></extra>')
    fig.update_layout(barmode='group',height=330,margin=dict(l=8,r=8,t=12,b=45),legend=dict(orientation='h',y=1.15),font=dict(color=NAVY),yaxis_title=unit,plot_bgcolor='white',paper_bgcolor='white',yaxis_gridcolor='#E5EEEC')
    st.plotly_chart(fig,use_container_width=True,key=key,config={'displaylogo':False})
def go_page(page):st.session_state['nav']=page

def home():
    st.markdown('''<section class="nefa-hero"><div class="nefa-kicker">NEFA &nbsp; / &nbsp; BUILDING PERFORMANCE</div><h1>Better EPC. Lower energy?<br>Understand the difference.</h1><p>Compare a building before and after renovation, understand how floor area changes the results, and explore evidence from real energy-performance assessments.</p></section>''',unsafe_allow_html=True)
    st.button('Start a building comparison →',type='primary',on_click=go_page,args=('Building calculator',),key='home_start')
    st.subheader('What would you like to do?')
    cards=[('Building calculator','Compare my building','Enter two EPC values and floor areas. See the annual energy difference immediately.'),('La Salle retrofit','Explore a real case study','Compare the original building with mineral wool + EPS and aerogel retrofit designs.'),('Research evidence','Explore building data','Understand Manchester ranking disagreement and Milan compactness findings.'),('Methods & downloads','Check the science','Read the equations, sources, assumptions and download the research scripts.')]
    for pair in [cards[:2],cards[2:]]:
        for col,(page,title,desc) in zip(st.columns(2),pair):
            with col:
                with st.container(border=True):
                    st.subheader(title);st.write(desc);st.button('Open '+title.lower(),key='home_'+page,on_click=go_page,args=(page,),use_container_width=True)
    st.subheader('Three complementary research scales')
    a,b,c=st.columns(3);a.metric('La Salle alternatives','2');b.metric('Manchester matched properties','77,978');c.metric('Milan geometry-screened certificates','342,182')
    st.caption('Existing TerMus results are the engineering starting point. The external analyses use administrative EPC records; they do not establish measured retrofit savings.')
    st.markdown('**Ghazaleh Ghanbari** · MSc Engineering for Building Retrofitting · University of Genova, DICCA')

def calculator():
    heading('01 / Compare','Building calculator','Start with the same assessment quantity for both states. NEFA converts compatible annual and area-normalized values and explains the difference.')
    tab1,tab2,tab3,tab4=st.tabs(['Energy & EPC','Geometry','Carbon','What-if analysis'])
    with tab1:energy_calc()
    with tab2:geometry_calc()
    with tab3:carbon_calc()
    with tab4:what_if()

def energy_calc():
    st.subheader('1. Choose what to compare')
    a,b=st.columns(2)
    preset=a.selectbox('Starting example',['Example — area expansion','La Salle — mineral wool + EPS','La Salle — aerogel','My own building'],key='calc_preset',help='Examples load editable input values. All entries in My own building are user assumptions.')
    metric=b.selectbox('Energy or carbon quantity',list(METRICS),key='calc_metric')
    k,ik,unit,iunit,quantity=METRICS[metric]
    basis=st.radio('Which values do you have?',['Per square metre (intensity)','Annual total'],horizontal=True,key='calc_basis')
    is_intensity=basis.startswith('Per')
    if preset.startswith('La Salle'):
        x,y=C['S0'],C['S1' if 'mineral' in preset else 'S2'];areas=[x['area'],y['area']]
        defaults=[x[k]/x['area'],y[k]/y['area']] if is_intensity and k!='annual_nren' else ([x[ik],y[ik]] if is_intensity else [x[k],y[k]])
        st.caption('Editable La Salle inputs. EPC intensities are directly exported; other per-area values here use annual total ÷ AreaN for exact accounting consistency. AreaN is supported numerically, not confirmed by signed APE.')
    else:
        areas=[100.,125.] if preset.startswith('Example') else [100.,100.]
        d=[20.,17.] if k=='carbon' else [200.,170.]
        defaults=d if is_intensity else [areas[0]*d[0],areas[1]*d[1]]
        if preset=='My own building':st.caption('Illustrative starting values, not measurements. Replace all four with your own data.')
    prefix='ec_'+str(list(METRICS).index(metric))+'_'+str(['Example — area expansion','La Salle — mineral wool + EPS','La Salle — aerogel','My own building'].index(preset))+'_'+str(int(is_intensity))
    st.subheader('2. Enter the before and after values')
    fields=[]
    for index,col in enumerate(st.columns(2)):
        with col:
            with st.container(border=True):
                st.markdown('**'+('Before renovation' if index==0 else 'After renovation')+'**')
                area=st.number_input('Reference floor area (m²)',min_value=.01,max_value=1e9,value=float(areas[index]),step=1.,format='%.2f',key=prefix+f'_area{index}')
                v=st.number_input(('Intensity' if is_intensity else 'Annual quantity')+' ('+(iunit if is_intensity else unit)+')',min_value=0.,max_value=1e12,value=float(defaults[index]),format='%.4f' if is_intensity else '%.2f',key=prefix+f'_val{index}')
                fields.append((area,v))
    (a0,v0),(a1,v1)=fields;e0,e1=(annual_from_intensity(v0,a0),annual_from_intensity(v1,a1)) if is_intensity else (v0,v1)
    st.subheader('3. Understand your result')
    res=comparison(e0,e1,a0,a1,a0);r=res['intensity_reduction_pct'];s=res['absolute_reduction_pct']
    cols=st.columns(3);cols[0].metric('Intensity change',change_label(r));cols[1].metric('Annual quantity change',change_label(s));cols[2].metric('Reference area change',f"{res['area_change_pct']:+.2f}%")
    with st.container(border=True):
        st.markdown('**'+res['classification']+'**');st.write(interpret_result(res,quantity));st.caption('Calculated accounting comparison, not a physical simulation or evidence of measured savings.')
    bar(['Before','After'],[e0,e1],unit,'calc_annual',decimals=2)
    st.caption('Annual values use the same quantity and service boundary as the intensity input. Do not mix national EPC definitions or heating demand with primary energy.')
    with st.expander('Show detailed calculations, fixed reference area and break-even threshold'):
        method=st.selectbox('Common reference area',['Initial','Final','Average','Custom'],key='calc_ref_method')
        custom=st.number_input('Custom reference (m²)',min_value=.01,max_value=1e9,value=float(a0),key='calc_ref_custom') if method=='Custom' else None
        ref=reference_area(a0,a1,method,custom);res=comparison(e0,e1,a0,a1,ref)
        df=pd.DataFrame({'Measure':['Reference area (m²)','Annual quantity ('+unit+')','Intensity ('+iunit+')','Fixed-area intensity ('+iunit+')'],'Before':[a0,e0,res['intensity_initial'],res['fixed_initial']],'After':[a1,e1,res['intensity_final'],res['fixed_final']]});table(df.round(4))
        st.latex(r'S=r-g+rg,\qquad r_{\mathrm{break\text{-}even}}=\frac{g}{1+g}')
        st.write(f"Common reference: {ref:,.2f} m². Break-even intensity reduction: {res['threshold_pct']:.2f}%. Intensity minus annual reduction: {number(res['intensity_minus_absolute_pp'],4)} percentage points.")
        st.caption('Fixed-reference intensity is a rescaling of annual energy. The denominator-only change is not a causal estimate of physical savings.')
    payload={'quantity':metric,'unit':unit,'intensity_unit':iunit,'input_basis':basis,'preset':preset,'area_before':a0,'area_after':a1,**res}
    download(pd.DataFrame([payload]),'nefa_building_comparison',{'source':'Editable user inputs or La Salle starting example','boundary':metric})

def geometry_calc():
    st.subheader('How compact is the building?');st.write('Use gross conditioned volume for the form ratio, and net internal volume for ventilation. All geometry must use consistent thermal boundaries.')
    rows=[]
    for i,col in enumerate(st.columns(2)):
        with col:
            st.markdown('**'+('Before' if i==0 else 'After')+'**');row={'State':'Before' if i==0 else 'After'}
            for k,label,default in [('area','Net floor area (m²)',100.),('net','Net internal volume (m³)',250.),('gross','Gross conditioned volume (m³)',400.),('surface','Dispersing surface (m²)',220.)]:row[k]=st.number_input(label,min_value=.01,max_value=1e9,value=default*(1+.1*i),key='geo_'+k+str(i))
            row['S/V (m⁻¹)']=compactness(row['surface'],row['gross']);rows.append(row)
    if any(x['net']>x['gross'] for x in rows):st.warning('Net volume exceeds gross volume. Check the input definitions before interpreting the result.')
    a,b=st.columns(2);a.metric('Before S/V',f"{rows[0]['S/V (m⁻¹)']:.4f} m⁻¹");b.metric('After S/V',f"{rows[1]['S/V (m⁻¹)']:.4f} m⁻¹")
    st.write('Lower S/V generally indicates less dispersing surface per unit gross volume. Insulation, climate and thermal boundaries still determine actual heating requirements.')
    table(pd.DataFrame(rows).rename(columns={'area':'Net area (m²)','net':'Net volume (m³)','gross':'Gross volume (m³)','surface':'Surface (m²)'}).round(4));download(pd.DataFrame(rows),'nefa_geometry',{'source':'User geometry inputs'})

def carbon_calc():
    st.subheader('Compare delivered-energy carbon');st.write('Enter delivered fuel and grid electricity, with matching emission factors. The default example is illustrative, not an official factor set.')
    fg,fe=st.columns(2);gas_factor=fg.number_input('Gas factor (kg CO₂/kWh)',min_value=0.,max_value=100.,value=.1969,format='%.4f',key='co_gf');el_factor=fe.number_input('Electricity factor (kg CO₂/kWh)',min_value=0.,max_value=100.,value=.202,format='%.4f',key='co_ef')
    data=[]
    for i,col in enumerate(st.columns(2)):
        with col:
            state='Before' if i==0 else 'After';st.markdown('**'+state+'**')
            gas=st.number_input('Delivered gas (kWh/year)',min_value=0.,max_value=1e12,value=10000. if i==0 else 0.,key='co_gas'+str(i));el=st.number_input('Grid electricity (kWh/year)',min_value=0.,max_value=1e12,value=500. if i==0 else 2000.,key='co_grid'+str(i));data.append({'State':state,'Gas (kWh/year)':gas,'Grid (kWh/year)':el,'Gas factor':gas_factor,'Grid factor':el_factor,'Modelled carbon (kg/year)':carbon_from_carriers([(gas,gas_factor),(el,el_factor)])})
    a,b=[d['Modelled carbon (kg/year)'] for d in data];st.metric('Annual carbon change',change_label(pct_reduction(a,b)));bar(['Before','After'],[a,b],'kg CO₂/year','carbon_custom');st.caption('Use grid imports after direct PV utilization. Do not subtract photovoltaic contribution twice. No credit for exported power, embodied carbon or life-cycle claims.');download(pd.DataFrame(data),'nefa_carrier_carbon')

def what_if():
    st.subheader('What happens if the area changes?');st.write('Experiment with geometry and intensity without running a new physical building simulation.')
    a,b=st.columns(2);a0=a.number_input('Starting floor area (m²)',min_value=.01,max_value=1e9,value=100.,key='what_area');e0=b.number_input('Starting annual energy (kWh/year)',min_value=.01,max_value=1e12,value=20000.,key='what_energy')
    g=st.slider('Assumed floor-area change (%)',-75.,200.,25.,1.,key='what_g');r=st.slider('Assumed intensity reduction (%)',-100.,100.,15.,1.,key='what_r');a1=a0*(1+g/100);res=sensitivity(a0,a1,e0,r,a0)
    a,b,c=st.columns(3);a.metric('Annual energy change',change_label(res['absolute_reduction_pct']));b.metric('Break-even reduction',f"{res['threshold_pct']:.2f}%");c.metric('After annual energy',number(res['annual_final'],0)+' kWh')
    st.write(interpret_result(res));x=list(range(-100,101,2));y=[sensitivity(a0,a1,e0,ri,a0)['absolute_reduction_pct'] for ri in x]
    fig=go.Figure(go.Scatter(x=x,y=y,mode='lines',name='Annual reduction',line=dict(color=TEAL,width=3)));fig.add_scatter(x=[r],y=[res['absolute_reduction_pct']],mode='markers',name='Your example',marker=dict(color=GOLD,size=12));fig.add_hline(y=0,line_dash='dash',line_color=SLATE);fig.update_layout(height=340,margin=dict(l=10,r=10,t=15,b=45),xaxis_title='Intensity reduction (%)',yaxis_title='Annual reduction (%)',paper_bgcolor='white',plot_bgcolor='white',yaxis_gridcolor='#E5EEEC');st.plotly_chart(fig,use_container_width=True,key='what_line')
    download(pd.DataFrame([{'area_before':a0,'area_after':a1,**res}]),'nefa_what_if',{'source':'Hypothetical accounting scenario'})

def lasalle():
    heading('02 / Engineering case','La Salle retrofit','Three original TerMus configurations in Aosta Valley: one baseline and two alternative designs. The alternatives are not successive renovations.')
    pick=st.radio('Compare against the existing building',['Mineral wool + EPS','Aerogel','Both alternatives'],horizontal=True,key='case_pick');rows=[C['S0']]+([C['S1']] if pick.startswith('Mineral') else [C['S2']] if pick=='Aerogel' else [C['S1'],C['S2']]);last=rows[-1]
    cols=st.columns(3);cols[0].metric('Reported energy class','G → A4')
    if len(rows)==3:
        cols[1].metric('MW + EPS · heating reduction',f"{pct_reduction(C['S0']['heating'],C['S1']['heating']):.2f}%")
        cols[2].metric('Aerogel · heating reduction',f"{pct_reduction(C['S0']['heating'],C['S2']['heating']):.2f}%")
    else:
        cols[1].metric('Useful heating reduction',f"{pct_reduction(C['S0']['heating'],last['heating']):.2f}%")
        cols[2].metric('Non-renewable intensity reduction',f"{pct_reduction(C['S0']['epgl'],last['epgl']):.2f}%")
    t1,t2,t3,t4=st.tabs(['Performance','Geometry & heat loss','PV & carbon','NZEB checks'])
    with t1:
        metric=st.selectbox('Show performance indicator',list(METRICS),key='case_metric');k,ik,unit,iunit,_=METRICS[metric];bar([x['name'] for x in rows],[x[k] for x in rows],unit,'case_bar',decimals=2);st.caption('Annual quantities and intensity are distinct. These are calculated values, not energy bills.')
        data=[]
        for x in rows:
            data.append({'Configuration':x['name'],'Class':x['energy_class'],'Net area (m²)':x['area'],'Useful heating (kWh/y)':x['heating'],'Total primary (kWh/y)':x['primary'],'Non-renewable intensity (kWh/m²/y)':x['epgl'],'Annual nren (kWh/y)':x['annual_nren'],'Heating + DHW CO₂ (kg/y)':x['carbon']})
        table(pd.DataFrame(data).round(4));download(pd.DataFrame(data),'lasalle_performance',{'source':'Authoritative original workbook cached values and reconstructed annual nren/CO₂'})
        with st.expander('Material comparison and limitations'):
            st.write('Aerogel requires 237.40 kWh/year less useful heating than the mineral wool + EPS configuration. The geometry and potentially other model inputs also differ. This is not a controlled material-only comparison and does not establish superior cost, floor-area preservation or whole-life carbon performance.')
    with t2:
        geo=pd.DataFrame([{'Configuration':x['name'],'Net area (m²)':x['area'],'Net volume (m³)':x['net_volume'],'Gross volume (m³)':x['gross_volume'],'Dispersing surface (m²)':x['surface'],'S/V (m⁻¹)':x['sv']} for x in rows]);table(geo.round(4));bar([x['name'] for x in rows],[x['sv'] for x in rows],'m⁻¹','case_sv',decimals=4)
        ht=pd.DataFrame([{'Configuration':x['name'],'Transmission':x['htr'],'Ventilation':x['hve']} for x in rows]);pair_chart(ht,'Configuration',['Transmission','Ventilation'],'W/K','case_heat_transfer')
        st.write('Calculated ventilation remains consistent with approximately 0.30 air changes per hour. Greater net volume increases ventilation flow, while transmission losses fall substantially.')
        with st.expander('Show engineering checks and source boundaries'):
            details=pd.DataFrame([{'Configuration':x['name'],'Flow (m³/h)':x['flow'],'Air changes (1/h)':x['ach'],'H′T × surface (W/K)':x['ht_surface'],'Htr (W/K)':x['htr'],'Hve (W/K)':x['hve'],'Flow / 3 (W/K)':x['hve_reconstructed'],'Htr + Hve (W/K)':x['total_h'],'Gross HDD estimate (kWh/y)':x['hdd_loss'],'Design load (kW)':x['design_load']} for x in rows]);table(details.round(4));download(details,'lasalle_heat_transfer')
            st.caption('The gross HDD estimate uses 3,734 K·day/year and is not useful heating. The preliminary 506.03 W/K component diagnostic in the thesis is unreconciled with the 315.79 W/K baseline export. It is not used in the main comparisons. The 0.9732 effective coefficient is hypothetical, not a verified U-value. Native TerMus engine was not rerun.')
    with t3:
        st.subheader('Photovoltaic balance');pv=readcsv('la_salle_pv.csv');pv=pv[pv.scenario.isin([x['scenario'] for x in rows])];table(pv[['name','capacity_kWp','production','direct','surplus','grid','demand','self_consumption_pct','self_sufficiency_pct']].rename(columns={'name':'Configuration','capacity_kWp':'PV (kWp)','production':'Produced (kWh/y)','direct':'Direct use (kWh/y)','surplus':'Surplus (kWh/y)','grid':'Grid (kWh/y)','demand':'Service demand (kWh/y)','self_consumption_pct':'Self-consumption (%)','self_sufficiency_pct':'Self-sufficiency (%)'}).round(2));st.caption('Production exceeds modelled service demand, but this does not establish household autonomy. Demand and PV generation do not coincide completely.')
        st.subheader('Conditional carbon scenario to 2050');p=SOURCE['carrier_projection'];proj=pd.DataFrame(carbon_projection(p['gas_kwh'],p['gas_factor'],p['baseline_grid'],{'MW + EPS':C['S1']['grid_import'],'Aerogel':C['S2']['grid_import']},p['grid_milestones']));a,b=st.columns(2);a.metric('MW + EPS cumulative avoided CO₂',f"{proj.iloc[-1]['MW + EPS_cumulative_t']:.2f} t");b.metric('Aerogel cumulative avoided CO₂',f"{proj.iloc[-1]['Aerogel_cumulative_t']:.2f} t")
        st.line_chart(proj.set_index('year')[['MW + EPS_cumulative_t','Aerogel_cumulative_t']].rename(columns={'MW + EPS_cumulative_t':'MW + EPS (t CO₂)','Aerogel_cumulative_t':'Aerogel (t CO₂)'}));st.caption('Illustrative fixed annual carrier quantities and interpolated grid factors, 2026–2050 inclusive. Not a forecast, measured emissions or LCA. No double-counting PV.');download(proj,'lasalle_carbon_projection',p)
    with t4:
        st.write('Both alternatives report NZEB = SI in their original exports. The table shows the scenario-specific numerical checks; signed APE and full legal documentation are not verified.')
        nz=readcsv('la_salle_nzeb.csv');nz=nz[nz.scenario.isin([x['scenario'] for x in rows])];h=nz[nz.check=='Useful heating'];
        for col,(_,v) in zip(st.columns(len(h)),h.iterrows()):col.metric(v['name']+' heating margin',f"{v['margin_pct']:.2f}%")
        table(nz[['name','check','unit','value','limit','direction','margin_pct','passes']].rename(columns={'name':'Configuration','check':'Check','value':'Calculated','limit':'Limit','direction':'Limit type','margin_pct':'Margin (%)','passes':'Reported-value check'}).round(4));download(nz,'lasalle_nzeb')

def research():
    heading('03 / Empirical evidence','Explore building research','Two separate certificate datasets support complementary questions. These are precomputed results, not live queries or measured energy use.')
    page=st.radio('Choose a research question',['Manchester — do indicators disagree?','Milan — does building form matter?','Decision priorities — energy & carbon'],horizontal=True,key='research_sub')
    if page.startswith('Manchester'):manchester()
    elif page.startswith('Milan'):milan()
    else:decision()

def manchester():
    b=R['manchester_base'];a=b['analysis'];st.subheader('When an improving EPC masks an annual increase')
    x,y,z=st.columns(3);x.metric('Matched properties',f"{a['n']:,}");y.metric('Annual increase among intensity improvers',f"{a['increase_pct']:.2f}%");z.metric('Strict ranking reversals',f"{a['rate']:.2f}%")
    st.write(f"{a['increase']:,} of {a['improvers']:,} properties with improved reported intensity have a higher reconstructed annual primary-energy quantity. This is not evidence that these buildings were physically renovated.")
    st.subheader('Area change matters');d=readcsv('recomputed_area_bands.csv');bar(d.area_band.tolist(),d.increase_pct.tolist(),'% of intensity improvers','area_band');table(d[['area_band','n','increased','increase_pct']].rename(columns={'area_band':'Reported area change','n':'Intensity improvers','increased':'Annual increases','increase_pct':'Annual increases (%)'}).round(2))
    st.subheader('Why rankings change');labels=['Original observations','Fixed floor area','Equal baseline energy','Both controlled'];counts=[a['discordant'],a['fixed_count'],a['equal_count'],a['both_count']];rates=[a['rate'],a['fixed'],a['equal'],a['both']];bar(labels,rates,'% strict reversals','counterfactual');st.write('Controlling area and baseline energy simultaneously makes absolute saving proportional to relative intensity improvement. Strict reversals must be zero. The counterfactual rates are not additive or causal.')
    download(pd.DataFrame({'Specification':labels,'Strict reversals':counts,'Eligible unequal-intensity comparisons':[a['eligible']]*4,'Rate (%)':rates}),'manchester_counterfactual')
    with st.expander('Matching, filters and sign disagreement'):
        st.write('Earliest and latest eligible records per UPRN; at least 365 days apart, same endpoint property and report type. Conflicting same-date groups excluded. Area 10–1,000 m² and reported intensity 1–2,000 kWh/m²/year. Report codes 2 and 3.');table(pd.DataFrame([('Original certificates',b['raw']),('Eligible records',b['flow']['valid_records']),('Conflicting date groups',b['flow']['conflicting_dates']),('Retained unique property-date rows',b['flow']['unique_dates']),('Properties with repeated dates',b['flow']['repeated_properties']),('Final matched properties',a['n']),('Intensity improvers',a['improvers'])],columns=['Screening measure','Count']));table(pd.DataFrame(list(b['quadrants'].items()),columns=['Outcome','Properties']))
        st.caption(f"Strict reversal: {a['discordant']:,}/{a['eligible']:,} eligible comparisons. Pairs share properties and are statistically dependent.")
    with st.expander('Alternative screening and bootstrap'):
        d=readcsv('recomputed_sensitivity.csv');table(d.rename(columns={'spec':'Screen','n':'Matched','improvers':'Improvers','increase_pct':'Annual increase (%)','rate':'Reversals (%)'}).round(2));download(d,'manchester_sensitivity');p=R['bootstrap'];st.write(f"1,000 property resamples (seed {p['seed']}). Annual-increase interval: {p['annual_increase_interval'][0]:.2f}–{p['annual_increase_interval'][1]:.2f}%; ranking reversal: {p['reversal_interval'][0]:.2f}–{p['reversal_interval'][1]:.2f}%. Conditional percentile intervals, not a measure of all EPC uncertainty.")
    with st.expander('Short-interval assessment disagreement'):
        t=R['repeatability'];a1,b1,c1=st.columns(3);a1.metric('Main screened pairs',f"{t['n']:,}");b1.metric('Absolute change >10%','31.49%');c1.metric('Median absolute change','5.52%');st.write('The restricted 235 pairs have selected stable reported fields. The 74 pairs exceeding 10% do not establish assessor error, because intervention histories and software versions are unknown.');d=readcsv('repeatability.csv');table(pd.DataFrame(t['rows'])[['spec','n','pctI_median_abs','abs_pct_over10']].round(2));download(d,'manchester_short_interval',{'note':'Detailed archived descriptors; principal screen counts and disagreement reproduced.'})

def milan():
    m=R['milan_base'];g=R['geometry'];h=R['heating'];st.subheader('Building form and useful heating');a,b,c=st.columns(3);a.metric('Original certificates',f"{m['raw']:,}");b.metric('Geometry-screened certificates',f"{g['n']:,}");c.metric('Spearman correlation',f"{g['spearman']:.3f}")
    st.write('A higher surface-to-gross-volume ratio is associated with higher calculated useful heating. The relationship is descriptive; geometry is also part of the EPC calculation itself.')
    d=readcsv('geometry_bins.csv');bar(['Q1 · most compact','Q2','Q3','Q4','Q5 · least compact'],d.median_heating.tolist(),'kWh/m²/year median useful heating','milan_quintile');download(d,'milan_geometry_quintiles',{'scope':'Geometry-screened certificates, not unique buildings'})
    with st.expander('Adjusted statistical model'):
        a,b=st.columns(2);a.metric('Log-compactness coefficient',f"{g['logC']:.4f}");b.metric('In-sample R²',f"{g['r2']:.4f}");st.latex(r'\log(1+H/H_*)=\alpha+\beta_C\log(C/C_*)+\beta_A\log(A/A_*)+\text{period and unit flags}+\epsilon');st.write('The explicitly grouped construction-period model adjusts for log area and reported unit-scope flags. The result is a conditional association on the transformed outcome, not causal or predictive accuracy.');st.caption('Construction periods: '+', '.join(g['periods'])+'. Alternative individual-year categories: coefficient 0.8232, R² 0.4863.')
    st.subheader('Heating and primary energy are not interchangeable');st.write(f"{h['classes'][1]['n']:,} certificates have above-median useful heating but at-or-below-median non-renewable primary energy (7.88% of {h['n']:,}). These are descriptive median groups, not energy classes.")
    d=pd.DataFrame(h['classes']);bar(['High heating / high primary','High heating / low primary','Low heating / high primary','Low heating / low primary'],d.n.tolist(),'certificates','milan_classes',decimals=0);table(d[['class','n','H','I']].rename(columns={'class':'Median-based category','n':'Certificates','H':'Median heating (kWh/m²/y)','I':'Median primary (kWh/m²/y)'}));download(d,'milan_thermal_categories',{'note':'Principal category counts reproduced; detailed first-generator descriptors retained from archive.'})
    with st.expander('Screening and scope'):
        st.write(f"{m['residential']:,} exclusively residential Milan certificates; {m['screened']:,} numerically screened; {g['n']:,} geometry-screened. Numeric area/intensity bounds are 10–1,000 and 1–2,000 respectively in the explicit reconstruction. Useful heating screen 0–2,000; gross volume 20–10,000 m³; surface 1–20,000 m²; S/V 0.02–5; reported ratio agreement within max(0.001, 1%). No stable unique-building identifier established.")
        st.caption('Milan non-renewable primary energy and Manchester UK reported primary energy are not interchangeable. Do not pool the two datasets.')

def decision():
    b=R['manchester_base'];a=b['analysis'];c=b['carbon'];st.subheader('What changes when the ranking objective changes?');st.write(f"Retrospective selection of {a['k']:,} properties from {a['improvers']:,} intensity-improving properties. Each rule selects the same number, not the same cost.")
    x,y=st.columns(2);x.metric('Energy difference below optimum',f"{a['loss_min']:.2f}%");y.metric('Carbon difference below optimum',f"{100*(1-c['intensity_priority_range'][0]/c['carbon_opt']):.2f}%")
    st.subheader('Energy priority');bar(['Absolute-saving optimum','Intensity priority'],[a['optimum']/1e6,a['best']/1e6],'GWh/year','decision_energy');st.caption(f"Intensity tie range: {a['worst']/1e6:.6f}–{a['best']/1e6:.6f} GWh/year.")
    st.subheader('Carbon priority');bar(['Carbon optimum','Energy priority','Intensity priority'],[c['carbon_opt'],c['energy_priority_range'][0],c['intensity_priority_range'][0]],'tonnes CO₂/year','decision_carbon');st.caption(f"Energy-priority ties: {c['energy_priority_range'][0]:,.1f}–{c['energy_priority_range'][1]:,.1f}; intensity ties: {c['intensity_priority_range'][0]:,.1f}–{c['intensity_priority_range'][1]:,.1f}. The bars use the lower tie bound; ranges are score-tie differences, not statistical uncertainty.")
    st.info('These are differences between historical modelled assessment quantities, not achievable future savings, real energy losses, or financial optimization.')
    with st.expander('Minimax regret under assumed endpoint uncertainty'):
        d=readcsv('recomputed_minimax.csv');t=pd.DataFrame({'Endpoint perturbation (%)':100*d.epsilon,'Intensity priority':d.worst_int/1e6,'Absolute priority':d.worst_abs/1e6,'Minimax':d.worst_robust/1e6});table(t.round(3));pair_chart(t,'Endpoint perturbation (%)',['Intensity priority','Absolute priority','Minimax'],'GWh/year worst regret','decision_regret');download(t,'manchester_minimax');st.caption('Assumed independent endpoint perturbations, not measured EPC uncertainties. Absolute selection is optimal or tied at all four tested levels.')

def methods():
    heading('04 / Transparency','Methods & downloads','Every result has a source and an interpretation boundary. The live calculators and the precomputed empirical research are deliberately separated.')
    t1,t2,t3=st.tabs(['Equations & definitions','Sources & reproducibility','Downloads'])
    with t1:
        st.markdown('### The normalization identity');st.latex(r'I=E/A,\quad S=1-E_1/E_0,\quad r=1-I_1/I_0,\quad g=A_1/A_0-1');st.latex(r'S=r-g+rg,\quad r-S=g(1-r),\quad r_{\mathrm{crit}}=g/(1+g)');st.write('Positive reduction means the quantity decreases. Percent change is undefined at a zero baseline. Area must be strictly positive. A fixed-reference-area indicator simply rescales annual energy. The identity does not establish a causal or physical energy-saving mechanism.');st.latex(r'C=S_{\mathrm{env}}/V_{\mathrm{gross}},\qquad H_{ve}\approx\dot V/3');st.markdown('### Assessment boundaries');st.markdown((ROOT/'docs/METHODOLOGY.md').read_text(encoding='utf-8'))
    with t2:
        st.subheader('What is live?');st.write('The building calculator, geometry, carbon-carrier comparison and what-if tools calculate live from supplied inputs. The La Salle source values and external research findings are frozen snapshots; the case carbon trajectory is calculated from documented assumptions.')
        st.subheader('What was reproduced?');st.write('Principal Manchester and Milan counts, strict reversal and simultaneous control were rerun against the original archives for this release. The eight alternative screens, grouped Milan regression, 1,000-replicate bootstrap and four interval-regret levels use the included separate thesis-reproduction logs. Some historical descriptors were retained but not rerun. Raw property records are not redistributed.')
        for name,x in R['integrity'].items():
            with st.expander(name+' · '+f"{x['rows']:,}"+' records'):
                st.write(f"{x['columns']} fields; {x['bytes']:,} uncompressed bytes. SHA-256 of CSV:");st.code(x['sha256_csv'],language=None)
        st.markdown('[Milan DS623 open data](https://dati.comune.milano.it/dataset/bad3edcf-18ca-49af-9396-1422f70d3f68) · [England and Wales EPC records](https://get-energy-performance-data.communities.gov.uk/) · [NEFA source repository](https://github.com/ghwork30-blip/corrected-epc-streamlit-app)')
    with t3:
        st.write('Aggregate files and source-trace tables only. No raw address-level records or original proprietary workbooks are distributed.')
        for name,desc in [('la_salle_verified.csv','La Salle scenario data'),('la_salle_source_cells.csv','TerMus source cell trace'),('la_salle_nzeb.csv','NZEB numerical checks'),('la_salle_pv.csv','PV balance'),('results.json','Corrected aggregate research results'),('recomputed_sensitivity.csv','Manchester screening results'),('recomputed_minimax.csv','Interval-regret results'),('geometry_bins.csv','Milan compactness quintiles'),('data_dictionary.csv','Data dictionary')]:
            p=DATA/name;st.download_button(desc,p.read_bytes(),name,'application/json' if name.endswith('.json') else 'text/csv',key='dl_'+name,use_container_width=True)
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
            for p in (ROOT/'research/reproduction').iterdir():
                if p.is_file() and p.suffix in {'.py','.txt','.log','.tex'}:z.write(p,p.name)
        st.download_button('Research reproduction scripts and logs (ZIP)',buf.getvalue(),'NEFA_reproduction.zip','application/zip',key='dl_repro',use_container_width=True)
        st.download_button('Validation and release report',(ROOT/'VALIDATION_REPORT.md').read_bytes(),'VALIDATION_REPORT.md','text/markdown',key='dl_validation',use_container_width=True)

st.sidebar.markdown('## NEFA\n**Building performance**');st.sidebar.caption('Normalized Energy and Floor-Area Framework · 3.0')
page=st.sidebar.radio('Navigate',NAV,key='nav',label_visibility='collapsed')
st.sidebar.divider();st.sidebar.caption('Academic research companion\n\nGhazaleh Ghanbari · University of Genova');st.sidebar.caption('Calculated quantities, not certification or measured performance.')
{NAV[0]:home,NAV[1]:calculator,NAV[2]:lasalle,NAV[3]:research,NAV[4]:methods}[page]()
st.divider();st.caption(DISCLAIMER+'  |  NEFA 3.0 · Thesis correction snapshot, December 2026')

"""Headless Python logic smoke test with a minimal stand-in UI (NOT Streamlit AppTest).
Executes all page handlers and chart generation, including custom/zero cases.
The real UI test is tests/test_streamlit.py and requires Streamlit.
"""
import runpy,sys,types,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));os.environ['MPLBACKEND']='Agg'
PAGES=['Overview','La Salle Case Study','Architectural Geometry','EPC Interpretation and NEFA','Milan Residential Benchmarking','Manchester EPC Assessment Consistency','Energy and Operational Carbon','Sensitivity Analysis','Data and Downloads','Scientific Methodology and References']
class Stub(types.ModuleType):
    def __init__(self,page,overrides):super().__init__('streamlit');self.page=page;self.overrides=overrides;self.sidebar=self;self.downloads=0
    def __enter__(self):return self
    def __exit__(self,*args):return False
    def __getattr__(self,name):
        if name.startswith('__'):raise AttributeError(name)
        return lambda *a,**kw:None
    def cache_data(self,f):return f
    def columns(self,n):return [self]*(n if isinstance(n,int) else len(n))
    def tabs(self,labels):return [self]*len(labels)
    def expander(self,*a,**kw):return self
    def radio(self,label,options,**kw):return self.page if label=='Research modules' else self.overrides.get(kw.get('key',label),options[kw.get('index',0)])
    def selectbox(self,label,options,**kw):return self.overrides.get(kw.get('key',label),options[kw.get('index',0)])
    def number_input(self,label,**kw):return self.overrides.get(kw.get('key',label),kw.get('value',0))
    def checkbox(self,label,**kw):return self.overrides.get(kw.get('key',label),kw.get('value',False))
    def text_input(self,label,value='',**kw):return value
    def slider(self,label,*a,**kw):return self.overrides.get(kw.get('key',label),kw.get('value',a[2] if len(a)>2 else 0))
    def download_button(self,label,data,*a,**kw):assert len(data)>0;self.downloads+=1
    def pyplot(self,fig,**kw):fig.canvas.draw()
    def stop(self):raise RuntimeError('Application stopped')
    def error(self,msg):raise RuntimeError(msg)
if __name__=='__main__':
    specs=[(p,{}) for p in PAGES]+[('EPC Interpretation and NEFA',{'epc_mode':'Custom building','epc_method':'Custom','epcInitialheating':0.}),('Energy and Operational Carbon',{'carbon_mode':'Custom building'}),('Sensitivity Analysis',{'Specify improvement as':'Annual energy reduction'}),('La Salle Case Study',{'Scenario view':'S1 vs S2'})]
    for p,o in specs:
        fake=Stub(p,o);sys.modules['streamlit']=fake;runpy.run_path(str(ROOT/'app.py'),run_name='__main__');print(f'PASS: {p} {o} ({fake.downloads} download controls exercised)')
    print(f'{len(specs)} page/branch smoke runs passed; UI stand-in only.')

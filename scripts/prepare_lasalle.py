"""Read cached numeric values from original XLSX files (no Excel recalculation)."""
import argparse,csv,hashlib,json,math,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
NS={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
SPECS=[('S0','Existing building','before-intervension.xlsx',181,184,225,186,227,'G'),('S1','Mineral Wool + EPS','after1st-intervension.xlsx',192,195,236,197,238,'A4'),('S2','Aerogel','afetr2nd-intervension.xlsx',190,193,234,195,236,'A4')]
def read_cells(path):
    with zipfile.ZipFile(path) as z:
        book=ET.fromstring(z.read('xl/workbook.xml'))
        assert book.find('x:sheets/x:sheet',NS).attrib['name']=='Sheet1'
        rels=ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
        rid=book.find('x:sheets/x:sheet',NS).attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id']
        target=next(r.attrib['Target'] for r in rels if r.attrib['Id']==rid)
        xml=ET.fromstring(z.read(target.lstrip('/') if target.startswith('/') else 'xl/'+target))
        result={}
        for c in xml.findall('.//x:c',NS):
            v=c.find('x:v',NS)
            if v is not None and c.attrib.get('t','n')=='n': result[c.attrib['r']]=float(v.text)
        return result

def prepare(source,out):
    rows=[]; checks=[]; fingerprints={}
    registry=list(csv.DictReader((ROOT/'data/la_salle_source_cells.csv').open()))
    detail=json.loads((ROOT/'data/thermal_detail.json').read_text())['case_study']
    for i,(sid,name,file,h,ph,pw,ch,cw,grade) in enumerate(SPECS):
        p=source/file; d=read_cells(p); fingerprints[file]=hashlib.sha256(p.read_bytes()).hexdigest()
        for item in [r for r in registry if r['file']==file]:
            actual=d[item['cell']]; expected=float(item['value']); assert math.isclose(actual,expected,abs_tol=1e-8,rel_tol=0),item
            checks.append({'file':file,'cell':item['cell'],'value':actual,'expected':expected})
        for cell,key in [('D9','gross_volume_D9'),('D13','reported_form_ratio_D13')]:
            expected=detail[i][key]; assert math.isclose(d[cell],expected,abs_tol=1e-8,rel_tol=0); checks.append({'file':file,'cell':cell,'value':d[cell],'expected':expected})
        a=d['D5']; co=(d[f'D{ch}']+d[f'D{cw}'])*a
        rows.append(dict(scenario=sid,name=name,area=a,net_volume=d['D8'],gross_volume=d['D9'],surface=d['D11'],reported_sv=d['D13'],sv=d['D11']/d['D9'],heating=d[f'D{h}'],heating_index=d['D42'],primary=d[f'D{ph}']+d[f'D{pw}'],epgl=d['D39'],annual_nren=d['D39']*a,carbon=co,carbon_intensity=co/a,grid_import=d['D19'],energy_class=grade,source=file))
    out.mkdir(parents=True,exist_ok=True)
    with (out/'la_salle_verified.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    (out/'case_source_verification.json').write_text(json.dumps({'checks':checks,'sha256':fingerprints,'energy_class_source':'Thesis scenario labels; not independently certified by signed APE','note':'AreaN proxy; carbon reconstructed from heating + DHW intensity; cached numerical exports.'},indent=2))
    print(f'{len(checks)} source-cell checks passed.')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--out',type=Path,default=ROOT/'data');a=p.parse_args();prepare(a.source,a.out)

import math,random,json,pytest
from nefa.calculations import *
from nefa.data_loader import case_rows,load_json,export_json

def test_constant_energy():
    x=comparison(20000,20000,100,150,100)
    assert x['absolute_reduction_pct']==0
    assert x['intensity_reduction_pct']==pytest.approx(100/3)
    assert x['fixed_reduction_pct']==0
    assert x['classification']=='Intensity improves; annual quantity unchanged'

def test_disagreement():
    x=comparison(100,120,100,150,100)
    assert x['absolute_reduction_pct']==pytest.approx(-20)
    assert x['intensity_reduction_pct']==pytest.approx(20)
    assert x['classification']=='Intensity improves while annual quantity increases'

def test_reverse_disagreement():
    assert comparison(100,80,100,50,100)['classification']=='Annual quantity improves while intensity worsens'

@pytest.mark.parametrize('before,after,expected',[(0,0,None),(0,10,None),(10,0,100),(10,10,0),(10,20,-100),(None,10,None),(10,None,None)])
def test_percentage(before,after,expected):assert pct_reduction(before,after)==expected

@pytest.mark.parametrize('area',[0,-1,float('nan'),float('inf'),None])
def test_invalid_area(area):
    with pytest.raises(ValueError):normalized(100,area)

@pytest.mark.parametrize('quantity',[-1,float('inf'),float('nan')])
def test_invalid_energy(quantity):
    with pytest.raises(ValueError):comparison(10,quantity,100,100,100)

def test_zero_baseline_absolute_difference():
    x=comparison(0,20,100,100,100);assert x['annual_difference']==20 and x['absolute_reduction_pct'] is None and x['fixed_reduction_pct'] is None

def test_missing():
    x=comparison(None,10,100,120,100);assert x['annual_difference'] is None and x['intensity_initial'] is None and x['classification']=='Undefined percentage comparison'

@pytest.mark.parametrize('method,custom,expected',[('Initial',None,100),('Final',None,150),('Average',None,125),('Custom',200,200)])
def test_reference(method,custom,expected):assert reference_area(100,150,method,custom)==expected

def test_random_identities():
    rng=random.Random(20261212)
    for _ in range(1000):
        a,b,e,f,ref=[rng.uniform(.01,10000) for _ in range(5)]
        x=comparison(e,f,a,b,ref)
        assert x['identity_residual_pp']==pytest.approx(0,abs=1e-7)
        assert x['fixed_reduction_pct']==pytest.approx(x['absolute_reduction_pct'],abs=1e-8)

def test_compactness():assert compactness(303.07,528.62)==pytest.approx(.573322991941281)
def test_carriers():assert carbon_from_carriers([(1000,.2),(500,.4)])==400
def test_threshold():assert sensitivity(100,150,1000,100/3,100)['absolute_reduction_pct']==pytest.approx(0,abs=1e-9)
def test_area_shrink():assert sensitivity(100,80,1000,0,100)['absolute_reduction_pct']==pytest.approx(20)
def test_json():assert json.loads(export_json({'value':None}))=={'value':None}
def test_case():
    rows=case_rows();assert [x['scenario'] for x in rows]==['S0','S1','S2']
    for r in rows:
        assert r['annual_nren']==pytest.approx(annual_from_intensity(r['epgl'],r['area']))
        assert r['carbon']==pytest.approx(r['carbon_intensity']*r['area'])
        assert r['sv']==pytest.approx(compactness(r['surface'],r['gross_volume']))
    assert rows[1]['primary']!=rows[1]['annual_nren']
def test_aggregates():
    r=load_json('results.json');m=r['manchester_base'];a=m['analysis'];h=r['heating']
    assert sum(m['quadrants'].values())==a['n']
    assert 100*a['increase']/a['improvers']==pytest.approx(a['increase_pct'])
    assert 100*a['discordant']/a['eligible']==pytest.approx(a['rate'])
    assert sum(c['n'] for c in h['classes'])==h['n']

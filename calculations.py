"""Pure calculations. Percentage reductions are positive for decreasing quantities."""
from dataclasses import dataclass,asdict
import math

def finite(value, name='value', positive=False):
    if value is None: raise ValueError(f'{name} is missing')
    value=float(value)
    if not math.isfinite(value) or value<0 or (positive and value==0):
        raise ValueError(f'{name} must be finite and {"positive" if positive else "non-negative"}')
    return value

def pct_reduction(before,after):
    if before is None or after is None: return None
    a,b=finite(before),finite(after)
    return None if a==0 else 100*(1-b/a)

def pct_change(before,after):
    r=pct_reduction(before,after);return None if r is None else -r

def normalized(value,area):
    a=finite(area,'area',True)
    return None if value is None else finite(value)/a

def compactness(surface,gross_volume):
    return finite(surface,'surface',True)/finite(gross_volume,'gross volume',True)

def classify_effect(absolute, intensity, tolerance=1e-9):
    if absolute is None or intensity is None: return 'Undefined percentage comparison'
    # Tolerance is numerical roundoff in percentage points, not a regulatory threshold.
    a=0 if abs(absolute)<=tolerance else (1 if absolute>0 else -1)
    b=0 if abs(intensity)<=tolerance else (1 if intensity>0 else -1)
    return {(1,1):'Both annual quantity and intensity improve',(-1,1):'Intensity improves while annual quantity increases',(1,-1):'Annual quantity improves while intensity worsens',(-1,-1):'Both annual quantity and intensity worsen',(0,0):'No material change',(0,1):'Intensity improves; annual quantity unchanged',(0,-1):'Intensity worsens; annual quantity unchanged',(1,0):'Annual quantity improves; intensity unchanged',(-1,0):'Annual quantity increases; intensity unchanged'}[a,b]

def reference_area(a0,a1,method='Initial',custom=None):
    a0,a1=finite(a0,'initial area',True),finite(a1,'final area',True)
    if method=='Initial':return a0
    if method=='Final':return a1
    if method=='Average':return (a0+a1)/2
    if method=='Custom':return finite(custom,'reference area',True)
    raise ValueError('Unknown reference-area method')

def comparison(e0,e1,a0,a1,aref):
    a0,a1,aref=[finite(a,'area',True) for a in (a0,a1,aref)]
    e0=finite(e0) if e0 is not None else None; e1=finite(e1) if e1 is not None else None
    i0,i1=normalized(e0,a0),normalized(e1,a1)
    f0,f1=normalized(e0,aref),normalized(e1,aref)
    s,r=pct_reduction(e0,e1),pct_reduction(i0,i1)
    g=a1/a0-1; d=100*(1-a0/a1)
    return dict(annual_initial=e0,annual_final=e1,annual_difference=None if e0 is None or e1 is None else e1-e0,intensity_initial=i0,intensity_final=i1,fixed_initial=f0,fixed_final=f1,denominator_only_intensity=normalized(e0,a1),absolute_reduction_pct=s,intensity_reduction_pct=r,fixed_reduction_pct=pct_reduction(f0,f1),area_change_pct=100*g,area_only_effect_pct=d,intensity_minus_absolute_pp=None if s is None or r is None else r-s,threshold_pct=100*g/(1+g),identity_residual_pp=None if s is None or r is None else s-(r-100*g+r*g),classification=classify_effect(s,r))

def annual_from_intensity(intensity,area):
    return finite(intensity,'intensity')*finite(area,'area',True)

def carbon_from_carriers(carriers):
    """Iterable of (delivered kWh/year, kgCO2 per kWh), consistent boundary required."""
    return sum(finite(e,'delivered energy')*finite(f,'emission factor') for e,f in carriers)

def sensitivity(a0,a1,e0,r_pct,aref):
    a0,a1=finite(a0,'area',True),finite(a1,'area',True);e0=finite(e0,'baseline energy',True)
    r_pct=float(r_pct)
    if not math.isfinite(r_pct) or r_pct>100:raise ValueError('Reduction must not exceed 100%')
    return comparison(e0,e0*(a1/a0)*(1-r_pct/100),a0,a1,aref)

def carbon_projection(gas_kwh,gas_factor,baseline_grid,retrofit_grids,milestones):
    """Year-by-year conditional carrier comparison. All grid imports are net of direct PV."""
    gas=finite(gas_kwh,'annual gas')*finite(gas_factor,'gas factor')
    grid=finite(baseline_grid,'baseline grid'); refs={str(k):finite(v,'retrofit grid') for k,v in retrofit_grids.items()}
    points=sorted((int(y),finite(v,'grid factor')) for y,v in milestones.items())
    if len(points)<2 or len({y for y,_ in points})!=len(points):raise ValueError('Provide at least two distinct milestone years')
    cumulative={k:0. for k in refs}; result=[]
    for y in range(points[0][0],points[-1][0]+1):
        a,fa,b,fb=next((a,fa,b,fb) for (a,fa),(b,fb) in zip(points,points[1:]) if a<=y<=b)
        f=fa+(y-a)/(b-a)*(fb-fa); base=gas+grid*f
        row={'year':y,'grid_factor':f,'baseline_kg':base}
        for k,amount in refs.items():
            avoided=base-amount*f;cumulative[k]+=avoided/1000
            row[k+'_annual_kg']=avoided;row[k+'_cumulative_t']=cumulative[k]
        result.append(row)
    return result

def interpret_result(result,quantity='annual energy'):
    """Plain-language description; no claim of real savings."""
    r=result['intensity_reduction_pct'];s=result['absolute_reduction_pct'];g=result['area_change_pct']
    if r is None or s is None:
        return 'Percentage change is undefined because the baseline is zero. Compare the absolute values instead.'
    if r>1e-9 and s< -1e-9:
        return f'Intensity improves, but {quantity} increases. The reference-area expansion outweighs the intensity improvement in this accounting comparison.'
    if r< -1e-9 and s>1e-9:
        return f'Intensity worsens, but {quantity} decreases. The smaller reference area changes the interpretation.'
    if abs(s)<=1e-9 and r>1e-9:
        return f'Intensity improves, but {quantity} is unchanged. This improvement reflects the denominator alone.'
    if abs(s)<=1e-9 and r< -1e-9:
        return f'Intensity worsens, but {quantity} is unchanged. This change reflects the denominator alone.'
    if r>1e-9 and s>1e-9:
        return f'Both intensity and {quantity} decrease. The difference between the two percentage reductions reflects the change in reference area.'
    if r< -1e-9 and s< -1e-9:
        return f'Both intensity and {quantity} increase. A lower value would indicate lower calculated demand or emissions within the same boundary.'
    return result['classification']+'. Compare the annual and normalized values together.'

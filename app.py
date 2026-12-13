"""NEFA 3.0 — accessible, thesis-aligned building performance interpretation.
Run: streamlit run app.py
The user interface calculates custom comparisons live. Research views use frozen aggregates.
"""
import io, json, zipfile
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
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

# Release snapshot is embedded; no local nefa package or data folder is used.
import base64, csv
_EMBEDDED_SNAPSHOT = (
    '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'
    '4xma1qUKDJsfE698cDIQafrOa9Bhl+K+XVjTG6MxVDw2tHfjBoss243mLV2ax4hCuSu7t6/wG8mzd4oJga+F/Dh/dQFu76LXId13'
    'ca7p0ofbNs5FuzTzMqWLittRSECdRrtbjSPrsSwu52bbtfBv28VVKGTSmaL4L9G+qZOjtGydxXa2Rt7wiRA+NtRicqinr6ltQeNi'
    'w/cuUT3LsqC7UdDeaKJ/hru2qHaVi6Zbx2VKHJWxvdyJbG5c9aXGEih+sV0YAq0tYpieMD0uqQfbFjdyl5qp+Tsim+uMDD3V50zW'
    'mVDYKzt8zBgQkC9CatoHUJSGWjJtXZxDqofcWO57BemCKdQK4aheFUIbnXW/gpYyFAShDT8Ut4QIOevYTIGb0HifsTKPP1lc1E/G'
    '+M04vo+tV8TuacG0wxUjQq8hnrp1tgYW8hwN2bC0Xp0Tv0TCTBahtZYeHvfvPLZe4amlHld8dtHW4GMT2/Mv2SIe1z4sFgk58T8r'
    'na/gCKKo/5l271zUX8XG0uDE0iOwDB/SlwALVUrH1D8+nJO7oCyKU3UXuMeEwc//+Bf71axcgdK+SVcTWga94ophLoWcs3UygsdW'
    'OaOjv29iha18ujUvlres5+cExJSfKIA4FIiALlJCE2lu8pMxlEUKoQkqG8qcrNITWgtWzah7+KSUXmYnJBlDdIAks9Q92RBmzs7p'
    'Io7ZySUlN9mJVCXW2CmXmNvCsoSFK4ycwpkwUr+TkeYGI8X7M3KKZ8pI5RNypW9PSO3zcU67jpBqmZCzEMD0Ixj5eZTmHwUV9ECW'
    'BHFS7cv07J4NzlIo8xLVjJKcwu0sVxR1LeS1UnNOsmmqGxbrNiMpW2EkJTI0q1Gsp+ck2HnYerL66CZc5SFVQkK0K9QdEinydi6V'
    'ITwcFOQWtQ6KiDkHr04HHchRCUCqw5dAi2WuIpGCylrx6885UydLOyaqYOomT5WSKzRFTWhDtshSCRHAx0u6zNgJrAlh6TsJy24Q'
    'dtnWwlPLhJ3AmfKVTAio30FYOsm4aymUTonJ1wjMJhHjMSn1k7fRvg66w6smqc7Sqb5NXdzYSE3F9aedU9cf4X2oS9eoi/RH30ld'
    'l6W8PeFL1PXRzajLlLaaGwnuWirJbAg/bYWK2eHfrHPHXIRhwhSRFKWh5JrPYko7ARVCfCMRWyQDrhmdU3eytO9F3dUMaxBQQrFE'
    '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'
    'nEzC+4eNt2cJImuv8Dz25RP6q/ea0GEPdMWgKkV/JF5x2muVkt75u9dRkDvQ1rhwB1EMWVULBiNnWaoq4h/Nf1BLAwQUAAAACABH'
    'ao1d96TCurQDAADSBgAAOwAAAHJlc2VhcmNoL3JlcHJvZHVjdGlvbi9ORUZBX2Jvb3RzdHJhcF9hbmRfbWluaW1heF8wX3RvXzUu'
    'bG9nnVVNb+Q2DL37V/CYALOKRH1RxyIotkCRbZtF0UMQFLItzxj12KmsNJt/X2pmPEUXvXQHGEum9CiRfI9+iHN3SGtJGdr3klbQ'
    'XjnUShn4/MN3aB2kduh702OUqg9d9MlLFbyh2PbK0hCVY0BrqXNpIC/RDDIOUsWYWkydQsipW3LPnk3w6GAY08RvQcP94z389GPz'
    'GN/g158fP/EGZ6UBVNJoguC9pOb7adyP7ZR40RiFzf0yD9PYFdjn5fVl3bH3Esc59dBHvn59f0k86+ElLy8pl5FjsiglaK0MRxW0'
    '0ap5iIXD7sH74Kn55TX2Oc5lhfHIsL9SXu/apRy217s4z69xgnHucopruhvnkuZ1LO/wtuSVp7DtOAMu8PPi3SunOM57Ps4GGwis'
    'Jek50WRAy6BAGSIFRlnIfHNwgjOF0l2fDcf6Vg6/7wta0KQ1KOtUM6eY1xJrcpQz2gPJhqP4A240p9EgBr8D5b31npQxPA/Ca2O9'
    'szpYbVDdNsP4ha8VOSq4QU0YuJb4FUoLoyiEClUhUHC3TfqzBttyKibOPUOtY0oEHb6CGmG8UoqhPKLTt80pL90yl7xMEx99I/8N'
    'kULeNp/TlLoyLjN8/O0AKEk4ScF63qkESvQqnKYqWFKOpyJoxVYkJIsBmSYxtwxPG3tOid+s69W9Np5IcFJ1cE54QKIgBTYP4xTn'
    'TRDSkWX/V0HIQENySK6X0XUGedF2apBDa50nPdheO+t6g8l0RG3vvWGTb01yOvZOXgVhJF9Yb4JQwW2KOB+f0zr2aS4jp5pJi6gv'
    'C/PrMeWxYyNqJoMNgnNglXAaKJASOtR6nX8XSDmkfDz5OUG8E8FuGCnISonOuWBkYH1w3QxKBegCL/PT+JOJ8/oxLcdU8jurK30o'
    'y5SYcF0VJyrCbUBhdaWgRK6VrLJPH6S9rF4utN8cXTCSmcKNxDKOa81U4jOfLEuBdsClMW4HnoTSzBbpBFVaMiv8c/MpvW1Sf4d2'
    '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'
    'c2NNiCaXXxvxzGO9IfnNZq0eARQQlRKtdt7QPx72jLmsOZLlyCKj1vbxEPzqog5TXokVhxeXEuL54NyQfIBgJXCTId8S9SMZYXzh'
    'kvh0mC8dxkCFGI/eF5/zR0/6Z8aXYz7s8kznWBXmS2FJ9kUzMVacorP27n3IVyRpw3F1ZqhjDjW9FVJ61eerV/0VoaHfMdeq9tW5'
    'sdG0A/1dUZq4VW0jT1sAeUjyVirQEHy8ESz5l21koQPbSEYsBkcAnGwAvV7ITS0gWKRFUQUo9dAkR5oiF9VyHURFrnCt1LLIg6ip'
    '6CYAvuZmWaEcqnodUJ0AVAFWCbpWNpA4XHNT5rhkIn2cahHgtEDK4M9SZGDWQnsN1zeLeRXmUYJkFpXJ6D/PbMoqNxl4MZxhZgSZ'
    'ciEjnApw382JMGSS1ayqgS1OA5FJpSBPbfVlZksZJCHcRbka4H7KUBaae6CKpooEdt2BoLNdLCBIonrXwM0bmdYBIpZhk4UyDxaN'
    'SLt1IkJYIlRUSe0qgB/CNFUHMEhdHJKhgoqHQ8I2GPuwpKgfYPUheCMegTpUYZmGTyJuw+HbvfZ6MW/CB2P26ebaZI1D5jt5Ueeh'
    'ZTuIM+6QDbArVptZHWQVpo0I9PWgLPtiuDmwe53oO5oS2qOY/F8R+XEMUKKNF/l0idcFBV9UMrIIxERVFZXikCYokruKdJmzf5iS'
    'rpaZePE0oyCHSOef/9X/Oev/HINfI+NDudor30k+NxreOGkReTjiLGtrYL+iVVagQ9mO+KoBpJW/cTy2pODOVmNT0o4QBAl9Zy7q'
    'B4G6Hw6ojDUXuQNlpx2w9h2pZG555scCHQ0ufZ+G5PKrUKoiF3VNsD+afBmmxYOp2VfbQ6fstW/7TlSUa4uM6QrQ52SENstBxopH'
    '3wkVJZaFCq9//WVjODWJQGeKsv5O7dIF1+XluLuT2ubV7CcWsnuRyqiGiCWaRzlf77L3Gcnl78NUoWt4m/vA97dpHOO2ysOOgsKC'
    'WIT52gofpeLUUOZhzDdCvM3Cb23trbqQfkMKXDVpLV0COzRWBYsq1Hm0q45vt94EU/iSZAdxU6bacrWv+L3A8GGmcKb57IrLTr6h'
    'bVWM7nKUuYgNSly9x+RWY9/dwlJ0PZ8k6sUKhbva+qqViIrF8PCj2p3z1Xeqdpq2Si5kRVo6StSB9suGLVrb/zrbGvjS0eKeW0Jn'
    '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'
    'AAAZAAAAJgAAAHJlc2VhcmNoL3JlcHJvZHVjdGlvbi9yZXF1aXJlbWVudHMudHh0yyvNLajkKkjMS0ks5ipOzgRy8kpzkxK5AFBL'
    'AwQUAAAACABHao1dAZo+t0MGAADgDAAANwAAAHJlc2VhcmNoL3JlcHJvZHVjdGlvbi90aGVzaXNfcmVwbGFjZW1lbnRfcGFyYWdy'
    'YXBocy50ZXh9V02P2zYQve+v4MEBkkJS5C/ZPqRAEARogCYFsklzKbqgKUomQpEqSa3jFO1v7xtSsr2bpIesKYmceTPvzQzzhH3g'
    'rpVB1szJXnMhO2kCC/JLyFhjHfNDL9298lg6ea/ksWDvbGCcCdv1GgdZx5UpcKC4ecLeJxssHCSzuma826t2sINnVZkLbmpVcxyR'
    'X2BURU89d7x1vD8wZdirA++DdGxX3Hw4WsZ1K/eOKwFng8GHhoswcO1hgHfKJD/KNHqQBl5tA4yNdPSQcycB8sBNKz2DZ7bnXmo6'
    'xI2BkVwa6doTOyAGZ1s8qXAq2BtTy17iD7A5KazxwQ0iKGtY42wXPXInDuoeKXvLjThIT5Bf3f7OTkrqGs4YziiB89x8VqbNkTjp'
    'PNewwJMpIJ0vi9XijyfsqMKBNeoLzEXIBHW+Klab6Zv8C2gfo2cJfcE+wL88G/ZkgxkiqK5VAEgG4gQf4L1gt6obdOBGghB9IqdA'
    'N0Y0eo7O1Fd6/32PrIVRz2btnXpRzuKZ2eu7v0v1z4vXdz/9XM4y5i2b1fiMZ3enZvD7IB1sSodn3eAD+QdrFrj38LX3yHwBIQmu'
    'xaB5SpeJKNe7bL3bgvAgjQdbuep6Z+/JJn4hqaAADZw1ynWefQWvV854Z7Fxnm02a/zbZvPViiHAVu21ZIOJkedn21Hf3EH4xscs'
    'M8mdVmDanwzABKjySsaKNCn0UIPGvaSEQ5jBX6pEmX4IzPdSqEaJFNaRezjm91xpDhDFDSroNlCBULRv8dYwM3TwIUgBqAFSl0YY'
    'XtVpkxdOSkMZiCWCuokVcdYwaL5SMUk2Wr0cQ+KErAdk38mASh7j8GA5niVPJij4F5TfiB1JRrG+ffPry3e/JY0i3GbQqCUeJh3v'
    'ZTjCB5uXSdJZWZb/drM/F0k0xhrUhZFHihwoVMfdaarJCwtnK/HQIhr5/Onw/GmydAIpzzLsHyFP9QBmtHU8WHdiWnXEBNqbs/Uw'
    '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'
    'dml0eS5jc3ZQSwECFAMUAAAACABga4xdS2woqggEAAB9CQAAFgAAAAAAAAAAAAAApIEoIwAAZGF0YS9yZXBlYXRhYmlsaXR5LmNz'
    'dlBLAQIUAxQAAAAIAA1rjV1b/HGkGg0AAPAsAAARAAAAAAAAAAAAAACkgWQnAABkYXRhL3Jlc3VsdHMuanNvblBLAQIUAxQAAAAI'
    'AMVqjV2e5W5MfQcAAE8PAAATAAAAAAAAAAAAAACkga00AABkb2NzL01FVEhPRE9MT0dZLm1kUEsBAhQDFAAAAAgAR2qNXXbB0MXc'
    'AgAAwQQAADMAAAAAAAAAAAAAAKSBWzwAAHJlc2VhcmNoL3JlcHJvZHVjdGlvbi9ORUZBX2FyY2hpdmVfcmVwcm9kdWN0aW9uLmxv'
    'Z1BLAQIUAxQAAAAIAEdqjV33pMK6tAMAANIGAAA7AAAAAAAAAAAAAACkgYg/AAByZXNlYXJjaC9yZXByb2R1Y3Rpb24vTkVGQV9i'
    'b290c3RyYXBfYW5kX21pbmltYXhfMF90b181LmxvZ1BLAQIUAxQAAAAIAEdqjV34Dsh6Kg0AANgdAAA6AAAAAAAAAAAAAACkgZVD'
    'AAByZXNlYXJjaC9yZXByb2R1Y3Rpb24vTkVGQV9ib290c3RyYXBfYW5kX21pbmltYXhfMF90b181LnB5UEsBAhQDFAAAAAgAR2qN'
    'XVwTw1IHBQAAAAkAADMAAAAAAAAAAAAAAKSBF1EAAHJlc2VhcmNoL3JlcHJvZHVjdGlvbi9ORUZBX2ZvY3VzZWRfcmVwcm9kdWN0'
    'aW9uLmxvZ1BLAQIUAxQAAAAIAEdqjV3PAym+nhAAAKcqAAAyAAAAAAAAAAAAAACkgW9WAAByZXNlYXJjaC9yZXByb2R1Y3Rpb24v'
    'TkVGQV9mb2N1c2VkX3JlcHJvZHVjdGlvbi5weVBLAQIUAxQAAAAIAEdqjV3cbXmoGAMAADAFAAAsAAAAAAAAAAAAAACkgV1nAABy'
    'ZXNlYXJjaC9yZXByb2R1Y3Rpb24vTkVGQV9taW5pbWF4XzEwcGN0LmxvZ1BLAQIUAxQAAAAIAEdqjV0MSAaVbAsAAL4YAAArAAAA'
    'AAAAAAAAAACkgb9qAAByZXNlYXJjaC9yZXByb2R1Y3Rpb24vTkVGQV9taW5pbWF4XzEwcGN0LnB5UEsBAhQDFAAAAAgAR2qNXe/s'
    'jzl3CQAAcRQAADAAAAAAAAAAAAAAAKSBdHYAAHJlc2VhcmNoL3JlcHJvZHVjdGlvbi9ORUZBX3JlcHJvZHVjZV9hcmNoaXZlcy5w'
    'eVBLAQIUAxQAAAAIAEdqjV0jZ0nlfgUAAH8KAAAxAAAAAAAAAAAAAACkgTmAAAByZXNlYXJjaC9yZXByb2R1Y3Rpb24vTkVGQV90'
    'aHJlZV9pc3N1ZV9yZWNoZWNrLnB5UEsBAhQDFAAAAAgAR2qNXYQbSm5sAgAAYgUAADoAAAAAAAAAAAAAAKSBBoYAAHJlc2VhcmNo'
    'L3JlcHJvZHVjdGlvbi9ORUZBX3RocmVlX2lzc3VlX3JlY2hlY2tfcmVzdWx0cy50eHRQSwECFAMUAAAACABHao1d3B+ARWUHAACo'
    'DgAAIAAAAAAAAAAAAAAApIHKiAAAcmVzZWFyY2gvcmVwcm9kdWN0aW9uL1JFQURNRS50eHRQSwECFAMUAAAACAANa41ddsHQxdwC'
    'AADBBAAALQAAAAAAAAAAAAAApIFtkAAAcmVzZWFyY2gvcmVwcm9kdWN0aW9uL1YzX21haW5fcmF3X3JlY2hlY2subG9nUEsBAhQD'
    'FAAAAAgAR2qNXVjVf+0ZAAAAGQAAACYAAAAAAAAAAAAAAKSBlJMAAHJlc2VhcmNoL3JlcHJvZHVjdGlvbi9yZXF1aXJlbWVudHMu'
    'dHh0UEsBAhQDFAAAAAgAR2qNXQGaPrdDBgAA4AwAADcAAAAAAAAAAAAAAKSB8ZMAAHJlc2VhcmNoL3JlcHJvZHVjdGlvbi90aGVz'
    'aXNfcmVwbGFjZW1lbnRfcGFyYWdyYXBocy50ZXhQSwUGAAAAAB4AHgCkCQAAiZoAAAAA'
)
with zipfile.ZipFile(io.BytesIO(base64.b64decode(_EMBEDDED_SNAPSHOT))) as _archive:
    _files = {name: _archive.read(name) for name in _archive.namelist()}

def file_bytes(name):
    return _files[name]

def load_json(name):
    return json.loads(file_bytes('data/'+name))

def case_rows():
    rows = list(csv.DictReader(io.StringIO(file_bytes('data/la_salle_verified.csv').decode('utf-8'))))
    for row in rows:
        for key in row.keys()-{'scenario','name','energy_class','source'}:
            row[key]=float(row[key])
    return rows

def export_json(payload):
    return json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False).encode('utf-8')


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
def readcsv(name):return pd.read_csv(io.BytesIO(file_bytes('data/'+name)))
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
        st.markdown('### The normalization identity');st.latex(r'I=E/A,\quad S=1-E_1/E_0,\quad r=1-I_1/I_0,\quad g=A_1/A_0-1');st.latex(r'S=r-g+rg,\quad r-S=g(1-r),\quad r_{\mathrm{crit}}=g/(1+g)');st.write('Positive reduction means the quantity decreases. Percent change is undefined at a zero baseline. Area must be strictly positive. A fixed-reference-area indicator simply rescales annual energy. The identity does not establish a causal or physical energy-saving mechanism.');st.latex(r'C=S_{\mathrm{env}}/V_{\mathrm{gross}},\qquad H_{ve}\approx\dot V/3');st.markdown('### Assessment boundaries');st.markdown(file_bytes('docs/METHODOLOGY.md').decode('utf-8'))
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
            st.download_button(desc,file_bytes('data/'+name),name,'application/json' if name.endswith('.json') else 'text/csv',key='dl_'+name,use_container_width=True)
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
            for path, content in _files.items():
                if path.startswith('research/reproduction/'):
                    z.writestr(path.rsplit('/',1)[-1],content)
        st.download_button('Research reproduction scripts and logs (ZIP)',buf.getvalue(),'NEFA_reproduction.zip','application/zip',key='dl_repro',use_container_width=True)
        st.download_button('Validation and release report',file_bytes('VALIDATION_REPORT.md'),'VALIDATION_REPORT.md','text/markdown',key='dl_validation',use_container_width=True)

st.sidebar.markdown('## NEFA\n**Building performance**');st.sidebar.caption('Normalized Energy and Floor-Area Framework · 3.0')
page=st.sidebar.radio('Navigate',NAV,key='nav',label_visibility='collapsed')
st.sidebar.divider();st.sidebar.caption('Academic research companion\n\nGhazaleh Ghanbari · University of Genova');st.sidebar.caption('Calculated quantities, not certification or measured performance.')
{NAV[0]:home,NAV[1]:calculator,NAV[2]:lasalle,NAV[3]:research,NAV[4]:methods}[page]()
st.divider();st.caption(DISCLAIMER+'  |  NEFA 3.0 · Standalone deployment fix · December 2026')

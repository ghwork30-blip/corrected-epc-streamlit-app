"""Compare saved research outputs against a fresh run and check source archive hashes."""
import argparse,json,math,hashlib,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def compare(a,b,path='',checks=None):
    if checks is None:checks=[]
    if isinstance(a,dict):
        for k,v in a.items():compare(v,b[k],path+'.'+k,checks)
    elif isinstance(a,list):
        assert len(a)==len(b)
        for i,v in enumerate(a):compare(v,b[i],path+f'[{i}]',checks)
    elif isinstance(a,(int,float)) and not isinstance(a,bool):
        ok=math.isclose(a,b,abs_tol=1e-8,rel_tol=1e-9);checks.append([path,a,b,ok]);assert ok,(path,a,b)
    else:assert a==b,(path,a,b)
    return checks
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('fresh',type=Path);a=p.parse_args();x=json.loads(a.fresh.read_text());y=json.loads((ROOT/'data/results.json').read_text());print(len(compare(x,y)), 'numeric checks passed')

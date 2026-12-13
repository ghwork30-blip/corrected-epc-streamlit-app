import json,csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'; ASSETS=ROOT/'assets'
def load_json(name):return json.loads((DATA/name).read_text(encoding='utf-8'))
def load_csv(name):
    with (DATA/name).open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
def case_rows():
    rows=load_csv('la_salle_verified.csv')
    for row in rows:
        for key in row.keys()-{'scenario','name','energy_class','source'}:row[key]=float(row[key])
    return rows

def export_json(payload):return json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False).encode('utf-8')

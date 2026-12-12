"""Real integration test: skipped only if Streamlit is not installed."""
import pytest
st=pytest.importorskip('streamlit')
from streamlit.testing.v1 import AppTest
from pathlib import Path
APP=Path(__file__).resolve().parents[1]/'app.py'
PAGES=['Overview','La Salle Case Study','Architectural Geometry','EPC Interpretation and NEFA','Milan Residential Benchmarking','Manchester EPC Assessment Consistency','Energy and Operational Carbon','Sensitivity Analysis','Data and Downloads','Scientific Methodology and References']
@pytest.mark.parametrize('page',PAGES)
def test_page(page):
    a=AppTest.from_file(str(APP),default_timeout=30).run()
    assert not a.exception
    a.sidebar.radio[0].set_value(page).run()
    assert not a.exception

def test_custom_and_reference():
    a=AppTest.from_file(str(APP),default_timeout=30).run()
    a.sidebar.radio[0].set_value('EPC Interpretation and NEFA').run()
    a.radio(key='epc_mode').set_value('Custom building').run()
    assert not a.exception
    a.selectbox(key='epc_method').set_value('Custom').run()
    assert not a.exception

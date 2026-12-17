from io import BytesIO
import json
import pytest
from openpyxl import load_workbook
from io_model import simulate,ModelError
from io_model.exporters import json_bytes,excel_bytes,template
from io_model.loaders import read_dataset
from io_model.pdf_report import pdf_bytes
from io_model.charts import render_charts

def test_T20_json(table):
    r=simulate(table,"plan_3_2")
    assert simulate(json.loads(json_bytes(r)))==r

def test_template(table):
    restored=read_dataset(template(table),"file.xlsx")
    assert restored==table
    assert simulate(restored,"plan_3_2")==simulate(table,"plan_3_2")

def test_template_other_modes(coeff,history):
    for d in [coeff,history]:
        assert read_dataset(template(d),"file.xlsx")==d

@pytest.mark.parametrize("issue",["empty","order","missing"])
@pytest.mark.parametrize("vi",[True,False])
def test_reject_xlsx(table,issue,vi):
    wb=load_workbook(BytesIO(template(table,vietnamese=vi)))
    z="Giao dịch trung gian" if vi else "Z"
    if issue=="empty":
        wb[z]["C2"]=None
    elif issue=="order":
        wb[z]["C1"]="N1"
    else:
        del wb["Kỳ cơ sở" if vi else "Base"]
    out=BytesIO()
    wb.save(out)
    with pytest.raises(ModelError):
        read_dataset(out.getvalue(),"x.xlsx")

def test_exports(table,coeff,history):
    for d in (table,coeff,history):
        r=simulate(d,"plan_3_2" if d==table else None)
        wb=load_workbook(BytesIO(excel_bytes(r)))
        assert set(["Input","Diagnostics","Plan_IO","Round_Effects","Comparison","A","L"])<=set(wb.sheetnames)
        assert wb["Plan_IO"]["B2"].value==pytest.approx(r["scenario"]["Z1"][0][0])
        assert pdf_bytes(r).startswith(b"%PDF")
        figs=render_charts(r)
        assert {"levels","changes","A","L","rounds","columns","multipliers"}<=set(figs)
        if d==table:
            assert {"D","shares","cost"}<=set(figs)
            assert {"H","D","Cost_Analysis"}<=set(wb.sheetnames)

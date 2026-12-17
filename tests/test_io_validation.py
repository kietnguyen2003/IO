import pytest
import numpy as np
from io_model import simulate, ModelError

@pytest.mark.parametrize("v",[None,True,"10%",float("nan"),float("inf"),-1])
def test_T01_cell(table,v):
    table["Z"][0][2] = v
    with pytest.raises(ModelError,match=r"Z\[1,3\]"):
        simulate(table)

def test_T02_size(table):
    table["Z"] = [row[:-1] for row in table["Z"]]
    with pytest.raises(ModelError,match="ERR_SCHEMA"):
        simulate(table)

def test_T03_zero(table):
    table["X0"][1] = 0
    with pytest.raises(ModelError,match="ERR_ZERO_BASE_OUTPUT"):
        simulate(table)

@pytest.mark.parametrize("field,code",[("B0","ERR_IO_ROW"),("imports","ERR_IO_COL")])
def test_T04_T05_balance(table,field,code):
    (table if field=="B0" else table["costs"])[field][1] += 1
    with pytest.raises(ModelError,match=code) as err:
        simulate(table)
    assert err.value.details[0]["Ngành / mục"]=="N2"

def test_T17_final(table):
    table["F0"][1][1]+=1
    with pytest.raises(ModelError,match="F0"):
        simulate(table)

def test_T18_D_undefined(table):
    for row in table["F0"]:
        row[0]+=row[2]
        row[2]=0
    r = simulate(table)
    assert all(row[2] is None for row in r["matrices"]["D"])
    with pytest.raises(ModelError,match="ERR_D_INCOMPATIBLE"):
        simulate(table,dict(demand_mode="T1",T1=[210,100,0]))

def test_T19_axis(table):
    assert simulate(table)["matrices"]["A"][2][1]==.1
    table["Z"] = np.array(table["Z"]).T.tolist()
    with pytest.raises(ModelError,match="ERR_IO_ROW"):
        simulate(table)

def test_cost_missing(table):
    del table["costs"]["profits"]
    with pytest.raises(ModelError,match="ERR_COST_INCOMPLETE"):
        simulate(table)

def test_metadata(table):
    del table["meta"]["price_basis"]
    with pytest.raises(ModelError,match="ERR_UNIT"):
        simulate(table)

def test_direct_H_D(table):
    m = simulate(table)["matrices"]
    d = dict(mode="coefficients",meta=table["meta"],sectors=table["sectors"],B0=table["B0"],
             A=m["A"],D=m["D"],H=m["H"],T0=[150,100,60])
    np.testing.assert_allclose(simulate(d)["base"]["HX0"],[30,55,35,30,160])
    d["T0"][0]+=1
    with pytest.raises(ModelError,match="ERR_D_INCOMPATIBLE"):
        simulate(d)

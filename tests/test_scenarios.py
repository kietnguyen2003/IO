import pytest
import numpy as np
from io_model import simulate, ModelError

def test_T10_signed(table):
    b = simulate(table,dict(demand_mode="delta_B",delta_B=[-5,3,0]))["scenario"]
    assert b["B1"]==[145,133,30]
    assert min(b["delta_X"])<0<max(b["delta_X"])

def test_T11_negative(table):
    with pytest.raises(ModelError,match="B1"):
        simulate(table,dict(demand_mode="delta_B",delta_B=[0,0,-31]))

@pytest.mark.parametrize("extra",[dict(keep_D=True),dict(demand_mode="T1",T1=[200,120,60])])
def test_T12_lock(table,extra):
    with pytest.raises(ModelError,match="ERR_D_INCOMPATIBLE"):
        simulate(table,{**table["scenarios"][0],**extra})

def test_T16_capacity(table):
    table["capacity"]=[210,300,0]
    r=simulate(table,"plan_3_2")
    assert r["capacity"]["exceeded"]==[True,False,True]
    assert r["capacity"]["utilization"][2] is None
    assert sum(w["code"]=="WARN_CAPACITY" for w in r["warnings"])==2

def test_fixed(table):
    r=simulate(table,dict(demand_mode="T1",T1=[200,100,60]))
    np.testing.assert_allclose(r["scenario"]["B1"],[175,150,35])
    simulate(table,dict(demand_mode="B1",B1=[175,150,35],keep_D=True))

def test_new_F1(table):
    F=[[100,50,30],[100,30,20],[20,20,10]]
    assert simulate(table,dict(demand_mode="F1",F1=F))["scenario"]["B1"]==[180,150,50]

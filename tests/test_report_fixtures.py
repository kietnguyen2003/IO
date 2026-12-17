import numpy as np
from numpy.testing import assert_allclose as close
from io_model import simulate

def test_31(table):
    r = simulate(table)
    m,a = r["matrices"],r["base"]
    close(m["A"],[[.1,.1,.1],[.1,.15,.2],[.15,.1,.2]])
    close(m["H"],[[.05,.1,0],[.1,.075,.2],[.05,.075,.1],[.05,.05,.1],[.4,.35,.1]])
    close(m["mu"],[.05,.1,0])
    close(m["g"],[.60,.55,.50])
    close(m["D"],[[.5,.5,5/12],[.4,.4,.5],[.1,.1,1/12]])
    close(a["T0"],[150,100,60])
    close(np.array(m["D"])@a["T0"],a["B0"])
    close(r["diagnostics"]["column_sums_A"],[.35,.35,.50])
    close(np.linalg.det(m["M"]),.56925)
    close(a["X0"],[200,200,100])
    close(a["intermediate_demand0"],[50,70,70])
    close([a["U0"],a["V0"]],[30,280])
    close(a["HX0"],[30,55,35,30,160])

def test_T13_32(table):
    r = simulate(table,"plan_3_2")
    b = r["scenario"]
    close(r["matrices"]["L"],np.array([[2640,360,420],[440,2820,760],[550,420,3020]])/2277)
    close(b["X1"],[241.6337,237.2420,137.4616],atol=1e-4,rtol=0)
    close(b["delta_X"],[41.6337,37.2420,37.4616],atol=1e-4)
    close(b["delta_B"],[30,20,20])
    close([b["U1"],b["V1"],b["delta_U"],b["delta_V"]],[35.8059,344.1941,5.8059,64.1941],atol=1e-4)
    close([b["Z1"][0][1],b["Z1"][2][0]],[23.7242,36.2451],atol=1e-4)
    close(np.sum(b["Z1"],axis=0)+np.sum(b["Y1"],axis=0),b["X1"])
    close(np.sum(b["Z1"],axis=1)+b["B1"],b["X1"])
    close(sum(b["delta_X"]),116.3373,atol=1e-4)
    close(sum(b["B1"]),380)
    assert r["diagnostics"]["max_abs_residual"]<1e-10

def test_T14_33(coeff):
    r = simulate(coeff)
    a = r["base"]
    close(a["X0"],[24.0625,22.3958333333,22.65625])
    close(a["intermediate_demand0"],[16.0625,16.3958333333,13.65625])
    assert a["U0"] is a["V0"] is r["matrices"]["H"] is r["matrices"]["D"] is None
    assert r["diagnostics"]["base_balanced"] is None

def test_T15_1989(history):
    r = simulate(history)
    a,m = r["base"],r["matrices"]
    close(a["X0"],[21971,14837,2292,4050,1227,7586])
    close([sum(a["X0"]),np.sum(a["Z0"]),sum(a["B0"]),a["U0"],a["V0"]],[51963,18089,33874,9567,24307])
    close(a["intermediate_demand0"],[11346,4070,215,610,398,1450])
    close([m["A"][0][0],m["A"][0][2]],[6036/21971,1184/2292])
    assert m["H"] is None and a["Y0"] is None
    assert any(w["code"]=="WARN_HISTORY" for w in r["warnings"])

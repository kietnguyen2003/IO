import numpy as np
import pytest
from io_model import simulate, ModelError

@pytest.mark.parametrize("x,y,code",[
    (1,10,"ERR_SINGULAR_INCONSISTENT"), # T06
    (1,0,"ERR_SINGULAR_MULTIPLE"),     # T07
    (1.2,10,"ERR_NEGATIVE_SOLUTION")]) # T08
def test_singular_or_negative(coeff,x,y,code):
    coeff.update(A=[[x]],B0=[y],sectors=coeff["sectors"][:1])
    with pytest.raises(ModelError,match=code):
        simulate(coeff)

def test_T09_column_not_necessary(coeff):
    coeff.update(A=[[0,1.1],[0,0]], B0=[1,2],sectors=coeff["sectors"][:2])
    r = simulate(coeff)
    np.testing.assert_allclose(r["base"]["X0"],[3.2,2])
    assert any(w["code"]=="WARN_COLUMN_SUFF" for w in r["warnings"])

def test_condition(coeff):
    coeff["A"] = np.diag([0,1-1e-11,0]).tolist()
    assert any(w["code"]=="WARN_CONDITION" for w in simulate(coeff)["warnings"])

def test_arbitrary_n(coeff):
    n = 53
    coeff.update(A=(np.eye(n)*.2).tolist(),B0=[2]*n,
                 sectors=[dict(id=str(i),name=f"Ngành {i}") for i in range(n)])
    np.testing.assert_allclose(simulate(coeff)["base"]["X0"],[2.5]*n)

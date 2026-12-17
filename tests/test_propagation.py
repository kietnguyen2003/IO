import numpy as np
from io_model import simulate
from io_model.propagation import simulate_rounds

def test_rounds(table):
    r=simulate(table,"plan_3_2")
    trace=r["propagation"]["rounds"]
    np.testing.assert_allclose(trace[0]["term"],[30,20,20])
    np.testing.assert_allclose(trace[1]["term"],[7,10,10.5])
    np.testing.assert_allclose(trace[-1]["cumulative"],r["scenario"]["delta_X_via_L"],atol=1e-8)

def test_nonconvergence():
    assert not simulate_rounds(np.array([[1.1]]),np.ones(1))["available"]
    assert not simulate_rounds(np.array([[.99]]),np.ones(1),max_rounds=2)["converged"]

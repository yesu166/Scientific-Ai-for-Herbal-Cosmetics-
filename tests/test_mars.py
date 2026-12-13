import numpy as np
from src.mars import MARSRegressor

def test_piecewise_signal():
    rng=np.random.default_rng(42)
    X=rng.uniform(0,1,(300,2))
    y=2+5*np.maximum(0,X[:,0]-.4)-3*np.maximum(0,.7-X[:,1])+rng.normal(0,.08,300)
    m=MARSRegressor(max_terms=8).fit(X[:240],y[:240])
    pred=m.predict(X[240:])
    assert np.sqrt(np.mean((y[240:]-pred)**2)) < .35

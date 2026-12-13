"""Transparent educational MARS implementation: forward hinge construction, interaction terms and backward GCV pruning."""
from dataclasses import dataclass
import numpy as np
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.linear_model import LinearRegression
from sklearn.utils.validation import check_X_y, check_array, check_is_fitted

@dataclass(frozen=True)
class Basis:
    feature: int
    knot: float
    direction: int
    parent: object = None

class MARSRegressor(BaseEstimator, RegressorMixin):
    def __init__(self, max_terms=12, max_interaction=1, penalty=3.0,
                 knot_quantiles=(.1,.2,.3,.4,.5,.6,.7,.8,.9),
                 min_samples_leaf=8):
        self.max_terms=max_terms
        self.max_interaction=max_interaction
        self.penalty=penalty
        self.knot_quantiles=knot_quantiles
        self.min_samples_leaf=min_samples_leaf

    @staticmethod
    def hinge(x,knot,direction):
        return np.maximum(0.,direction*(x-knot))

    def _matrix(self,X,terms):
        cols=[]
        for t in terms:
            b=self.hinge(X[:,t.feature],t.knot,t.direction)
            if t.parent is not None:
                b=b*self.hinge(X[:,t.parent.feature],t.parent.knot,t.parent.direction)
            cols.append(b)
        return np.column_stack(cols) if cols else np.empty((len(X),0))

    def _linear(self,X,y,terms):
        A=np.column_stack([np.ones(len(X)),self._matrix(X,terms)])
        model=LinearRegression(fit_intercept=False).fit(A,y)
        pred=model.predict(A)
        return model,pred,float(np.sum((y-pred)**2))

    def _gcv(self,rss,n,k):
        edf=k+1
        den=max(1e-8,1-self.penalty*edf/n)
        return (rss/n)/(den*den)

    def fit(self,X,y):
        X,y=check_X_y(X,y,y_numeric=True,ensure_min_samples=10)
        n,p=X.shape
        self.n_features_in_=p
        terms=[]
        _,_,rss=self._linear(X,y,terms)
        score=self._gcv(rss,n,0)
        # Forward pass: add mirrored hinge pairs at candidate knots.
        while len(terms)+2 <= self.max_terms:
            best_pair=None; best_score=score
            parents=[None]+[t for t in terms if (1 if t.parent is None else 2)<self.max_interaction]
            for j in range(p):
                vals=np.unique(X[:,j])
                if len(vals)<4: continue
                for knot in np.unique(np.quantile(vals,self.knot_quantiles)):
                    left=np.sum(X[:,j]<knot); right=np.sum(X[:,j]>knot)
                    if min(left,right)<self.min_samples_leaf: continue
                    for parent in parents:
                        pair=[Basis(j,float(knot),1,parent),Basis(j,float(knot),-1,parent)]
                        _,_,trial_rss=self._linear(X,y,terms+pair)
                        trial_score=self._gcv(trial_rss,n,len(terms)+2)
                        if trial_score < best_score-1e-12:
                            best_score=trial_score; best_pair=pair
            if best_pair is None: break
            terms.extend(best_pair); score=best_score
        # Backward pruning: remove one basis term whenever GCV improves.
        while terms:
            best=None; best_score=self._gcv(rss,n,len(terms))
            for i in range(len(terms)):
                trial=terms[:i]+terms[i+1:]
                _,_,trial_rss=self._linear(X,y,trial)
                trial_score=self._gcv(trial_rss,n,len(trial))
                if trial_score < best_score-1e-12:
                    best_score=trial_score; best=trial
            if best is None: break
            terms=best
            _,_,rss=self._linear(X,y,terms)
        self.basis_=terms
        self.linear_model_,self.fitted_values_,self.rss_=self._linear(X,y,terms)
        self.gcv_=self._gcv(self.rss_,n,len(terms))
        self.n_terms_=len(terms)
        return self

    def predict(self,X):
        check_is_fitted(self,"linear_model_")
        X=check_array(X)
        if X.shape[1]!=self.n_features_in_: raise ValueError("Feature count mismatch")
        return self.linear_model_.predict(np.column_stack([np.ones(len(X)),self._matrix(X,self.basis_)]))

    def basis_summary(self,feature_names=None):
        check_is_fitted(self,"basis_")
        names=feature_names or [f"x{i}" for i in range(self.n_features_in_)]
        return [{"term":i+1,"feature":names[t.feature],"knot":t.knot,
                 "direction":"right" if t.direction==1 else "left",
                 "interaction":t.parent is not None} for i,t in enumerate(self.basis_)]

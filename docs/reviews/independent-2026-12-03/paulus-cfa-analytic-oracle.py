"""Known-population reflective CFA controls from the six-factor specification."""
import json
from itertools import product
from math import log, sqrt

FACETS = ("ideas", "information", "experience", "problems", "needs", "gains")
FACET_SIZE = 5
N = 181
ITEMS = [f"{f}_{i+1}" for f,i in product(FACETS,range(FACET_SIZE))]
FACET_LOADINGS = [[.57 + .052*i + .013*j for i in range(FACET_SIZE)] for j in range(len(FACETS))]
LOADINGS = [v for block in FACET_LOADINGS for v in block]
LATENT_COMMON_VECTOR = [.20,.30,-.25,.35,.45,.50]
PHI = [[1. if i==j else x*y for j,y in enumerate(LATENT_COMMON_VECTOR)]
       for i,x in enumerate(LATENT_COMMON_VECTOR)]
UNIQUENESS = [1-v*v for v in LOADINGS]
COVARIANCE = [[1. if i==j else x*y*PHI[i//FACET_SIZE][j//FACET_SIZE]
               for j,y in enumerate(LOADINGS)] for i,x in enumerate(LOADINGS)]
SCALES = [.25*(2**(i%7)) for i in range(len(ITEMS))]
SCALED_COVARIANCE = [[v*SCALES[i]*SCALES[j] for j,v in enumerate(row)] for i,row in enumerate(COVARIANCE)]

def negative_log_det(matrix):
    lower=[[0.]*len(matrix) for _ in matrix]
    for i, row in enumerate(matrix):
        for j in range(i+1):
            d=row[j]-sum(lower[i][k]*lower[j][k] for k in range(j))
            lower[i][j]=(sqrt(d) if i==j else d/lower[j][j])
    return -2*sum(log(row[i]) for i,row in enumerate(lower))

DF = len(ITEMS)*(len(ITEMS)+1)//2 - (2*len(ITEMS) + len(FACETS)*(len(FACETS)-1)//2)
BASE_DF = len(ITEMS)*(len(ITEMS)-1)//2
BASE_CHI_SQUARE = (N-1)*negative_log_det(COVARIANCE)
RELIABILITY = {}
for i,(facet,loads) in enumerate(zip(FACETS,FACET_LOADINGS,strict=True)):
    ave = sum(v*v for v in loads)/len(loads)
    cr = sum(loads)**2/(sum(loads)**2+sum(1-v*v for v in loads))
    RELIABILITY[facet] = dict(ave=ave, cr=cr, largest_latent_r2=max(v*v for j,v in enumerate(PHI[i]) if j!=i))

assert DF==390 and BASE_DF==435 and BASE_CHI_SQUARE>BASE_DF
assert max(abs(COVARIANCE[i][i]-1) for i in range(len(ITEMS)))==0
EXPECTED = dict(n=N, item_count=len(ITEMS), loadings=dict(zip(ITEMS,LOADINGS)),
                standardized_uniqueness=dict(zip(ITEMS,UNIQUENESS)), phi=PHI,
                normal_theory_ml_discrepancy=0., chi_square=0., degrees_of_freedom=DF,
                independence_df=BASE_DF, independence_chi_square=BASE_CHI_SQUARE,
                rmsea=0., srmr=0., cfi=1., discriminant_and_reliability=RELIABILITY)
if __name__=="__main__":
    print(json.dumps(EXPECTED,indent=2))

"""Finite scenario census and paired bootstrap transforms. Standard library only."""
import csv,math,itertools,bisect
from pathlib import Path
from fractions import Fraction as F
root=Path(__file__).resolve().parent
def read(n):
    with (root/'inputs'/f'{n}.csv').open() as f:return list(csv.DictReader(f))
def write(n,r):
    with (root/'results'/f'{n}.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=r[0]);w.writeheader();w.writerows(r)
def dist(x):
    d=[[0]]+[[] for _ in x]
    for i,a in enumerate(x):
        for j in range(i,-1,-1): d[j+1].extend(s+a for s in d[j])
    for y in d:y.sort()
    return d
def census(x,ks):
    left,right=dist(x[:len(x)//2]),dist(x[len(x)//2:])
    for k in ks:
        lo=eq=n=0
        for i,v in enumerate(left):
            if not 0<=k-i<len(right):continue
            u=right[k-i];n+=len(v)*len(u)
            for a in v:
                b=bisect.bisect_left(u,-a);lo+=b;eq+=bisect.bisect_right(u,-a)-b
        assert n==math.comb(len(x),k)
        yield k,n,lo,eq,n-lo-eq
def quant(v,p):
    x=sorted(v);t=p*(len(x)-1);i=int(t)
    return x[i]+(t-i)*(x[i+1]-x[i])
def main():
    for k,n,l,e,h in census([-3,0,1,1,2,-1],range(1,7)):
        z=list(map(sum,itertools.combinations([-3,0,1,1,2,-1],k)))
        assert (l,e,h)==(sum(a<0 for a in z),z.count(0),sum(a>0 for a in z))
    p=[(int(r['actual']),int(r['code']),int(r['review']),r['org']) for r in read('projects') if int(r['code'])>0]
    assert len(p)==36
    rows=[];org=[]
    for g,d in [(10,10),(20,10),(30,0),(30,10),(30,20),(30,30),(30,40),(50,10)]:
        for target in [0,2]:
            # hours saved minus target share of baseline, scaled to integer units
            x=[a*g*100-(b*d+t*target)*(100+g) for t,a,b,_ in p]
            pct=target+sum(x)/((100+g)*sum(t for t,*_ in p))
            assert abs(float(sum(F(a*g,100+g)*100-b*d for t,a,b,_ in p)/sum(t for t,*_ in p))-pct)<1e-10
            for k,n,l,e,h in census(x,[1,5,10,20,30,36]):
                rows.append(dict(gain_pct=g,review_growth_pct=d,target_pct=target,projects=k,portfolios=n,below=l,equal=e,above=h,below_pct=100*l/n,all36_saving_pct=pct))
            if target==0:
                for omit in ['?','A','B','C','D']:
                    q=[a for a in p if a[3]!=omit]
                    org.append(dict(gain=g,review_growth=d,omitted=omit,n=len(q),saving_pct=sum(a*g*100/(100+g)-b*d for t,a,b,_ in q)/sum(t for t,*_ in q)))
    write('portfolios',rows);write('omissions',org)
if __name__=='__main__':main()

"""Python 3.10+ standard library. Run inside model_checks. All bundled rows are de-identified numeric extracts."""
import csv,math
from pathlib import Path
from statistics import median
root=Path(__file__).resolve().parent
def read(name):
    with (root/name).open() as f:
        return [tuple(map(float,row)) for row in list(csv.reader(f))[1:]]
def check(x,y):
    if not math.isclose(x,y,abs_tol=1e-8,rel_tol=1e-10):raise ValueError((x,y))
def revise(H,g,s,b,d,F):
    if not all(math.isfinite(z) for z in [H,g,s,b,d,F]) or H<=0 or g<=-1 or min(s,b,F)<0 or s+b>1 or d< -1: raise ValueError('incompatible inputs')
    gross=H*s*g/(1+g)
    return H-gross+H*b*d+F,(gross-F)/(H*b) if b else None
def midpoint(P,R,Y):
    delta=abs(R-Y)-abs(P-Y)
    check(delta*(abs(R-Y)+abs(P-Y)),(R-P)*(R+P-2*Y))
    return delta
def calibration(X,Y):
    pairs=sorted((y/x,x) for x,y in zip(X,Y))
    cumulative=0
    for m,w in pairs:
        cumulative+=w
        if cumulative>=sum(X)/2:break
    loss=lambda c:sum(abs(c*x-y) for x,y in zip(X,Y))
    check(loss(m),min(loss(c) for c,w in pairs))
    return sum(Y)/sum(X),m
def main():
    H=100;g=.30;s=.2
    for b,d,F in [(0,0,0),(.1,.2,0),(.1,.2,3),(.1,6/13,0),(.8,3/52,0)]:
        r,t=revise(H,g,s,b,d,F)
        check(r,80+20/1.3+100*b*d+F)
        print(f'Hb={H*b:.0f} d={d:.6%} F={F} revised={r:.6f}')
    for p,r,y in [(100,100,110),(100,98,99),(100,102,104),(100,102,99),(100,95,96)]:midpoint(p,r,y)
    check(revise(100,-.2,1,0,0,0)[0],125)
    check(revise(100,0,0,.1,-1,10)[1],-1)
    rows=read('components.csv')
    h,a,b=map(lambda z:sum(z)/60,zip(*rows))
    check(len(rows),36)
    gross=a*3/13
    print(f'CESAW H={h:.4f}, code={a:.4f}, review={b:.4f}, gross={gross:.4f}, reduction={gross/h:.6%}')
    for affected in (b,h-a):
        t=gross/affected;check(revise(h,.3,a/h,affected/h,t,0)[0],h)
        print(f'CESAW Hb={affected:.4f}, break-even={t:.6%}')
    for name,n,k in [('early',127,53),('late',388,174)]:
        rows=read(name+'.csv');check(len(rows),n)
        err=[midpoint(p,r,y) for p,r,y in rows]
        check(sum(v<0 for v in err),k)
        print(name,n,'closer',k,'farther',sum(v>0 for v in err),'delta MAE (min)',round(sum(err)/n,6))
    p,q,y=zip(*read('calibration.csv'))
    for X,a,b in [(p,1.1751756924348904,1.042857142857143),(q,1.5528495994173344,1.3909090909090909)]:
        t,l=calibration(X,y);check(t,a);check(l,b)
        print('P' if X is p else 'Q','total factor',round(t,8),'task factor',round(l,8))
if __name__=='__main__':main()

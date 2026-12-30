"""Recompute the main comparisons offline with Python's standard library."""
from pathlib import Path
import csv,os,statistics
from collections import defaultdict
os.chdir(Path(__file__).parent)
def read(n):
    with open('results/'+n+'.csv') as f:return list(csv.DictReader(f))
a=read('inventory');assert sum(int(x['total']) for x in a)==361296
assert sum(int(x['total']) for x in a if '2025-04'<=x['month']<'2026-03')==260200
m=[z for z in read('monthly') if z['h']=='48' and z['k']=='20']
p=read('predictions')
assert len(set(z['id'] for z in p))==len(p)==63547
assert len(m)==11
for row in m:
    q=[z for z in p if z['month']==row['month']]
    assert len(q)==int(row['n'])
    for i,rule in enumerate(['history','reviews']):
        errors=defaultdict(float);sq=0
        for z in q:
            err=float(z[rule])-int(z['merged']=='True')
            errors[z['repo_id']]+=err
            sq+=err**2
        for k,v in [('b',sq/len(q)),('repo',100*sum(map(abs,errors.values()))/len(q)),('abs',abs(sum(errors.values())))]:
            assert abs(float(row[k+str(i)])-v)<1e-5
def change(row,key):return float(row[key+'1'])-float(row[key+'0'])
changes=[change(z,'abs') for z in m]
with open('results/omissions.csv','w') as f:
    w=csv.writer(f);w.writerow(['omitted','change_in_monthly_mae'])
    for z,v in zip(m,changes):w.writerow([z['month'],(sum(changes)-v)/10])
assert sum(x>0 for x in changes)==8
assert all(change(z,'b')<0 and change(z,'repo')<0 for z in m)
print('PASS | 63,547 PRs, 11 months. Mean change',statistics.mean(changes),'without February',statistics.mean(changes[:-1]))
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="930" height="474" viewBox="0 0 930 474"><rect width="930" height="474" fill="white"/><g font-family="sans-serif" fill="#152e48" font-size="15">']
def label(x,y,t,size=15):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}">{t}</text>')
label(12,27,'Effect of including early review events on forecast error',22)
label(12,55,'Change relative to repository history alone. A negative value means lower error.')
label(12,92,'Opened');label(126,92,'Brier score × 1,000');label(370,92,'By repository per 100 PRs');label(673,92,'Monthly total in PRs')
for x in [282,542,765]:
    svg.append(f'<path d="M{x} 106 V451" stroke="#718291"/>')
for j,z in enumerate(m):
    yy=128+j*31;label(12,yy,z['month'])
    for key,factor,x,scale,tx in [('b',1000,282,9,288),('repo',1,542,70,550),('abs',1,765,.8,875)]:
        v=change(z,key)*factor;color='#03796e' if v<0 else '#b54011'
        svg.append(f'<rect x="{min(x,x+v*scale)}" y="{yy-11}" width="{max(.6,abs(v*scale))}" height="12" fill="{color}"/>')
        label(tx,yy,f'{v:+.1f}' if key=='abs' else f'{v:+.2f}',14)
fig=''.join(svg)+'</g></svg>'
Path('results/monthly.svg').write_text(fig)
html="""<!doctype html><html lang="en"><meta charset="utf-8"><title>Do better PR forecasts improve planning?</title>
<style>body{margin:32px auto;padding:0 20px;max-width:950px;color:#18324b;font:16px/1.5 system-ui}h1,h2{line-height:1.15}b,a{color:#00736a}table{width:100%;border-collapse:collapse;font-size:14px}td,th{text-align:right;padding:6px;border-bottom:1px solid #d5e0e6}td:first-child,th:first-child{text-align:left}th{background:#163450;color:white}svg{width:100%;height:auto}section{break-before:page}</style>
<b>AGENT-ATTRIBUTED PRs &nbsp; / &nbsp; TEMPORAL VALIDATION</b>
<h1>Forecast accuracy depends on the unit of planning</h1>
<p>Of 260,200 agent-attributed PRs opened from April 2025 to February 2026 in the detailed AIDev v5 subset, 63,547 remained unresolved at 48 hours according to the final recorded timestamps. Of these, 20,924 merged by day 30. We compared repository history with the same history stratified by formal review activity.</p>"""+fig+"""
<p>The pooled Brier score fell from 0.21499 to 0.20547. The paired change was −0.00953 [−0.01102, −0.00801] using 10,000 test-repository bootstrap samples with fitted rules held fixed. Absolute errors summed within repository-months fell from 27.45 to 26.10 per 100 unresolved PRs.</p>
<p>The absolute monthly total error rose in eight months. Its mean increased from 129.60 to 134.46 merges. Omitting February reverses that mean difference to −7.68 merges. The monthly result depends on the window. It does not show systematic harm from reviews.</p>
<section><h2>Monthly totals at the 48-hour landmark</h2><table><tr><th>Month</th><th>Unresolved</th><th>Merged</th><th>History</th><th>With reviews</th><th>Change in absolute error</th></tr>"""
for z in m:
    html+=f"""<tr><td>{z['month']}</td><td>{z['n']}</td><td>{z['actual']}</td><td>{float(z['history']):.1f}</td><td>{float(z['reviews']):.1f}</td><td>{change(z,'abs'):+.1f}</td></tr>"""
html+='''</table><p>Each model uses two prior months for training and skips one month before testing. January and February were already examined in the initial pilot. The extension is exploratory. All nine combinations of forecast time and prior weight improved the Brier score in all 11 months. Monthly absolute errors increased in 7 to 9 months depending on configuration.</p>
<p>Unresolved PRs form a changing population across landmarks. All results concern observed merges. Neither human labor nor production deployment can be inferred. Source: <a href="https://huggingface.co/datasets/hao-li/AIDev">Li, Zhang and Hassan, AIDev v5</a>.</p></section></html>'''
Path('Delivery_Extension.html').write_text(html,encoding='utf8')

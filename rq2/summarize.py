from pathlib import Path
import numpy as np,pandas as pd
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
mpl.rcParams.update({'font.family':'STIXGeneral','font.size':9,'pdf.fonttype':42,'axes.linewidth':.55})
fig,axs=plt.subplots(1,2,sharey=True,figsize=(390/72,164/72))
fig.subplots_adjust(left=.095,right=.97,bottom=.22,top=.75,wspace=.115)
rows=[];table=[];thresholds=[]
for ax,n,s,label in zip(axs,['held','transfer'],['','Transfer_'],['Early','Late (new)']):
    x=pd.read_csv('inputs/'+n+'.csv').dropna(subset=['total'])
    if s:x=x[~x.isPanelDeveloper]
    y=x.total
    assert len(x)==(388 if s else 127)
    for k in range(11):
        e=x[s+'M'+str(k)]-y
        table.append([label,'M'+str(k),len(y),e.abs().mean(),e.mean(),e.sum()/60])
    for m,h in [(2,1),(2,0),(3,0),(9,8)]:
        a,b=x[s+'M'+str(m)],x[s+'M'+str(h)]
        e=(a-y).abs()-(b-y).abs()
        np.testing.assert_array_equal(e<0,(a-b)*(a+b-2*y)<0)
        rows.append([label,m,h,len(e),sum(e<0),sum(e>0),sum(e==0),e.mean(),e.median(),-e[e<0].mean(),e[e>0].mean(),-e[e<0].sum()/60,e[e>0].sum()/60])
        if (m,h)!=(2,0):continue
        for sign,style,desc in [(-1,'-','Error decreased'),(1,'--','Error increased')]:
            z=sign*e
            t=np.unique(np.r_[0,z[(z>0)&(z<120)],120])
            share=np.array([(z>v).mean()*100 for v in t])
            ax.step(t,share,where='post',color='#155987' if sign<0 else '#B64B16',linestyle=style,lw=1.1,label=desc)
            for v in [0,15,30,60,90,120]:
                thresholds.append([label,desc,v,(z>v).sum(),len(z)])
    ax.set(xlim=(0,120),ylim=(0,62),xticks=[0,30,60,90,120],yticks=[0,20,40,60])
    ax.set_title(label+'  ('+str(len(x))+' tasks)',fontsize=9,pad=4)
    ax.spines[['top','right']].set_visible(False)
    ax.tick_params(length=2.5,width=.55,pad=2)
axs[0].set_ylabel('Share of all tasks (%)',labelpad=3)
fig.text(.53,.025,'Absolute error change threshold (minutes)',ha='center')
fig.legend(*axs[0].get_legend_handles_labels(),loc='upper center',ncol=2,frameon=False,borderaxespad=.05)
fig.savefig('analysis/RQ2_changes.pdf',metadata={'CreationDate':None})
fig.savefig('analysis/RQ2_changes.png',dpi=300)
pd.DataFrame(rows,columns='wave model reference n closer farther tied mean_delta median_delta mean_improvement mean_deterioration reduced_error_hours added_error_hours'.split()).to_csv('analysis/changes.csv',index=False)
pd.DataFrame(thresholds,columns='wave direction threshold count total'.split()).to_csv('analysis/thresholds.csv',index=False)
pd.DataFrame(table,columns='wave model n mae bias signed_hours'.split()).to_csv('analysis/scores.csv',index=False)
d=pd.read_csv('inputs/review.csv')
assert len(d)==39 and d.rows.sum()==8530
for mode in ['project','organization']:
    r=d if mode=='project' else d[d.org.notna()&(d.org!='?')]
    grp=r.groupby('project_key' if mode=='project' else 'org')
    pred=(r.actual.sum()-grp.actual.transform('sum'))/(r.rows.sum()-grp.rows.transform('sum'))*r.rows
    c=(pred-r.actual).abs()/60
    p=(r.plan-r.actual).abs()/60
    print(mode,len(r),c.mean(),p.mean(),(p<c).sum())
    if mode=='project':np.testing.assert_allclose([c.mean(),p.mean(),(p<c).sum()],[175.101064197,89.135870969,32])
    r.assign(count_estimate=pred,count_abs_h=c,plan_abs_h=p).to_csv('analysis/review_'+mode+'.csv',index=False)
np.testing.assert_allclose([c.mean(),p.mean(),(p<c).sum()],[257.671108727,96.538397254,33])
pd.testing.assert_frame_equal(pd.read_csv('analysis/scores.csv'),pd.read_csv('checks/scores.csv'),check_dtype=False,atol=1e-8,rtol=0)
print('Both sets of eleven scores and review estimates verified.')
def tex(name,items):
    with open('analysis/'+name+'.tex','w') as f:
        for row in items:
            print(' & '.join(row)+r' \\',file=f)
t=pd.read_csv('analysis/scores.csv')
labels=['Original estimate','Subtract expected gain','Reciprocal of expected rate factor','AI-specific estimate','Initial regression','Initial plus rework regressions','Total regression','Training median','Subtract fitted gain','Reciprocal of fitted rate factor','Original plus mean rework']
tex('rules', [['M'+str(i),label]+[f'${v:.2f}$' for v in t.loc[t.model=='M'+str(i),['mae','bias']].values.flatten()] for i,label in enumerate(labels)])
f=pd.read_csv('factors.csv').iloc[-1]
cal=pd.read_csv('calibration.csv')
variants=['P','Q','C0_P','Std_P','C0_Std_P','Total_P','Total_Q','L1_P','L1_Q']
forms=['P','Q','c_0P',r'm_{\mathrm{std}}P',r'c_0m_{\mathrm{std}}P',r'c_{\mathrm{total}}P',r'c_{\mathrm{total}}Q',r'c_{\mathrm{task}}P',r'c_{\mathrm{task}}Q']
tex('calibration',[['$'+form+'$',f'{f[key]:.4f}']+[f'{v:.2f}' for v in cal.loc[cal.rule==key,'mae_min']] for key,form in zip(variants,forms)])

for file in Path('checks').glob('*.csv'):
    actual=file.name if Path(file.name).exists() else 'analysis/'+file.name
    pd.testing.assert_frame_equal(pd.read_csv(file),pd.read_csv(actual),check_dtype=False,atol=1e-8,rtol=0)
print('Calibration and refit comparisons match')

import numpy as np,pandas as pd
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
p=pd.read_csv('inputs/projects.csv').query('code>0').copy()
assert len(p)==36
print(p[['actual','code','review','generic']].sum()/60)
print(p[['code','review','generic']].sum()/p.actual.sum()*100)
print('threshold',100*3/13*p.code.sum()/p.review.sum())
rows=[]
for g,d in [(10,10),(20,10),(30,10),(50,10),(30,0),(30,20),(30,30),(30,40)]:
    change=p.code*g/(100+g)-p.review*d/100
    rows.append([g,d,change.sum()/60,100*change.sum()/p.actual.sum(),(change<0).sum(),(change==0).sum()])
    if g==30:p[str(d)]=100*change/p.actual
a=pd.DataFrame(rows,columns=['gain','growth','hours_saved','percent_saved','losses','ties'])
print(a.round(3))
a.to_csv('results/budgets.csv',index=False)
p=p.sort_values('10')
p.to_csv('results/project_effects.csv',index=False)
mpl.rcParams.update({'font.family':'STIXGeneral','font.size':9,'pdf.fonttype':42,'axes.linewidth':.55})
fig,ax=plt.subplots(figsize=(390/72,151/72))
fig.subplots_adjust(left=.095,right=.986,bottom=.20,top=.855)
x=np.arange(1,37)
ax.axhline(0,color='.32',lw=.65,ls='--')
ax.vlines(x,p['30'],p['10'],color='#8999A1',lw=.8)
for k,fc,ec,marker in [('10','#155987','#155987','o'),('30','white','#AF4B19','D')]:
    ax.plot(x,p[k],marker,ms=4.1 if k=='10' else 3.25,mew=.85,mfc=fc,mec=ec,label=k+'% more review time')
ax.set(xlim=(0,37),xticks=[1,5,10,15,20,25,30,36],xlabel='Project rank at 10% review growth',ylabel='Net saving (% of project hours)')
ax.spines[['top','right']].set_visible(False)
ax.tick_params(length=2.5,width=.55,pad=2)
ax.legend(loc='lower center',bbox_to_anchor=(.5,1),ncol=2,frameon=False,handletextpad=.1,borderaxespad=0)
fig.savefig('results/RQ1_budget.pdf',metadata={'CreationDate':None})
fig.savefig('results/RQ1_budget.png',dpi=300)

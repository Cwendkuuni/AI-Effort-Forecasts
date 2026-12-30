from pathlib import Path
import os
import numpy as np,pandas as pd
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
os.chdir(Path(__file__).resolve().parent)
mpl.rcParams.update({'font.family':'STIXGeneral','mathtext.fontset':'stix','font.size':9,'pdf.fonttype':42,'axes.linewidth':.55})
def export(fig,name):
    fig.savefig('results/'+name+'.pdf',metadata={'CreationDate':None})
    fig.savefig('results/'+name+'.png',dpi=300)
    plt.close(fig)
x=pd.read_csv('results/levels.csv').query("wave=='LateNew'").set_index('model').loc[['M0','M2','M3','L1_Q','Total_Q']]
fig,ax=plt.subplots(figsize=(390/72,154/72))
fig.subplots_adjust(left=.168,right=.976,bottom=.20,top=.81)
left=np.zeros(len(x));y=np.arange(len(x))
for field,shade,label in [('net_abs_h','#153F60','Absolute net error'),('between_offset_h','#5F9DB4','Across developers'),('within_offset_h','#D8E9EF','Within developers')]:
    ax.barh(y,x[field],height=.63,left=left,color=shade,edgecolor='#284B60',linewidth=.38,label=label)
    left+=x[field]
ax.set(yticks=y,yticklabels=['M0','M2','M3',r'$c_{\mathrm{task}}Q$',r'$c_{\mathrm{total}}Q$'],xlim=(0,750),ylim=(4.53,-.53),xticks=np.arange(0,701,100))
ax.set_xlabel('Sum of absolute task errors (hours)',labelpad=2)
ax.legend(ncol=3,loc='lower center',bbox_to_anchor=(.44,1.02),frameon=False,handlelength=1.2,columnspacing=1.0,handletextpad=.45,borderaxespad=.1)
ax.spines[['left','top','right']].set_visible(False)
ax.tick_params(length=2.4,width=.5,pad=2)
ax.tick_params(axis='y',length=0,pad=6)
export(fig,'RQ3_offsets')
m=pd.read_csv('results/monthly.csv')
fig,axes=plt.subplots(2,1,sharex=True,figsize=(390/72,190/72))
fig.subplots_adjust(left=.116,right=.989,bottom=.145,top=.91,hspace=.58)
for i,(ax,v,title) in enumerate(zip(axes,[1000*(m.b1-m.b0),m.abs1-m.abs0],['Change in Brier score (× 1,000)','Change in absolute monthly error (merges)'])):
    ax.bar(range(11),v,width=.56,edgecolor=np.where(v<0,'#124C73','#A74313'),color=np.where(v<0,'#22638F','#E39A63'),linewidth=.55)
    ax.axhline(0,color='black',lw=.55)
    ax.spines[['right','top','bottom']].set_visible(False)
    ax.set_title(title,fontsize=9,pad=4)
    ax.set_xlim(-.58,10.58)
    ax.tick_params(length=2,width=.55,pad=2)
    ax.tick_params(axis='x',length=0)
    ax.set_yticks([-15,-10,-5,0] if not i else [-100,0,100])
axes[1].text(0,-18,'−0.17',ha='center',va='top',fontsize=8)
axes[1].set_xticks(range(11),['Apr\n2025','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec','Jan\n2026','Feb'])
export(fig,'RQ3_months')

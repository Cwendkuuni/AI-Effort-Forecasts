"""Generate the editable diagram and the vector paper figure from the project root."""
from pathlib import Path
import math,os
import xml.etree.ElementTree as ET
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor as color
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
for f in ['Regular','Bold']:
 fm.registerFont(TTFont(f,str(Path(os.getenv('FONT_DIR','/usr/share/fonts/truetype/liberation'))/('LiberationSans-'+f+'.ttf'))))
W,H=1100,731
c=Canvas('figures/Study_design.pdf',pagesize=(W,H))
c.setTitle('Study design | From productivity evidence to effort forecasts')
doc=ET.Element('mxfile',host='app.diagrams.net');e=ET.SubElement
root=e(e(e(doc,'diagram',name='Study design',id='study6'),'mxGraphModel',pageWidth=str(W),pageHeight=str(H),grid='0'),'root')
e(root,'mxCell',id='0');e(root,'mxCell',id='1',parent='0')
ink='#142F43';blue='#244F6A';light='#DEEAF1';gray='#F6F8F9';border='#8A9BA6';white='#FFFFFF';cream='#FCF5DF';ochre='#BDAC7D'
D={}
def box(k,x,y,w,h,t='',bg=white,stroke=border,r=7,size=20,bold=False,fg=ink,shape=''):
 D[k]=(x,y,w,h)
 a=e(root,'mxCell',id=k,vertex='1',parent='1',value=t.replace('|','\n'),style=f'rounded={int(r>0)};arcSize={100*r/min(w,h):.1f};fillColor={bg};strokeColor={stroke};strokeWidth=1.5;fontFamily=Arial;fontSize={size};fontStyle={int(bold)};fontColor={fg};align=center;verticalAlign=middle;spacing=0;'+shape)
 e(a,'mxGeometry',x=str(x),y=str(y),width=str(w),height=str(h),attrib={'as':'geometry'})
 if bg!='none':c.setFillColor(color(bg))
 if stroke!='none':c.setStrokeColor(color(stroke))
 c.setLineWidth(1.5)
 if shape.startswith('ellipse'):c.ellipse(x,H-y-h,x+w,H-y,stroke=int(stroke!='none'),fill=1)
 elif shape.startswith('shape=cylinder'):
  c.rect(x,H-y-h+6,w,h-12,fill=1,stroke=0)
  for dy in [h-12,(h-12)/2,0]:
   c.setStrokeColor(color(cream));c.ellipse(x,H-y-dy-12,x+w,H-y-dy,fill=1,stroke=0)
   if dy<h-12:c.arc(x,H-y-dy-12,x+w,H-y-dy,180,180)
 else:c.roundRect(x,H-y-h,w,h,r,fill=int(bg!='none'),stroke=int(stroke!='none'))
 if t:
  font='Bold' if bold else 'Regular';c.setFont(font,size);c.setFillColor(color(fg))
  lines=t.split('|')
  for i,s in enumerate(lines):
   assert fm.stringWidth(s,font,size)<=w-3,(k,s,fm.stringWidth(s,font,size),w)
   c.drawCentredString(x+w/2,H-y-h/2+(len(lines)-1-2*i)*size*.55-size*.34,s)
def txt(k,x,y,w,h,t,size=20,b=True,fg=ink):box(k,x,y,w,h,t,'none','none',0,size,b,fg)
def panel(k,x,y,w,h,title):
 box(k,x,y,w,h,bg=gray,r=0)
 box(k+'head',x,y,w,54,bg=light,r=0)
 if k in ('data','model'):txt(k+'title',x,y,w,54,title,24);return
 box(k+'badge',x+8,y+5,58,44,k,blue,'none',0,20,True,white,'ellipse;')
 txt(k+'title',x+67,y,w-70,54,title,23)
def db(k,y,h,t,info):
 box(k,14,y,214,h,bg=cream,stroke=ochre,r=9)
 box(k+'icon',24,y+12,32,36,bg=blue,stroke='none',shape='shape=cylinder;size=6;')
 txt(k+'label',60,y+8,161,39,t,20)
 txt(k+'info',17,y+49,208,h-54,info,19,False)
def arrow(a,b,A=(1,.5),B=(0,.5),vias=(),dash=False):
 def port(k,uv):
  x,y,w,h=D[k];return x+w*uv[0],y+h*uv[1]
 points=[port(a,A),*vias,port(b,B)]
 c.saveState();c.setStrokeColor(color(blue));c.setFillColor(color(blue));c.setLineWidth(2.1);c.setLineJoin(1)
 if dash:c.setDash([6,5])
 p=c.beginPath();p.moveTo(points[0][0],H-points[0][1])
 for x,y in points[1:]:p.lineTo(x,H-y)
 if a=='metr' and b=='early':
  c.saveState();c.setFillColor(color(white));c.circle(260,H-567,6,fill=1,stroke=0);c.restoreState()
 c.drawPath(p);x,y=points[-1];u,v=points[-2];angle=math.atan2(y-v,x-u)
 p=c.beginPath();p.moveTo(x,H-y)
 for r in [-.42,.42]:p.lineTo(x-11*math.cos(angle+r),H-y+11*math.sin(angle+r))
 p.close();c.drawPath(p,stroke=0,fill=1);c.restoreState()
 z=e(root,'mxCell',id=a+'_'+b,source=a,target=b,parent='1',edge='1',style=f'jumpStyle=gap;jumpSize=8;endArrow=block;endFill=1;strokeColor={blue};strokeWidth=2;dashed={int(dash)};exitX={A[0]};exitY={A[1]};entryX={B[0]};entryY={B[1]};')
 g=e(z,'mxGeometry',relative='1',attrib={'as':'geometry'})
 if vias:
  arr=e(g,'Array',attrib={'as':'points'})
  for x,y in vias:e(arr,'mxPoint',x=str(x),y=str(y))
panel('data',2,2,238,727,'Evidence sources')
panel('model',296,2,802,185,'Conversion of productivity evidence')
panel('RQ1',296,207,802,279,'Measurement boundaries and effort scenarios')
panel('RQ2',296,509,441,220,'Forecast accuracy')
panel('RQ3',772,509,326,220,'Aggregation')
db('corpus',70,101,'Examples','Labor time, duration|and counts')
db('echo',226,103,'Echoes of AI','45 initial solutions|64 manual extensions')
db('metr',347,147,'METR','Early  ·  246 tasks|Late  ·  828 complete|824 eligible for|paired analysis')
db('ces',542,110,'CESAW','45 industrial projects|61,817 task records')

box('screen',314,87,176,67,'Identify unit|and baseline')
box('code',527,87,208,67,'Check labor input|and scope')
for k,y,v in [('direct',65,'Direct conversion'),('cond',105,'Conditional scenario'),('none',145,'Keep original unit')]:
 box(k,800,y,278,33,v,r=5,size=19)
arrow('corpus','screen');arrow('screen','code')
arrow('code','direct',(1,.25),vias=[(766,103.75),(766,81.5)])
arrow('code','cond',(1,.5),(0,15.5/33));arrow('code','none',(1,.75),vias=[(766,137.25),(766,161.5)])
box('sol',314,273,213,57,'Match by|initial solution')
box('task',314,347,213,57,'Match by|task and developer')
box('change',561,273,239,57,'Add mean time for|one manual change')
box('revision',561,347,239,57,'Add the author’s|post-review work')
box('contrast',844,273,234,131,bg='#EDF3F7',stroke=blue)
box('rule',860,338,202,1,bg=border,stroke='none',r=0)
txt('tag1',847,277,228,25,'Solutions',19)
txt('tag2',847,343,228,25,'Tasks',19)
txt('top',847,300,228,30,'Time reduction',20,False)
txt('bottom',847,366,228,30,'Throughput change',20,False)
box('budget',314,421,213,53,'36 projects|with coding hours')
box('shares',561,421,239,53,'Vary coding gains|and review effort')
box('result',844,421,234,53,'Break-even thresholds',bg='#EDF3F7',stroke=blue)
arrow('echo','sol',(1,75.5/103));arrow('sol','change');arrow('change','contrast',B=(0,28.5/131))
arrow('metr','task',(1,28.5/147));arrow('task','revision');arrow('revision','contrast',B=(0,102.5/131))
arrow('ces','budget',(1,25/110),vias=[(280,567),(280,447.5)])
arrow('budget','shares');arrow('shares','result')
box('early',314,575,193,63,'Early  ·  127 tasks|Hold out developers',size=19)
box('late',542,575,178,63,'Late  ·  388 tasks|New developers',size=19)
box('plans',314,660,406,56,'Same tasks and forecasts|Group by developer and date')
box('hours',791,575,288,63,'Task → developer → total|Compare calibration rules',size=20)
box('portfolio',791,660,288,56,'Week and month|Compare absolute errors')

arrow('metr','early',(1,112/147),vias=[(260,459),(260,606.5)])
arrow('early','late',dash=True);arrow('late','hours');arrow('plans','portfolio');arrow('late','plans',(.5,1),(317/406,0))



c.save();ET.ElementTree(doc).write('design/Study_design.drawio',encoding='utf-8')
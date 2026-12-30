"""Run from the project root with Python 3, ReportLab and Liberation Sans."""
import xml.etree.ElementTree as ET
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from pathlib import Path
import math,os
for f in ['Regular','Bold']:
    fm.registerFont(TTFont(f,str(Path(os.getenv('FONT_DIR','/usr/share/fonts/truetype/liberation'))/('LiberationSans-'+f+'.ttf'))))
W,H=994,328
c=Canvas('figures/Concept_horizontal.pdf',pagesize=(W,H))
c.setTitle('From AI productivity evidence to planning implications')
doc=ET.Element('mxfile',host='app.diagrams.net')
e=ET.SubElement
root=e(e(e(doc,'diagram',name='Framework',id='framework'),'mxGraphModel',pageWidth=str(W),pageHeight=str(H),grid='0'),'root')
e(root,'mxCell',id='0');e(root,'mxCell',id='1',parent='0')
navy='#183C56';line='#425563';black='#192834'
D={}
def node(key,x,y,w,h,txt,rq=False):
    D[key]=(x,y,w,h)
    col=navy if rq else black
    stroke=navy if rq else '#76838C'
    fill='#EDF3F7' if rq else '#FFFFFF'
    weight=1.8 if rq else 1.25
    c.setFillColor(HexColor(fill));c.setStrokeColor(HexColor(stroke));c.setLineWidth(weight)
    c.roundRect(x,H-y-h,w,h,9,stroke=1,fill=1)
    c.setFillColor(HexColor(col))
    font='Bold' if rq else 'Regular'
    size=19
    c.setFont(font,size)
    rows=txt.split('|')
    for i,s in enumerate(rows):
        assert fm.stringWidth(s,font,size)<w-8,(key,s)
        c.drawCentredString(x+w/2,H-y-h/2+(len(rows)-1)*11-i*22-6.5,s)
    a=e(root,'mxCell',id=key,parent='1',vertex='1',style=f'rounded=1;arcSize=14;fillColor={fill};strokeColor={stroke};strokeWidth={weight};fontFamily=Arial;fontSize={size};fontColor={col};fontStyle={int(rq)};align=center;verticalAlign=middle;',value=txt.replace('|','\n'))
    e(a,'mxGeometry',x=str(x),y=str(y),width=str(w),height=str(h),attrib={'as':'geometry'})
node('input',2,3,155,78,'Reported AI|productivity|evidence')
node('unit',2,114,155,80,'Conversion|eligibility')
node('direct',186,20,137,58,'Direct|conversion')
node('cond',186,125,137,58,'Conditional|scenario')
node('rq1',353,9,150,80,'RQ1|Effort|boundaries',True)
node('model',353,125,150,58,'Effort translation|model')
node('rq2',534,114,145,80,'RQ2|Forecast|evaluation',True)
node('individual',709,21,128,56,'Task|accuracy')
node('bias',709,126,128,56,'Signed|error')
node('rq3',867,114,125,80,'RQ3|Aggregate|planning',True)
node('end',867,254,125,70,'Planning|implications')
node('unsupported',2,254,229,70,'Unsupported effort|conversion')
node('native',353,254,228,70,'Keep original unit|for separate analysis')
def link(src,dst,start=(1,.5),end=(0,.5),mid=()):
    def port(k,a):
        x,y,w,h=D[k];return (x+w*a[0],y+h*a[1])
    pts=[port(src,start),*mid,port(dst,end)]
    c.setStrokeColor(HexColor(line));c.setFillColor(HexColor(line));c.setLineWidth(1.6);c.setLineJoin(1)
    p=c.beginPath();p.moveTo(pts[0][0],H-pts[0][1])
    for x,y in pts[1:]:p.lineTo(x,H-y)
    c.drawPath(p)
    x,y=pts[-1];u,v=pts[-2];a=math.atan2(y-v,x-u)
    t=c.beginPath();t.moveTo(x,H-y)
    for r in [-.42,.42]:t.lineTo(x-10*math.cos(a+r),H-y+10*math.sin(a+r))
    t.close();c.drawPath(t,stroke=0,fill=1)
    edge=e(root,'mxCell',id=src+'_'+dst,parent='1',edge='1',source=src,target=dst,style=f'rounded=0;endArrow=block;endFill=1;strokeWidth=1.6;strokeColor={line};exitX={start[0]};exitY={start[1]};entryX={end[0]};entryY={end[1]};')
    g=e(edge,'mxGeometry',relative='1',attrib={'as':'geometry'})
    if mid:
        arr=e(g,'Array',attrib={'as':'points'})
        for x,y in mid:e(arr,'mxPoint',x=str(x),y=str(y))
down=((.5,1),(.5,0))
link('input','unit',*down)
link('unit','direct',(1,.25),(0,.5),[(171,134),(171,49)])
link('unit','cond')
link('unit','unsupported',(.5,1),(77.5/229,0))
link('direct','rq1')
link('cond','rq1',(1,.5),(0,.8),[(338,154),(338,73)])
link('rq1','model',*down)
link('model','rq2')
link('rq2','individual',(1,.25),(0,.5),[(694,134),(694,49)])
link('rq2','bias')
link('individual','rq3',(1,.5),(0,.25),[(852,49),(852,134)])
link('bias','rq3')
link('unsupported','native')
link('rq3','end',*down)
c.save()
ET.ElementTree(doc).write('design/Concept_horizontal.drawio',encoding='utf-8')
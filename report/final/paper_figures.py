"""Draw retained error and paired-review figures from the published tables."""
from pathlib import Path
from reportlab.lib import colors
from reportlab.graphics.shapes import Drawing
D=Path(__file__).resolve().parent


W,H=612,792; M=45; G=18; CW=(W-2*M-G)/2
INK=colors.HexColor('#18232b'); MUTED=colors.HexColor('#44535a'); LINE=colors.HexColor('#a9b3b7')
def workload_plot():
    """Two vertically stacked vector panels with column-sized, 8 pt labels."""
    import csv
    from reportlab.graphics.shapes import Line, String, Circle
    rows=list(csv.DictReader((D.parent/'coverage-results.csv').open(encoding='utf8')))
    graph=Drawing(CW,204);accent=colors.HexColor('#126263')
    def label(x,y,s,size=8,anchor='start',font='Helvetica'):
        graph.add(String(x,y,s,fontName=font,fontSize=size,textAnchor=anchor,fillColor=INK))
    x0,x1=30,CW-13
    def xp(c):return x0+(x1-x0)*(c-.35)/.65
    for domain,y0,title in [('gsm8k',122,'GSM8K'),('medqa',39,'MedQA')]:
        vals=[r for r in rows if r['domain']==domain and r['condition']=='C1'];assert len(vals)==3
        y=lambda v:y0+v*138
        label(x0,y0+53,title,8.5,font='Helvetica-Bold')
        for tick in (0,.15,.30):
            graph.add(Line(x0,y(tick),x1,y(tick),strokeColor=LINE,strokeWidth=.3));label(x0-4,y(tick)-2.5,str(round(tick*100))+'%',7.5,'end')
        yr=y(float(vals[0]['random_risk']));graph.add(Line(x0,yr,x1,yr,strokeColor=MUTED,strokeDashArray=[3,2],strokeWidth=.9))
        pts=[(xp(float(r['actual_coverage'])),y(float(r['confidence_risk']))) for r in vals]
        for (xa,ya),(xb,yb) in zip(pts,pts[1:]):graph.add(Line(xa,ya,xb,yb,strokeColor=accent,strokeWidth=1.25))
        for (x,yv),r in zip(pts,vals):
            graph.add(Circle(x,yv,2.2,fillColor=accent,strokeColor=accent));label(x,yv-11,'%d%%'%round(100*float(r['target'])),7.5,'middle')
    for tick in (.4,.6,.8,1.):label(xp(tick),28,'%d%%'%round(tick*100),7.5,'middle')
    label((x0+x1)/2,16,'Actual share retained',8,'middle');label(x0,190,'Retained error rate',8.5);graph.add(Line(x0,3,x0+13,3,strokeColor=accent));label(x0+16,1,'Confidence',7.5);graph.add(Line(x0+83,3,x0+96,3,strokeColor=MUTED,strokeDashArray=[3,2]));label(x0+100,1,'Matched random',7.5);return graph

def cost_plot():
    """Plot the observed correctness and output-token cost of both prompt pairs."""
    import csv
    from reportlab.graphics.shapes import Circle, Line, Rect, String
    with (D/'paired-results.csv').open(encoding='utf8') as stream:
        rows = list(csv.DictReader(stream))
    graph = Drawing(CW, 205)
    x = lambda ratio: 28 + (CW-42)*ratio
    palette = {'C1': colors.HexColor('#126263'), 'C2': colors.HexColor('#8a492b')}
    for domain, bottom, title in [('gsm8k',123,'GSM8K'), ('medqa',40,'MedQA')]:
        y = lambda count: bottom + (count-95)*1.04
        graph.add(String(28,bottom+54,title,fontName='Helvetica-Bold',fontSize=8.5))
        for count in (100,120,140):
            graph.add(Line(28,y(count),CW-14,y(count),strokeColor=LINE,strokeWidth=.3))
            graph.add(String(23,y(count)-2,str(count),fontName='Helvetica',fontSize=7.5,textAnchor='end'))
        for pair, color in palette.items():
            group = [r for r in rows if r['domain']==domain and r['base']==pair]
            row = group[0]
            cost = int(row['thinking_only_tokens'])
            points = [(int(row['first_tokens'])/cost, int(row['first_correct']))]
            points += sorted((int(r['policy_tokens'])/cost,int(r['final_correct'])) for r in group)
            for a,b in zip(points,points[1:]):
                graph.add(Line(x(a[0]),y(a[1]),x(b[0]),y(b[1]),strokeColor=color,strokeWidth=.8))
            for ratio,count in points:
                px,py=x(ratio),y(count)
                marker = Circle(px,py,2.1) if pair=='C1' else Rect(px-2,py-2,4,4)
                marker.fillColor=color;marker.strokeColor=color;graph.add(marker)
            # Standalone thinking is a separate baseline (no first pass).
            px,py=x(1),y(int(row['thinking_only_correct']))
            marker=Circle(px,py,2.5) if pair=='C1' else Rect(px-2.5,py-2.5,5,5)
            marker.fillColor=None;marker.strokeColor=color;graph.add(marker)
    for tick in (0,.25,.5,.75,1):
        graph.add(String(x(tick),30,f'{tick:.0%}',fontName='Helvetica',fontSize=7.5,textAnchor='middle'))
    graph.add(String(CW/2,15,'Output tokens relative to thinking on every item',fontName='Helvetica',fontSize=8,textAnchor='middle'))
    graph.add(String(28,193,'Correct verdicts out of 140',fontName='Helvetica',fontSize=8))
    return graph

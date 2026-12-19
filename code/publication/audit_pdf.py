"""Clickable per-reference audit derived from the underlying checked registry records."""
from counts import root
import json, matplotlib
from pathlib import Path
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor as color
from reportlab.pdfgen.canvas import Canvas
db=json.loads((root/'audit/records.json').read_text())
for name,font in [('s','DejaVuSans'),('b','DejaVuSans-Bold'),('t','DejaVuSerif')]:
    fm.registerFont(TTFont(name,str(Path(matplotlib.get_data_path())/'fonts/ttf'/(font+'.ttf'))))
c=Canvas(str(root/'reference_audit.pdf'),pagesize=(642,880),invariant=1)
c.setTitle('Evidence for the 28 citations | Sensor recovery study')
c.setAuthor('Anonymous review copy')
navy='#132D45';teal='#006F67';gray='#40586B';light='#D0DCE3';blue='#005D99'
def label(x,y,t,sz=9,font='s',ink=navy,align='left',limit=550):
    sz=min(sz,limit/fm.stringWidth(t,font,1))
    assert sz>7.15,(t,sz)
    c.setFillColor(color(ink));c.setFont(font,sz)
    (c.drawString if align=='left' else c.drawRightString)(x,880-y,t)
def link(x,y,t,url):
    label(x,y,t,8.5,'s',blue)
    c.linkURL(url,(x,880-y-2,x+fm.stringWidth(t,'s',8.5),880-y+10),relative=0,thickness=0)
def line(y):
    c.setStrokeColor(color(light));c.setLineWidth(.6);c.line(32,880-y,610,880-y)
def wrap(t,w,font,sz):
    lines=['']
    for word in t.split():
        trial=(lines[-1]+' '+word).strip()
        if fm.stringWidth(trial,font,sz)>w:lines.append(word)
        else:lines[-1]=trial
    assert len(lines)<=2,(lines,t)
    return lines
for page in range(4):
    c.setFillColor(color(teal));c.rect(0,873,642,7,fill=1,stroke=0)
    label(32,32,'SENSOR RECOVERY     /     SOURCE AUDIT',9,'b',teal)
    label(610,32,'18 DECEMBER 2026      /      '+str(page+1)+' OF 4',9,'b',gray,'right')
    label(32,65,'Evidence for references '+str(page*7+1)+'–'+str(page*7+7),20,'t')
    label(32,87,'28 DOI redirects checked    /    23 articles in covered journals    /    4 preprints    /    1 dataset',10,'b',teal)
    label(32,105,'Each entry shows the scope of the claim checked. Blue identifiers open the cited version.',9.2,'s',gray)
    for j,r in enumerate(db['records'][page*7:page*7+7]):
        y=118+98*j
        line(y)
        label(33,y+18,str(r['no']).zfill(2),12,'b',teal)
        label(62,y+16,r['authors'][0].split(',')[0]+(' et al.' if len(r['authors'])>2 else ' and '+r['authors'][1].split(',')[0] if len(r['authors'])==2 else '')+'  ·  '+str(r['year'])+'  ·  '+r['venue'],9.3,'b',navy,limit=546)
        link(62,y+32,r['doi'],'https://doi.org/'+r['doi'])
        label(610,y+32,'DOI resolves   /   HTTP 302',8.4,'b',teal,'right')
        if r['kind']=='journal':
            cred='Scopus   Yes   ·   Source '+str(r['source_id'])+'   ·   List row '+str(r['row'])+'   ·   Coverage includes '+str(r['year'])
        else:cred='Scopus journal coverage   N/A   ·   '+('Dataset' if r['kind']=='data' else 'Preprint version')+' excluded from the journal count'
        label(62,y+47,cred,8.45,'s',gray)
        for t,ln in enumerate(wrap('Supported.  '+r['claim'],540,'s',9.1)):label(62,y+63+12*t,ln,9.1,'s',navy)
        label(62,y+89,'Evidence   /   '+r['location'],8.15,'s',gray)
    line(804)
    link(32,824,'Elsevier source title list  ·  November 2026',db['workbook'])
    label(32,841,'Journal checks used active status, ISSN and years of coverage. Inclusion of each paper in Scopus was not tested.',8.5,'s',gray)
    label(32,856,'A DOI redirect confirms the identifier. Publisher access may be restricted. The companion CSV gives the exact targets.',8.5,'s',gray)
    c.showPage()
c.save()

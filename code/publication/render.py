"""Build the formatted Markdown and editable Elsevier single-column source."""
import re,json
from references import build,root,entries,label
build()
m=root/'manuscript'
text=(m/'manuscript.md').read_text()
tables=json.loads((root/'tables/publication/layout.json').read_text())
figs={
'1':'One decision in historical replay. Blue cells are visible readings and crosses denote hidden values. Only the current reading at B returns. The earlier gaps remain in the record.',
'2':'Validation sensitivity to the station loss weight. Markers distinguish layer widths and colors distinguish learning rates. Each point averages the two forward folds.',
'3':'Paired gains relative to their hypothesis margins. Lines show simultaneous 95% intervals. Circles clear the margin, squares span it and diamonds fall short.',
'4':'Primary error by original reporting group. The hidden group includes the recovered station. The two panels use separate horizontal scales to show the smaller changes at reporting stations.',
'5':'Percentage reduction in MAE relative to the matched control under random groups and common gap lengths. Negative values indicate greater error with the station loss.',
'6':'Sensitivity of simultaneous 95% limits to bootstrap block length for the matched comparisons and the closest H2 decision. Each panel uses its own horizontal scale.'}
def mditem(match):
    family,n=match.groups()
    if family=='F':
        return f"![Figure {n}](../figures/figure_{n}.png)\n\n**Figure {n}.** "+figs[n]
    item=tables[n]
    row=lambda vals:'| '+' | '.join(vals)+' |'
    num=n.replace('A1','A.1')
    return f"**Table {num}.** "+item['title']+'\n\n'+'\n'.join([row(item['headers']),row(['---']*len(item['headers']))]+[row(x) for x in item['rows']])
tag=r'<!-- ([FT])(A?\d+) -->'
text=re.sub(r'<!-- TA1 -->.*?## References','<!-- TA1 -->\n\n## References',text,flags=re.S)
extra=mditem(re.search(tag,'<!-- TA1 -->'))
(m/'manuscript.md').write_text(text.replace('<!-- TA1 -->','<!-- TA1 -->\n\n'+extra))
(m/'manuscript_formatted.md').write_text(re.sub(tag,mditem,text))
def tx(z):
    z=z.replace('%',r'\%').replace('&',r'\&').replace('µg/m³',r'$\mu$g/m$^3$').replace('PM₂.₅',r'PM$_{2.5}$').replace('−',r'$-$').replace('–','--').replace('—','---').replace('’',"'")
    z=re.sub(r'\*\*([^*]+)\*\*',r'\\textbf{\1}',z)
    z=re.sub(r'\[([^\]]+)\]\((https[^)]+)\)',r'\\href{\2}{\1}',z)
    z=re.sub(r'\[(\d+)\]',lambda match:r'\cite{'+entries[int(match[1])-1]['key']+'}',z)
    z=re.sub(r'(?<=\d) (?=\\\$|[\\]cite)',r'~',z)
    return z.replace(' $\\mu$g/m$^3$',r'~$\mu$g/m$^3$')
def texitem(f,n):
    if f=='T':return r'\input{../tables/publication/table_'+n+'.tex}'
    width={'1':'.94','2':'.85','3':'.91','4':'.94','5':'.77','6':'.86'}[n]
    return (r'\begin{figure}[!htbp]\centering'+'\n'+r'\includegraphics[width='+width+r'\linewidth]{../figures/figure_'+n+'.pdf}\n'+r'\caption{'+tx(figs[n])+'}'+r'\label{fig:'+n+r'}\end{figure}')
preamble=r'''\documentclass[final,3p,number,sort&compress]{elsarticle}
\usepackage[T1]{fontenc}
\usepackage{lmodern,amsmath,amssymb,booktabs,microtype,placeins}
\usepackage{xcolor,caption}
\usepackage{fancyhdr}
\definecolor{ocean}{HTML}{12536B}
\definecolor{night}{HTML}{142D40}
\usepackage[colorlinks=true,linkcolor=ocean,citecolor=ocean,urlcolor=ocean,bookmarksnumbered=true]{hyperref}
\hypersetup{pdftitle={Learning to Prioritize Sensor Recovery for Reliable PM2.5 Forecasting Under Monitoring Network Outages},pdfauthor={}}
\geometry{a4paper,textwidth=480pt,textheight=720pt,headheight=14pt,headsep=16pt,footskip=23pt,centering}
\captionsetup{font=small,labelfont={bf,color=ocean},labelsep=period,skip=5pt}
\setlength{\textfloatsep}{11pt plus 2pt minus 2pt}
\setlength{\intextsep}{10pt plus 2pt minus 2pt}
\setlength{\floatsep}{10pt}
\renewcommand{\topfraction}{.95}
\renewcommand{\bottomfraction}{.85}
\renewcommand{\textfraction}{.06}
\renewcommand{\floatpagefraction}{.8}
\setcounter{totalnumber}{5}
\setcounter{topnumber}{4}
\setcounter{bottomnumber}{3}
\setlength{\emergencystretch}{2em}
\pagestyle{fancy}\fancyhf{}
\fancyhead[L]{\sffamily\footnotesize\color{ocean}Sensor recovery for next-hour particulate forecasts}
\fancyhead[R]{\sffamily\footnotesize\color{ocean}Research article}
\fancyfoot[C]{\sffamily\footnotesize\thepage}
\renewcommand{\headrulewidth}{.3pt}
\makeatletter\let\ps@pprintTitle\ps@plain\makeatother
\clubpenalty=10000
\widowpenalty=10000
\raggedbottom
\begin{document}
\begin{frontmatter}
'''
title=text.splitlines()[0][2:]
ab=text.split('## Abstract\n')[1].split('**Keywords**')[0].strip()
keywords=text.split('**Keywords** — ')[1].split('\n')[0].split(', ')
latex=[preamble,r'\title{'+tx(title)+'}',r'\begin{abstract}',tx(ab),r'\end{abstract}',
       r'\begin{keyword}',r' \sep '.join(keywords),r'\end{keyword}',r'\end{frontmatter}']
body='## 1. '+text.split('## 1. ',1)[1].split('## References')[0]
for z in body.strip().split('\n\n'):
    z=z.strip()
    if not z:continue
    if z.startswith('## '):
        if z.startswith(('## 5.','## 6.','## 7.','## Declarations','## Appendix')):latex.append(r'\FloatBarrier')
        if z.startswith('## Appendix'):
            latex.append(r'\setcounter{table}{0}\renewcommand{\thetable}{A.\arabic{table}}\renewcommand{\theHtable}{A.\arabic{table}}')
        if re.match(r'## \d',z):latex.append(r'\section{'+tx(z.split('. ',1)[1])+'}')
        else:latex.append(r'\section*{'+tx(z[3:])+'}')
    elif z.startswith('### '):latex.append(r'\subsection{'+tx(z.split(' ',2)[2])+'}')
    elif z.startswith('$$'):latex.append(r'\begin{equation}'+z[2:-2]+r'\end{equation}')
    elif z.startswith('<!--'):latex.append(texitem(*re.fullmatch(tag,z).groups()))
    else:latex.append(tx(z))
latex += [r'\FloatBarrier',r'\begingroup\small\setlength{\bibsep}{3.3pt plus .6pt}',r'\begin{thebibliography}{99}']
for r in entries:
    cite=tx(label(r)).replace('PM2.5','PM$_{2.5}$')
    latex.append(r'\bibitem{'+r['key']+'} '+cite+r' \href{https://doi.org/'+r['doi']+r'}{\nolinkurl{'+r['doi']+'}}.')
latex.extend([r'\end{thebibliography}',r'\endgroup',r'\end{document}'])
(m/'manuscript.tex').write_text('\n\n'.join(latex)+'\n')

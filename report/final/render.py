"""Build the course paper from its Markdown manuscript and archived tables."""
import os
import re
import sys
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from reportlab.graphics import renderPDF
from pypdfium2 import PdfDocument
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from paper_figures import D, CW, workload_plot, cost_plot
from workflow import workflow

REPO = "https://github.com/CrispyPumpkin/dsc261_llm_as_a_judge_final"


def tex(text):
    if text.startswith("Project repository:"):
        return r"\noindent Project repository: \url{" + REPO + "}"
    if "https://" in text:
        lead, url = text.rsplit("https://", 1)
        return tex(lead) + r"\url{https://" + url + "}"
    escapes = {"%":r"\%", "&":r"\&", "_":r"\_", "#":r"\#", "×":r"\(\times\)", "−":r"\(-\)", "²":r"\textsuperscript{2}", "·":r"\(\cdot\)"}
    text = "".join(escapes.get(c,c) for c in text)
    return re.sub(r"\*\*(.+?)\*\*",r"\\textbf{\1}",text)


def table(lines, caption):
    rows=[[s.strip() for s in line.strip("|").split("|")] for line in lines if not line.startswith("| ---")]
    n=len(rows[0])
    widths = ([.32,.33,.35] if n==3 else [.3,.22,.24,.24] if n==4 else [.24,.18,.19,.19,.20])
    if rows[0][0]=="Domain": widths=[.19,.33,.48]
    if rows[0][0]=='Target': widths=[.14,.20,.23,.20,.23]
    layout="@{}"+"".join(r">{\raggedright\arraybackslash}p{\dimexpr"+str(w)+r"\linewidth-"+str(2*(n-1)/n)+r"\tabcolsep\relax}" for w in widths)+"@{}"
    parts=[r"\par\smallskip\noindent\begin{minipage}{\columnwidth}"]
    if caption: parts.append(r"{\small\itshape "+tex(caption)+r"\par}\smallskip")
    parts += [r"\footnotesize\setlength{\tabcolsep}{2pt}\renewcommand{\arraystretch}{1.10}",r"\begin{tabular}{"+layout+r"}\toprule"]
    for i,row in enumerate(rows):
        parts.append(" & ".join((r"\textbf{"+tex(v)+"}") if i==0 else tex(v) for v in row)+r"\\"+(r"\midrule" if i==0 else ""))
    return "\n".join(parts+[r"\bottomrule\end{tabular}\end{minipage}\par\smallskip"])


def build():
    md=(D/"final-report.md").read_text(encoding="utf8").splitlines()
    ai=md.index("## Abstract")
    out=[r"""\documentclass[sigconf,nonacm]{acmart}
\usepackage{pvldb,array,booktabs}
\settopmatter{printacmref=false,printfolios=true}
\setcopyright{none}
\renewcommand\footnotetextcopyrightpermission[1]{}
\urlstyle{same}
\setlength{\emergencystretch}{1.5em}
\begin{document}
\title{Can a Language-Model Judge Identify Its Own Grading Errors?}
\subtitle{DSC 261 \(\cdot\) Responsible Data Science}
\author{Haoxiang Qiu, Yuguo Du, Edith Gu, Lucia Si, Wenkai Kang}
\affiliation{\institution{University of California San Diego}\city{San Diego}\country{USA}}
\renewcommand{\shortauthors}{DSC 261 Project Team}
\begin{abstract}""", tex(md[ai+1]), r"\end{abstract}\maketitle\pagestyle{plain}\raggedbottom"]
    i=ai+2
    while i<len(md):
        s=md[i].strip(); i+=1
        if not s:continue
        if s=="## References":
            out.append(r"\clearpage\section*{References}")
        elif s.startswith("## "):
            out.append(r"\section{"+tex(re.sub(r"^## \d+ ","",s))+"}")
        elif s.startswith("### "):out.append(r"\subsection*{"+tex(s[4:])+"}")
        elif s.startswith("!["):
            while not md[i].strip():i+=1
            caption=md[i];i+=1
            name="design" if "workflow" in s else "review-cost" if "paired-cost" in s else "selection-risk"
            out.append(r"\noindent\begin{minipage}{\columnwidth}\centering\includegraphics[width=.96\linewidth]{"+name+r".pdf}\par\raggedright\small\itshape "+tex(caption)+r"\end{minipage}\par\smallskip")
        elif s.startswith("Table ") or s.startswith("|"):
            caption="" if s.startswith("|") else s
            rows=[s] if not caption else []
            while i<len(md) and not md[i].strip():i+=1
            while i<len(md) and md[i].startswith("|"):rows.append(md[i]);i+=1
            out.append(table(rows,caption))
        else:out.append(tex(s)+r"\par")
    return "\n\n".join(out+[r"\end{document}"])


if __name__=="__main__":
    with TemporaryDirectory() as tmp:
        stage=Path(tmp)
        for name in ("pvldb.sty","acmart.cls"):
            shutil.copy(D.parent/"midterm-template"/name,stage/name)
        for name,graph in (("design",workflow(True,CW)),("review-cost",cost_plot()),("selection-risk",workload_plot())):
            data=renderPDF.drawToString(graph)
            (stage/(name+".pdf")).write_bytes(data)
            if name!="design":
                with PdfDocument(data) as pdf:
                    pdf[0].render(scale=3).to_pil().save(D/("paired-cost.png" if name=="review-cost" else "selection-risk.png"))
        (stage/"paper.tex").write_text(build(),encoding="utf8")
        for k in range(2):
            proc=subprocess.run(["pdflatex","-interaction=nonstopmode","-halt-on-error","paper.tex"],cwd=stage,
                env={**os.environ,"SOURCE_DATE_EPOCH":"1796083200","FORCE_SOURCE_DATE":"1"},stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            if proc.returncode:raise RuntimeError(proc.stdout.decode(errors="replace")[-3500:])
        shutil.copy(stage/"paper.pdf",D/"final-report.pdf")

"""Inspect layout on an ephemeral Windows runner with its bundled Edge browser."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

def main(folder):
    roots=[os.environ.get(k,"") for k in ("ProgramFiles(x86)","ProgramFiles","LOCALAPPDATA")]
    exe=next((Path(p)/"Microsoft/Edge/Application/msedge.exe" for p in roots if p and
              (Path(p)/"Microsoft/Edge/Application/msedge.exe").is_file()),None)
    if not exe:raise RuntimeError("Edge not found")
    data=(folder/"R19-results.html").read_text(encoding='utf8')
    # The delivered report contains no scripts. Measure a throwaway local copy.
    assert "<script" not in data
    js="""<script>
    const measure=()=>{
      document.querySelectorAll('details').forEach(v=>v.open=true);
      const rows=document.querySelectorAll('table');
      const ok=rows.length>=6 && Array.from(rows).some(t=>t.tBodies[0].rows.length===65)
        && document.documentElement.scrollWidth<=innerWidth
        && document.querySelectorAll('article').length===2;
      document.body.dataset.result=ok?'passed':'failed';
      document.body.dataset.width=innerWidth;
      document.body.dataset.scroll=document.documentElement.scrollWidth;
      document.body.dataset.rows=Array.from(rows,t=>t.tBodies[0].rows.length).join(',');
      document.body.dataset.articles=document.querySelectorAll('article').length;
    };measure();
    </script>"""
    with tempfile.TemporaryDirectory() as t:
        sample=Path(t)/'test.html'
        sample.write_text(data.replace("</body>",js+"</body>"),encoding="utf8")
        for width in [768,1280]:
            run=subprocess.run([str(exe),"--headless","--no-first-run","--disable-background-networking",
                          "--disable-gpu","--user-data-dir="+str(Path(t)/str(width)),
                          "--window-size="+str(width)+",960","--dump-dom",sample.as_uri()],
                          text=True,errors="replace",stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=80)
            if 'data-result="passed"' not in run.stdout:
                print(run.stderr[-300:])
                print(run.stdout[run.stdout.find('<body'):][:200])
                raise RuntimeError("Offline report did not pass Edge layout check at "+str(width))
            print("R19: HTML table and width checks passed",width)

if __name__=="__main__":main(Path(sys.argv[1]))

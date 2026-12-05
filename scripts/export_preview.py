"""Export the seven reports as a portable single HTML file, with no external assets."""
from pathlib import Path
import re
import sys
root=Path(__file__).resolve().parents[1]
source=root/'output/benchmarks'
page=(source/'index.html').read_text(encoding='utf-8')
for folder in sorted(source.iterdir()):
 if not folder.is_dir():continue
 report=(folder/'report.html').read_text(encoding='utf-8')
 body=report.split('<main>',1)[1].split('</main>',1)[0]
 link=f'<p><a href="{folder.name}/report.html">Inspect full report and seven dimensions</a></p>'
 page=page.replace(link,'<details><summary>Inspect full report and seven dimensions</summary><div>'+body+'</div></details>')
style='<style>table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;vertical-align:top;padding:8px;border-bottom:1px solid #31445d;overflow-wrap:anywhere}.table-wrap{overflow-x:auto}.pass{color:#8ce4c4}.fail{color:#ffa6a6}.unknown{color:#eed087}summary{cursor:pointer;color:#a6ceff}summary:focus-visible{outline:2px solid #82b5ec}code{overflow-wrap:anywhere}@media(max-width:600px){main{padding:12px}section{padding:12px}h1{font-size:30px}}</style>'
page=page.replace('</head>',style+'</head>')
Path(sys.argv[1] if len(sys.argv)>1 else root/'output/preview.html').write_text(page,encoding='utf-8')

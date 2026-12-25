"""Prepare a local, static GitHub Pages folder. No credentials or network access."""
from pathlib import Path
import shutil
root=Path(__file__).resolve().parents[1]
site=root/'docs'
site.mkdir(exist_ok=True)
(site/'.nojekyll').touch()
shutil.copyfile(root/'brief/Alberta-Production-Brief.pdf',site/'Alberta-Production-Brief.pdf')
s=(root/'dashboard/Alberta-Production.html').read_text()
s=s.replace('Offline HTML','HTML dashboard').replace('<nav>', '''<a style="font-weight:bold;color:#b2ebe1" href="Alberta-Production-Brief.pdf" target="_blank" rel="noopener">Executive brief ↗</a><nav>''')
s=s.replace('</footer>', '''</footer><p style="font-size:11px;margin-top:10px">Data © Government of Alberta, Crown copyright. <a href="https://www.petrinex.ca/terms">Petrinex terms</a> · Volumes are attributed to the reporting facility operator. The public extract does not establish company-wide net production.</p>''')
(site/'index.html').write_text(s)

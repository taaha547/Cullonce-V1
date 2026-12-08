"""Record installed artifact provenance without claiming release clearance."""
import hashlib
from importlib import metadata
import json
from pathlib import Path
from adapter import ROOT

packages = []
for distribution in metadata.distributions():
    data = distribution.metadata
    notices = [str(file) for file in distribution.files or []
               if any(term in str(file).lower() for term in ('license', 'copying', 'notice'))]
    packages.append({'name': data['Name'], 'version': distribution.version,
        'license_expression': data.get('License-Expression'),
        'license_classifiers': [v for v in data.get_all('Classifier', []) if v.startswith('License')],
        'license_metadata': (data.get('License') or '')[:200], 'notice_files': notices})
report = {'facet_revision': '283259b76d84e8a0e7bdbfa75a6b37896b21b29e',
          'packages': sorted(packages, key=lambda item: item['name'].lower()),
          'archives': {}, 'release_clearance': False}
for name in ('python-3.12.10-embed-amd64.zip', 'exiftool-portable.zip'):
    file = ROOT / '.provision-cache' / name
    with file.open('rb') as stream:
        report['archives'][name] = {'bytes': file.stat().st_size,
            'sha256': hashlib.file_digest(stream, 'sha256').hexdigest()}
(ROOT / 'm1/runtime-inventory.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print(f'Recorded {len(packages)} installed distributions and interpreter/native archives')

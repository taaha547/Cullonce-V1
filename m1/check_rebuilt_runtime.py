"""Run from a freshly installed interpreter; verify packages and actual Facet reads."""
import json
from pathlib import Path
import sys
from importlib import metadata
import psutil
from adapter import ROOT, FacetHost

prefix = ROOT / '.runtime-rebuild/python'
assert Path(sys.base_prefix).resolve() == prefix.resolve()
assert sys.prefix == sys.base_prefix and not (prefix / 'pyvenv.cfg').exists()
inventory = json.loads((ROOT / 'm1/runtime-inventory.json').read_text())
expected = {p['name'].lower().replace('_', '-'): p['version'] for p in inventory['packages']}
actual = {d.metadata['Name'].lower().replace('_', '-'): d.version for d in metadata.distributions()}
assert actual == expected, 'Rebuilt packages differ from tested inventory'
import torch, cv2, rawpy, hdbscan, transformers, fastapi
modules = {name: module.__file__ for name, module in {
    'torch': torch, 'cv2': cv2, 'rawpy': rawpy, 'hdbscan': hdbscan,
    'transformers': transformers, 'fastapi': fastapi}.items()}
assert all(Path(file).is_relative_to(prefix) for file in modules.values())
report = {'python': sys.executable, 'base_prefix': sys.base_prefix,
          'packages_exact_match': True, 'package_count': len(actual), 'module_paths': modules}
host = FacetHost(ROOT / '.projects/m1-offline', ROOT / '.projects/m1-proof/photos',
                 offline=True, python_executable=sys.executable)
with host:
    photos = host.request('/api/photos?per_page=100&hide_bursts=false&hide_duplicates=false&hide_rejected=false')
    people = host.request('/api/persons')
    plan = host.request('/api/culling/plan', {'strictness': 100})
    assert photos['total'] == 8 and people['total'] == 2 and plan['total_groups'] == 2
    report.update(photos=photos['total'], people=people['total'], proposal_groups=plan['total_groups'])
report['owned_processes_stopped'] = not any(psutil.pid_exists(pid) for pid in host.owned_pids)
assert report['owned_processes_stopped']
report['success'] = True
(ROOT / 'm1/rebuild-evidence.json').write_text(json.dumps(report, indent=2))
print('Fresh offline rebuild passed: 102 matching packages; actual 8-photo, 2-person API read.', flush=True)

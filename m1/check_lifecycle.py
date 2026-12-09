"""Kill our proof host abruptly; verify Windows closes its actual server/scan tree."""
import json
import subprocess
import sys
import time

from adapter import FacetHost, ROOT, PYTHON

if '--worker' in sys.argv:
    with FacetHost(ROOT / '.projects/m1-lifecycle', ROOT / '.projects/m1-proof/photos', offline=True) as host:
        job = host.request('/api/scan/start', {'directories': [str(host.photos)]})
        print(json.dumps({'server_pid': host.proc.pid, 'scan_pid': job['pid'], 'job_id': job['job_id']}), flush=True)
        time.sleep(120)
else:
    import psutil
    process = subprocess.Popen([str(PYTHON), str(ROOT / 'm1/check_lifecycle.py'), '--worker'],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        line = process.stdout.readline()
        if not line:
            raise RuntimeError(process.stderr.read())
        result = json.loads(line)
        owned = [psutil.Process(pid) for pid in (result['server_pid'], result['scan_pid'])]
        process.kill()
        process.wait(timeout=10)
        _, alive = psutil.wait_procs(owned, timeout=15)
        result['host_abrupt_exit_cleanup'] = not alive
        (ROOT / 'm1/lifecycle-evidence.json').write_text(json.dumps(result, indent=2))
        print(json.dumps(result))
        assert not alive, 'Owned server or scan survived host termination'
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()

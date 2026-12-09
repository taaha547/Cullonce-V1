"""Real inference, native-network denial, cancellation after a saved chunk, resume.

Default: run with external networking disconnected and loopback available.
--python-offline-only exercises cancellation separately, with a weaker network guard.
No model mocks.
"""
import hashlib
import argparse
import json
import os
import shutil
import subprocess
import time
from pathlib import Path
import psutil
from adapter import ROOT, FacetHost

PROJECT = ROOT / '.projects/m1-partial-resume'
PHOTOS = PROJECT / 'photos'
ENDPOINT = '/api/photos?per_page=100&hide_bursts=false&hide_duplicates=false&hide_rejected=false'

def fingerprint():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in PHOTOS.iterdir()}

def rows(host):
    return host.request(ENDPOINT)['photos']

def wait_done(host):
    for _ in range(720):
        result = host.request('/api/scan/status?lines=500')
        if not result['running']:
            return result
        time.sleep(5)
    raise TimeoutError('Scan did not finish within one hour')

def main():
    global PROJECT, PHOTOS
    parser = argparse.ArgumentParser()
    parser.add_argument('--project', default='m1-partial-resume')
    parser.add_argument('--python-offline-only', action='store_true')
    args = parser.parse_args()
    if Path(args.project).name != args.project:
        raise ValueError('Project must be a simple directory name')
    PROJECT = ROOT / '.projects' / args.project
    PHOTOS = PROJECT / 'photos'
    PROJECT.mkdir(parents=True, exist_ok=True)
    if (PROJECT / 'facet.db').exists():
        raise RuntimeError('Existing proof DB preserved; use a new project name for another run')
    PHOTOS.mkdir(exist_ok=True)
    for name in ('astronaut-variation-0.jpg', 'astronaut-variation-1.jpg'):
        shutil.copy2(ROOT / '.projects/m1-proof/photos' / name, PHOTOS / name)
    before = fingerprint()
    report = {'checks': {}, 'originals_before': before}
    hosts = []
    try:
        host = FacetHost(PROJECT, PHOTOS, offline=True)
        hosts.append(host)
        # Explicitly disable our Python hook: OS restrictions must carry this test.
        host.env['M1_OFFLINE_GUARD'] = '1' if args.python_offline_only else '0'
        report['network_test'] = 'Python guard only' if args.python_offline_only else 'native outbound denial'
        if not args.python_offline_only:
            native = subprocess.run([str(Path(os.environ['SystemRoot']) / 'System32/curl.exe'),
                '--head', '--silent', '--show-error', '--connect-timeout', '4', '--max-time', '6',
                'https://1.1.1.1'], env=host.env, capture_output=True, text=True)
            report['native_network_probe'] = {'exit_code': native.returncode, 'stderr': native.stderr}
            assert native.returncode in (7, 28), 'Disconnect networking before running this test'
            report['checks']['native_outbound_denied_without_python_hook'] = True
        config_path = PROJECT / 'config.json'
        config = json.loads(config_path.read_text())
        config['processing'] = {'ram_chunk_size': 1, 'auto_tuning': {
            'enabled': False, 'min_ram_chunk_size': 1, 'max_ram_chunk_size': 1}}
        config_path.write_text(json.dumps(config, indent=2))
        with host:
            report['first_job'] = host.request('/api/scan/start', {'directories': [str(PHOTOS)]})
            print('Actual two-photo scan started; waiting for first saved chunk.', flush=True)
            deadline = time.monotonic() + 3600
            while time.monotonic() < deadline:
                status = host.request('/api/scan/status?lines=10')
                (PROJECT / 'latest-status.json').write_text(json.dumps(status, indent=2))
                saved = rows(host)
                if len(saved) == 1 and status['running']:
                    assert saved[0]['quality_score'] is not None
                    report['saved_before_cancel'] = saved
                    report['cancel'] = host.request('/api/scan/cancel', {
                        'job_id': report['first_job']['job_id'], 'confirm': True})
                    report['cancel_status'] = wait_done(host)
                    assert report['cancel_status']['cancel_requested']
                    assert len(rows(host)) == 1, 'Cancellation did not leave a partial collection'
                    print('Cancelled with one real analysed photo saved.', flush=True)
                    break
                if not status['running']:
                    raise AssertionError(f'No partial checkpoint observed: {status}')
                time.sleep(2)
            else:
                raise TimeoutError('No saved partial chunk within one hour')
        resumed = FacetHost(PROJECT, PHOTOS, offline=True)
        resumed.env['M1_OFFLINE_GUARD'] = host.env['M1_OFFLINE_GUARD']
        hosts.append(resumed)
        with resumed:
            assert rows(resumed) == report['saved_before_cancel'], 'Partial result changed after restart'
            report['resume_job'] = resumed.request('/api/scan/start', {'directories': [str(PHOTOS)]})
            report['resume_status'] = wait_done(resumed)
            assert report['resume_status']['exit_code'] == 0
            after = rows(resumed)
            assert len(after) == 2 and all(p['quality_score'] is not None for p in after)
            old = report['saved_before_cancel'][0]
            retained = next(p for p in after if p['path'] == old['path'])
            for key in ('date_added', 'quality_score', 'aesthetic', 'aggregate'):
                assert retained[key] == old[key], f'Saved {key} was changed'
            report['photos_after_resume'] = after
            report['checks']['partial_saved_result_survives_restart_and_resume'] = True
        report['success'] = True
    except BaseException as error:
        report['success'] = False
        report['error'] = repr(error)
        raise
    finally:
        report['originals_after'] = fingerprint()
        report['checks']['originals_unchanged'] = report['originals_after'] == before
        report['owned_pids'] = [pid for host in hosts for pid in host.owned_pids]
        report['checks']['owned_processes_stopped'] = not any(psutil.pid_exists(p) for p in report['owned_pids'])
        report['success'] = report.get('success', False) and all(report['checks'].values())
        (PROJECT / 'results.json').write_text(json.dumps(report, indent=2))
        print('Saved partial-resume evidence; success:', report['success'], flush=True)
        if not report['success'] and 'error' not in report:
            raise AssertionError('Preservation or process-cleanup check failed; see results.json')

if __name__ == '__main__':
    main()

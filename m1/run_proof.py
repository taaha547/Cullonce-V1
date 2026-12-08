"""Execute real M1 integration checks. Reports failures, never substitutes data."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import urllib.error

from adapter import FacetHost, ROOT


def hashes(folder):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir() if p.is_file()}


def wait_scan(host):
    deadline = time.monotonic() + 3600
    last = None
    while time.monotonic() < deadline:
        status = host.request('/api/scan/status?lines=15')
        marker = (status['running'], status.get('progress'), status.get('output'))
        if marker != last:
            print(json.dumps({'running': status['running'], 'progress': status.get('progress'),
                              'latest': status.get('output', [])[-2:]}), flush=True)
            last = marker
        if not status['running']:
            return status
        time.sleep(5)
    raise TimeoutError('Scan exceeded one hour')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--offline', action='store_true')
    parser.add_argument('--read-only', action='store_true')
    parser.add_argument('--cancel-first', action='store_true')
    parser.add_argument('--project', default='m1-proof')
    args = parser.parse_args()
    if Path(args.project).name != args.project:
        raise ValueError('Project must be a simple directory name')
    project = ROOT / '.projects' / args.project
    photos = ROOT / '.projects/m1-proof/photos'
    report = {'offline_requested': args.offline, 'checks': {}, 'responses': {}}
    before = hashes(photos)
    report['originals_before'] = before
    host = FacetHost(project, photos, offline=args.offline)
    restarted = None
    try:
        with host:
            try:
                host.request('/api/photos', authenticated=False)
                raise AssertionError('Unauthenticated access succeeded')
            except urllib.error.HTTPError as error:
                assert error.code in (401, 403), error.code
                report['checks']['unauthenticated_denied'] = True
            try:
                host.request('/api/culling/auto', {'dry_run': True})
                raise AssertionError('Out-of-scope mutation endpoint was exposed')
            except urllib.error.HTTPError as error:
                assert error.code == 403, error.code
                report['checks']['out_of_scope_mutations_denied'] = True
            import psutil
            listeners = [c for c in psutil.Process(host.proc.pid).net_connections(kind='inet')
                         if c.status == psutil.CONN_LISTEN]
            assert listeners and all(c.laddr.ip == '127.0.0.1' for c in listeners), 'Non-loopback or missing listener'
            report['checks']['loopback_only'] = True
            if not args.read_only:
                if args.cancel_first:
                    job = host.request('/api/scan/start', {'directories': [str(photos)]})
                    time.sleep(3)
                    report['responses']['cancel'] = host.request('/api/scan/cancel', {'job_id': job['job_id'], 'confirm': True})
                    report['responses']['cancel_status'] = wait_scan(host)
                    assert report['responses']['cancel']['stop_requested']
                    assert report['responses']['cancel_status']['cancel_requested']
                    report['checks']['cancellation_observed'] = True
                report['responses']['scan_job'] = host.request('/api/scan/start', {'directories': [str(photos)]})
                status = wait_scan(host)
                report['responses']['scan_status'] = host.request('/api/scan/status?lines=500')
                assert status['exit_code'] == 0, 'Facet scan failed; see scan_status output'
                report['responses']['clustering'] = host.run_cli('--cluster-faces-incremental')
            for label, endpoint in {
                'photos': '/api/photos?per_page=100&hide_bursts=false&hide_duplicates=false&hide_rejected=false',
                'people': '/api/persons', 'similar_groups': '/api/similar-groups',
                'burst_groups': '/api/burst-groups', 'ranker': '/api/ranker/status',
                'runs': '/api/scan/runs',
            }.items():
                report['responses'][label] = host.request(endpoint)
            report['responses']['culling_plan'] = host.request('/api/culling/plan', {'strictness': 100})
            records = report['responses']['photos']
            assert records['total'] > 0, 'No analysed photographs returned'
            assert not records['has_more'], 'Fixture result was truncated'
            assert all(p.get('aesthetic') is not None and p.get('quality_score') is not None
                       and p.get('aggregate') is not None for p in records['photos']), 'Missing quality/ranking measurements'
            assert report['responses']['people']['total'] > 0, 'No actual person cluster returned'
            assert report['responses']['similar_groups']['total_groups'] > 0, 'No actual similarity group returned'
            assert report['responses']['culling_plan']['total_groups'] > 0, 'No genuine culling proposal returned'
            assert not report['responses']['culling_plan']['truncated'], 'Culling proposal was truncated'
            report['checks']['retrieved_actual_api_responses'] = True
        saved = report['responses']['photos']
        with FacetHost(project, photos, offline=args.offline) as restarted:
            reopened = restarted.request('/api/photos?per_page=100&hide_bursts=false&hide_duplicates=false&hide_rejected=false')
            report['checks']['restart_same_photo_response'] = saved == reopened
            assert saved == reopened, 'Photo response changed after restart'
        report['success'] = True
    except BaseException as error:
        report['success'] = False
        report['error'] = repr(error)
        raise
    finally:
        import psutil
        report['originals_after'] = hashes(photos)
        report['checks']['originals_unchanged'] = before == report['originals_after']
        report['owned_pids'] = host.owned_pids + (restarted.owned_pids if restarted else [])
        report['checks']['owned_processes_stopped'] = not any(psutil.pid_exists(pid) for pid in report['owned_pids'])
        if not all(report['checks'].values()):
            report['success'] = False
        report['interpreter'] = {'executable': sys.executable, 'base_prefix': sys.base_prefix, 'paths': sys.path}
        destination = project / ('offline-results.json' if args.offline else 'results.json')
        serialized = json.dumps(report, indent=2)
        destination.write_text(serialized, encoding='utf-8')
        history = project / 'evidence-history'
        history.mkdir(exist_ok=True)
        (history / f'{time.time_ns()}.json').write_text(serialized, encoding='utf-8')
        print(f'Actual result saved: {destination}', flush=True)
        if report.get('success'):
            responses = report['responses']
            keeps = [Path(path).name for group in responses['culling_plan']['groups'] for path in group['plan']['keep_paths']]
            print(f"PASS: {responses['photos']['total']} analysed photos, {responses['people']['total']} people, "
                  f"{responses['similar_groups']['total_groups']} similarity groups.", flush=True)
            print('Proposed group keepers: ' + ', '.join(keeps), flush=True)
            print('Ungrouped photos are outside this group-only proposal. Originals unchanged; restart and cleanup checked.', flush=True)
        elif 'error' not in report:
            raise AssertionError('M1 acceptance check failed; see saved evidence')


if __name__ == '__main__':
    main()

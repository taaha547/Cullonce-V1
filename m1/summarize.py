"""Produce compact, reproducible evidence from actual saved API receipts."""
import json
from pathlib import Path
from adapter import ROOT

project = ROOT / '.projects/m1-offline'
scan = json.loads((project / 'fresh-offline-analysis.json').read_text())
readback = json.loads((project / 'offline-results.json').read_text())
assert scan['success'] and readback['success']
responses = readback['responses']
photos = responses['photos']['photos']
groups = responses['culling_plan']['groups']
summary = {
    'status': 'bounded M1 proof passed; release gates remain',
    'scan_job_id': scan['responses']['scan_job']['job_id'],
    'scan_exit_code': scan['responses']['scan_status']['exit_code'],
    'scan_elapsed_seconds': scan['responses']['scan_status']['elapsed_seconds'],
    'cancel_job_id': scan['responses']['cancel']['job_id'],
    'cancel_stop_requested': scan['responses']['cancel']['stop_requested'],
    'cancel_observed': scan['responses']['cancel_status']['cancel_requested'],
    'scan_checks': scan['checks'], 'readback_checks': readback['checks'],
    'photos': len(photos), 'people': responses['people']['total'],
    'similarity_groups': responses['similar_groups']['total_groups'],
    'burst_groups': responses['burst_groups']['total_groups'],
    'personal_ranker': responses['ranker'],
    'measurements': [{'filename': p['filename'], 'aesthetic': p['aesthetic'],
        'quality': p['quality_score'], 'aggregate': p['aggregate'],
        'faces': p['face_count']} for p in photos],
    'proposed_group_keepers': [Path(path).name for group in groups for path in group['plan']['keep_paths']],
    'proposal_groups': len(groups), 'proposal_truncated': responses['culling_plan']['truncated'],
    'original_sha256': scan['originals_after'],
    'limitations': ['Two source photographs plus six disclosed variants; no accuracy/scale benchmark.',
        'Group proposals do not select ungrouped photos or satisfy future collection targets.',
        'Offline guard covers Python sockets; physical disconnection and native network isolation untested.',
        'Cancellation exercised during initialization, not at every inference/checkpoint boundary.',
        'Personal taste untrained; optional expression, saliency, OFIQ and VLM metrics unverified.',
        'Clean-machine installer and complete artifact redistribution clearance remain release gates.'],
}
(ROOT / 'm1/acceptance-summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
print(json.dumps({key: summary[key] for key in ('status', 'photos', 'people', 'similarity_groups', 'proposed_group_keepers')}))

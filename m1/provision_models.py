"""Provision upstream-selected commercial models; no custom inference."""
import hashlib
import json
import os
from pathlib import Path

from adapter import ROOT, environment

os.environ.update(environment(ROOT / '.projects/m1-proof'))
from huggingface_hub import snapshot_download
from models.weights import (download_weights, pretrained_model_path,
    YUNET_WEIGHTS_FILENAME, YUNET_WEIGHTS_URL, YUNET_WEIGHTS_SHA256,
    SFACE_WEIGHTS_FILENAME, SFACE_WEIGHTS_URL, SFACE_WEIGHTS_SHA256)

manifest = {'repositories': [], 'files': []}
for repo, revision in (
    ('q-future/Q-ReAlign-Mini-0.8B', 'fe1f45a7574c9e9d908875af9f7e90cb946aa19f'),
    ('laion/CLIP-ViT-L-14-laion2B-s32B-b82K', '1627032197142fbe2a7cfec626f4ced3ae60d07a'),
):
    print(f'Provisioning {repo} at {revision}', flush=True)
    path = snapshot_download(repo, revision=revision,
        allow_patterns=['*.json', '*.txt', '*.model', '*.safetensors', 'README.md', 'LICENSE*', '*.jinja'],
        max_workers=2)
    # Facet uses the model's normal main reference; pin that cache reference to
    # the exact provisioned revision for offline resolution.
    reference = Path(path).parents[1] / 'refs/main'
    reference.parent.mkdir(parents=True, exist_ok=True)
    reference.write_text(revision)
    manifest['repositories'].append({'repo': repo, 'revision': revision})
    for file in Path(path).rglob('*'):
        if file.is_file():
            with file.open('rb') as handle:
                digest = hashlib.file_digest(handle, 'sha256').hexdigest()
            manifest['files'].append({'path': str(file.relative_to(ROOT)), 'sha256': digest, 'bytes': file.stat().st_size})
for name, url, digest in ((YUNET_WEIGHTS_FILENAME, YUNET_WEIGHTS_URL, YUNET_WEIGHTS_SHA256),
                          (SFACE_WEIGHTS_FILENAME, SFACE_WEIGHTS_URL, SFACE_WEIGHTS_SHA256)):
    download_weights(url, pretrained_model_path(name), digest)
    manifest['files'].append({'path': str(pretrained_model_path(name).relative_to(ROOT)), 'sha256': digest, 'url': url})
(ROOT / 'm1/models-manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
print('Model provisioning complete', flush=True)

"""Download two licensed real photos; make explicitly labelled test variations."""
from datetime import datetime, timedelta
import hashlib
import json
import urllib.request
from PIL import Image, ImageEnhance
from adapter import ROOT

folder = ROOT / '.projects/m1-proof/photos'
folder.mkdir(parents=True, exist_ok=True)
expected = json.loads((ROOT / 'm1/fixtures-manifest.json').read_text())['files']
for source in ('astronaut', 'camera'):
    file = folder / (source + '.png')
    if not file.exists():
        url = f'https://raw.githubusercontent.com/scikit-image/scikit-image/v0.25.2/skimage/data/{source}.png'
        urllib.request.urlretrieve(url, file)
    if hashlib.sha256(file.read_bytes()).hexdigest() != expected[file.name]:
        raise ValueError(f'Source checksum mismatch: {file.name}')
    image = Image.open(file).convert('RGB')
    for i, factor in enumerate((0.9, 1.0, 1.1)):
        destination = folder / f'{source}-variation-{i}.jpg'
        if not destination.exists():
            exif = Image.Exif()
            exif[36867] = (datetime(2024, 1, 1, 12, 0) + timedelta(seconds=i + (0 if source == 'astronaut' else 60))).strftime('%Y:%m:%d %H:%M:%S')
            ImageEnhance.Brightness(image).enhance(factor).save(destination, quality=92, exif=exif)
        if hashlib.sha256(destination.read_bytes()).hexdigest() != expected[destination.name]:
            raise ValueError(f'Fixture checksum mismatch: {destination.name}')
print('Eight photographic fixtures verified; existing files were not changed.')

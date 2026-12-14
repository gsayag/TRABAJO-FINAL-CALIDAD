"""Archive verified evidence without overwriting an existing destination."""
from pathlib import Path
import csv
import hashlib
import os
import shutil
import sys

source = Path(sys.argv[1]).resolve()
target = Path(sys.argv[2]).resolve()
if target.exists():
    raise SystemExit('Destination already exists; no files overwritten.')
manifest = source / 'MANIFIESTO_SHA256.csv'
with manifest.open(encoding='utf-8-sig', newline='') as stream:
    entries = list(csv.DictReader(stream))

def digest(path):
    with open(path, 'rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def extended(path):
    value = str(path)
    return '\\\\?\\' + value if os.name == 'nt' else value

for entry in entries:
    if digest(extended(source / entry['Archivo'])) != entry['SHA256']:
        raise SystemExit('Source verification failed: ' + entry['Archivo'])
shutil.copytree(extended(source), extended(target))
for entry in entries:
    if digest(extended(target / entry['Archivo'])) != entry['SHA256']:
        raise SystemExit('Destination verification failed: ' + entry['Archivo'])
print(f'Copied and SHA-256 verified {len(entries)} files: {target}')

"""Fetch the pinned public source files and probability data."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from emob_netz.source_download import fetch


def main():
    manifest = json.loads((ROOT/'data/simbev_manifest.json').read_text())
    raw = ROOT/'data/raw/simbev_audit'
    raw.mkdir(parents=True, exist_ok=True)
    jobs = [
        ('source.zip', f"https://codeload.github.com/rl-institut/simbev/zip/{manifest['source_commit']}", manifest['source_zip_sha256'], 12_000_000),
        ('probability.zip', 'https://zenodo.org/api/records/7609683/files/probability.zip/content', manifest['probability_sha256'], 5_000_000),
    ]
    with requests.Session() as session:
        for name, url, expected, limit in jobs:
            path = raw/name
            body = path.read_bytes() if path.exists() else fetch(session,url,max_bytes=limit)[0]
            if hashlib.sha256(body).hexdigest() != expected:
                raise ValueError(f'Source version or checksum mismatch: {name}. The existing file was retained')
            if name == 'probability.zip' and 'md5:'+hashlib.md5(body).hexdigest() != manifest['publisher_checksum']:
                raise ValueError('Probability data checksum mismatch')
            if not path.exists():
                path.write_bytes(body)
            print(name,len(body),'verified',flush=True)
    with zipfile.ZipFile(raw/'source.zip') as archive:
        prefix = archive.namelist()[0].split('/')[0]+'/'
        for member in archive.infolist():
            rel = member.filename.removeprefix(prefix)
            if not rel or member.is_dir():
                continue
            path = Path(rel)
            if path.is_absolute() or '..' in path.parts:
                raise ValueError('Invalid path in the source archive')
            if not (rel.startswith(('simbev/','scenarios/default/')) or rel in ['LICENSE','README.md','requirements.txt','setup.py']):
                continue
            target = raw/'source'/path
            body = archive.read(member)
            if target.exists() and target.read_bytes() != body:
                raise ValueError(f'Extracted source changed: {rel}. The file was retained for review')
            if not target.exists():
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(body)


if __name__=='__main__':main()

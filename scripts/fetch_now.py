"""Fetch the public NOW survey and its variable dictionary without an account."""
import hashlib
import argparse
import json
from pathlib import Path
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from zoneinfo import ZoneInfo
import requests

ROOT = Path(__file__).resolve().parents[1]
CATALOG_ID = 'einfach-zu-hause-laden-studie-zum-ladeverhalten-von-privatpersonen-mit-elektrofahrzeug-und-eige'
CATALOG_API = f'https://www.govdata.de/ckan/api/3/action/package_show?id={CATALOG_ID}'
MAX_BYTES = 40_000_000
CHUNK_BYTES = 1_048_576


def fetch_range(url, start, end, expected, tag, deadline):
    for attempt in range(3):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError('Time limit reached; the existing partial file was retained')
        try:
            headers = {'Accept-Encoding': 'identity', 'Range': f'bytes={start}-{end}', 'If-Range': tag}
            with requests.get(url, headers=headers, stream=True, timeout=(10, min(45, remaining))) as response:
                response.raise_for_status()
                match = re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)', response.headers.get('Content-Range', ''))
                if (response.status_code != 206 or not match
                        or tuple(map(int, match.groups())) != (start, end, expected)
                        or response.headers.get('ETag') != tag):
                    raise ValueError('Source file changed or byte range mismatch. The transfer was not appended')
                chunks, size = [], 0
                for block in response.iter_content(16384):
                    size += len(block)
                    if size > end-start+1:
                        raise ValueError('Response contains data outside the requested range')
                    chunks.append(block)
                    if time.monotonic() > deadline:
                        raise TimeoutError('Time limit reached; the existing partial file was retained')
                if size != end-start+1:
                    raise ValueError('Incomplete byte range')
                return b''.join(chunks)
        except requests.RequestException:
            if attempt == 2:
                raise


def download(session, url, path, transfer_seconds=1800):
    deadline = time.monotonic() + transfer_seconds
    partial = path.with_suffix(path.suffix + '.part')
    tag_path = path.with_suffix(path.suffix + '.etag')
    response = session.head(url, headers={'Accept-Encoding': 'identity'}, timeout=(10, 30))
    response.raise_for_status()
    expected = int(response.headers.get('content-length', 0))
    tag = response.headers.get('ETag')
    if not 0 < expected <= MAX_BYTES or not tag or tag.startswith('W/'):
        raise ValueError('Expected less than 40 MB and a strong publisher ETag')
    offset = partial.stat().st_size if partial.exists() else 0
    if offset and (not tag_path.exists() or tag_path.read_text() != tag):
        raise ValueError('Partial file version does not match. Versions are not combined')
    if offset > expected:
        raise ValueError('Partial file is larger than the source')
    tag_path.write_text(tag)
    # Parallel readers fetch bounded ranges and one writer appends them in order.
    # Preserve the contiguous prefix on failure.
    with ThreadPoolExecutor(max_workers=4) as executor:
        while offset < expected:
            ranges = [(start, min(start+CHUNK_BYTES-1, expected-1))
                      for start in range(offset, min(offset+4*CHUNK_BYTES, expected), CHUNK_BYTES)]
            jobs = [executor.submit(fetch_range, url, start, end, expected, tag, deadline)
                    for start, end in ranges]
            blocks = [job.result() for job in jobs]
            with partial.open('ab') as stream:
                for block in blocks:
                    stream.write(block)
                    offset += len(block)
            print(f'{offset / 1e6:.1f} / {expected / 1e6:.1f} MB verified', flush=True)
    return partial.read_bytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--transfer-budget-seconds', type=int, default=1800)
    args = parser.parse_args()
    if not 30 <= args.transfer_budget_seconds <= 7200:
        parser.error('Specify a timeout between 30 and 7200 seconds')
    raw = ROOT / 'data/raw/now'
    raw.mkdir(parents=True, exist_ok=True)
    entries = {}
    with requests.Session() as session:
        metadata_response = session.get(CATALOG_API, timeout=(10, 20))
        metadata_response.raise_for_status()
        catalog = metadata_response.json()['result']
        for resource in catalog['resources']:
            url = resource['url']
            if not url.startswith('https://d1269bxe5ubfat.cloudfront.net/Studie_privLIS/'):
                raise ValueError('Unexpected publisher resource URL')
            if resource.get('license') != 'http://dcat-ap.de/def/licenses/cc-by/4.0':
                raise ValueError('Expected an explicit CC BY 4.0 resource license')
            name = 'metadata.xlsx' if url.endswith('.xlsx') else 'survey.csv'
            if name in entries or not url.endswith(('.xlsx', '.csv')):
                raise ValueError('Unknown or duplicate source format')
            path = raw / name
            try:
                body = path.read_bytes() if path.exists() else download(session, url, path, args.transfer_budget_seconds)
                if name.endswith('.xlsx') and not body.startswith(b'PK'):
                    raise ValueError('Expected an XLSX ZIP container')
                if name.endswith('.csv'):
                    columns = body.splitlines()[0].decode('utf-8-sig').split(';')
                    if not {'FPL8', 'FF2[SQ001]', 'FF2[SQ002]'}.issubset(columns):
                        raise ValueError('Expected the NOW technical survey columns')
                if not path.exists():
                    path.write_bytes(body)
                entries[name] = {'url': url, 'license': resource['license'],
                                 'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest(),
                                 'status': 'available_locally'}
            except (requests.RequestException, ValueError, TimeoutError) as error:
                partial = path.with_suffix(path.suffix + '.part')
                entries[name] = {'url': url, 'license': resource['license'],
                                 'status': 'partial' if partial.exists() else 'unavailable',
                                 'partial_bytes': partial.stat().st_size if partial.exists() else 0,
                                 'error': str(error)}
            print(name, entries[name]['status'], flush=True)
    report = {'checked': datetime.now(ZoneInfo('Europe/Berlin')).date().isoformat(),
              'publisher': 'NOW GmbH / Nationale Leitstelle Ladeinfrastruktur',
              'catalog_url': f'https://www.govdata.de/suche/daten/{CATALOG_ID}',
              'catalog_api_url': CATALOG_API, 'files': entries,
              'usage': 'Selbstauskunft. Für die Auswertung nur technische Spalten eines vollständigen Downloads verwenden. Keine Standort- oder Personenkennungen exportieren.'}
    report_file = raw / 'einfach_zu_hause_laden.pdf'
    if report_file.exists():
        report['report'] = {
            'url': 'https://www.now-gmbh.de/wp-content/uploads/2025/01/Einfach-zu-Hause-laden_Studie_Leitstelle-Ladeinfrastruktur.pdf',
            'bytes': report_file.stat().st_size,
            'sha256': hashlib.sha256(report_file.read_bytes()).hexdigest(),
        }
    (ROOT / 'data/now_manifest.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    return all(entry['status'] == 'available_locally' for entry in entries.values())


if __name__ == '__main__':
    raise SystemExit(0 if main() else 1)

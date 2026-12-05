"""Check resumed source downloads for duplicate data and mixed versions."""
import importlib.util
from pathlib import Path
import re
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

SPEC = importlib.util.spec_from_file_location('fetch_now', Path(__file__).resolve().parents[1] / 'scripts/fetch_now.py')
now = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(now)


class Response:
    status_code = 206

    def __init__(self, start, end, body, tag='"same-version"'):
        self.body = body[start:end+1]
        self.headers = {'ETag': tag, 'Content-Range': f'bytes {start}-{end}/{len(body)}'}

    def raise_for_status(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def iter_content(self, size):
        yield self.body


class DownloadTests(unittest.TestCase):
    def setUp(self):
        self.body = b'abcdefghijklmnop'
        self.session = Mock()
        self.session.head.return_value.headers = {'content-length': '16', 'ETag': '"same-version"'}

    def test_resume_preserves_order_and_does_not_duplicate_prefix(self):
        starts = []

        def get(url, headers, **kwargs):
            start, end = map(int, re.fullmatch(r'bytes=(\d+)-(\d+)', headers['Range']).groups())
            starts.append(start)
            if start == 2:
                time.sleep(.01)  # Later ranges finish first.
            return Response(start, end, self.body)

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'survey.csv'
            path.with_suffix('.csv.part').write_bytes(self.body[:2])
            path.with_suffix('.csv.etag').write_text('"same-version"')
            with patch.object(now, 'CHUNK_BYTES', 4), patch.object(now.requests, 'get', side_effect=get):
                result = now.download(self.session, 'https://example.test/survey', path)
            self.assertEqual(result, self.body)
            self.assertCountEqual(starts, [2, 6, 10, 14])

    def test_changed_source_cannot_modify_saved_prefix(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'survey.csv'
            partial = path.with_suffix('.csv.part')
            partial.write_bytes(self.body[:2])
            path.with_suffix('.csv.etag').write_text('"different-version"')
            with patch.object(now.requests, 'get') as request:
                with self.assertRaisesRegex(ValueError, 'Partial file version does not match'):
                    now.download(self.session, 'https://example.test/survey', path)
                request.assert_not_called()
            self.assertEqual(partial.read_bytes(), self.body[:2])

    def test_server_range_or_version_mismatch_is_rejected(self):
        for response in [Response(1, 4, self.body), Response(0, 3, self.body, tag='"changed"')]:
            with self.subTest(headers=response.headers), patch.object(now.requests, 'get', return_value=response):
                with self.assertRaisesRegex(ValueError, 'byte range mismatch'):
                    now.fetch_range('https://example.test/survey', 0, 3, 16, '"same-version"', time.monotonic()+10)


if __name__ == '__main__':
    unittest.main()

"""Download study inputs with bounded response sizes."""

MAX_BYTES = 25_000_000


def fetch(session, url, params=None, max_bytes=MAX_BYTES):
    """Download a response in chunks up to a maximum payload size."""
    with session.get(url, params=params, stream=True, timeout=(10, 60)) as r:
        r.raise_for_status()
        chunks, size = [], 0
        for chunk in r.iter_content(65536):
            size += len(chunk)
            if size > max_bytes:
                raise ValueError(f"Response exceeds {max_bytes} bytes")
            chunks.append(chunk)
        body = b"".join(chunks)
        return body, r.url

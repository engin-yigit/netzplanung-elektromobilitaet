"""Compute the identifier of the scientific study protocol."""

import gzip
import hashlib
import json


def protocol_digest(path):
    """Share the original identifier only with the documented translation."""
    current_digest = hashlib.sha256(path.read_bytes()).hexdigest()
    archive = path.parent / "protokollarchiv"
    record = json.loads((archive / "pruefsummen.json").read_text())[path.name]
    if current_digest != record["deutsch_sha256"]:
        return current_digest
    original = gzip.decompress((archive / (path.name + ".gz")).read_bytes())
    digest = hashlib.sha256(original).hexdigest()
    if digest != record["original_sha256"]:
        raise ValueError(f"Original protocol is corrupt: {path.name}")
    return digest


# src/glfm/packages.py
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
"""The validation reports inside the packed datasets.

The reports are in the extra field of the gzip header (RFC 1952), and not in the
JSON, where every key is a language. Programs that read the dataset skip the
field, so the reports change nothing for them.
"""

import gzip
import struct
from pathlib import Path

from glfm.errors import DataError

# The subfields of the extra field, and the ends of the names of the reports
REPORT_FIELDS = {b"GM": ".md", b"GH": ".html"}

# The header without optional fields, and the flag that tells of the extra field
HEADER_SIZE = 10
EXTRA_FLAG = 4
MAX_EXTRA_BYTES = 0xFFFF


def report_path(dataset: Path, ending: str) -> Path:
    """Return the path of a report that is next to its dataset."""
    name = dataset.name.removesuffix(".gz").removesuffix(".json")
    return dataset.with_name(f"{name}_validation_report{ending}")


def add_reports(package: bytes, reports: dict[str, bytes]) -> bytes:
    """Return the packed dataset with the reports in its header.

    The keys of the reports are the ends of their names, such as .md.
    """
    extra = b"".join(
        field + struct.pack("<H", len(reports[ending])) + reports[ending]
        for field, ending in REPORT_FIELDS.items()
        if len(reports[ending]) <= MAX_EXTRA_BYTES
    )
    if len(extra) > MAX_EXTRA_BYTES or any(
        len(report) > MAX_EXTRA_BYTES for report in reports.values()
    ):
        raise DataError("The reports are too long for the package", source="gzip")
    # Packed again, so that the header has no other optional fields.
    plain = gzip.compress(gzip.decompress(package), mtime=0)
    return (
        plain[:3] + bytes([plain[3] | EXTRA_FLAG]) + plain[4:HEADER_SIZE]
        + struct.pack("<H", len(extra)) + extra + plain[HEADER_SIZE:]
    )


def read_reports(package: bytes) -> dict[str, bytes]:
    """Return the reports in the header. An old package has none of them."""
    if package[:2] != b"\x1f\x8b" or len(package) < HEADER_SIZE + 2:
        return {}
    if not package[3] & EXTRA_FLAG:
        return {}
    size = struct.unpack_from("<H", package, HEADER_SIZE)[0]
    extra = package[HEADER_SIZE + 2:HEADER_SIZE + 2 + size]
    reports = {}
    while len(extra) >= 4:
        field, length = extra[:2], struct.unpack_from("<H", extra, 2)[0]
        if field in REPORT_FIELDS and len(extra) >= 4 + length:
            reports[REPORT_FIELDS[field]] = extra[4:4 + length]
        extra = extra[4 + length:]
    return reports


def write_reports(package: bytes, dataset: Path) -> None:
    """Write the reports of the package next to the dataset.

    The reports of an older dataset are removed, if the package has none.
    """
    reports = read_reports(package)
    for ending in REPORT_FIELDS.values():
        path = report_path(dataset, ending)
        if ending in reports:
            tmp = path.with_name(path.name + ".tmp")
            tmp.write_bytes(reports[ending])
            tmp.replace(path)
        else:
            path.unlink(missing_ok=True)

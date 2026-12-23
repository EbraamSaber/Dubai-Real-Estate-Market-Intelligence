import gzip
import json

import pytest

import decode_monthly
import download


def monthly(rows, n=None):
    body = {"cols": ["day"], "rows": rows, "dict": {}, "n": len(rows) if n is None else n, "month": "2025-01"}
    return gzip.compress(json.dumps(body).encode())


def test_validate_accepts_a_well_formed_month():
    download.validate("2025-01.json.gz", monthly([[1], [2]]))


@pytest.mark.parametrize("name, content", [
    ("a.parquet", b"<html>error</html>"), ("a.pdf", b"<html>"), ("a.csv", b""),
    ("2025-01.json.gz", monthly([[1]], n=5)),
])
def test_validate_rejects_bad_files(name, content):
    with pytest.raises(ValueError):
        download.validate(name, content)


def test_month_range_crosses_years():
    assert list(download.month_range("2025-11", "2026-02")) == ["2025-11", "2025-12", "2026-01", "2026-02"]


def test_decode_uses_the_files_own_dictionary_and_treats_minus_one_as_missing():
    cols = list(decode_monthly.RENT_TYPES)
    row = [3, 12, 1, "77", 0, -1, 0, 0, 0, 800, 60000, 1, 1]
    payload = {"month": "2025-01", "cols": cols, "rows": [row],
               "dict": {"p": ["first", "Tower B"], "a": ["Marina"], "c": [], "r": ["1 B/R"], "k": ["Flat"],
                        "u": ["Residential"]}}
    record = decode_monthly.decode(payload, decode_monthly.RENT_CODES, decode_monthly.RENT_TYPES).to_pylist()[0]
    assert (record["project"], record["area"], record["ptype"], record["usage"]) == (
        "Tower B", "Marina", "Flat", "Residential")
    assert record["community"] is None


def test_decode_fails_loudly_when_columns_change():
    payload = {"month": "2025-01", "cols": ["day"], "rows": [[1]], "dict": {}}
    with pytest.raises(ValueError, match="column set changed"):
        decode_monthly.decode(payload, decode_monthly.RENT_CODES, decode_monthly.RENT_TYPES)

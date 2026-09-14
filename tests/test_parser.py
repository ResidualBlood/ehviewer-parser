import pytest
from ehviewer_parser import (
    MAX_PAGES,
    SpiderInfo,
    SpiderPageEntry,
    natural_key,
    parse_spider_info,
    strip_gid_prefix,
)


def test_strip_gid_prefix_with_gid():
    assert strip_gid_prefix("12345-My Gallery", gid=12345) == "My Gallery"
    assert strip_gid_prefix("12345_My Gallery", gid=12345) == "My Gallery"
    assert strip_gid_prefix("12345 My Gallery", gid=12345) == "My Gallery"
    assert strip_gid_prefix("12345-12345-My Gallery", gid=12345) == "My Gallery"
    assert strip_gid_prefix("12345", gid=12345) == ""
    assert strip_gid_prefix("", gid=12345) == ""
    # Should not strip if gid doesn't match
    assert strip_gid_prefix("99999-My Gallery", gid=12345) == "99999-My Gallery"


def test_strip_gid_prefix_generic():
    assert strip_gid_prefix("12345-My Gallery") == "My Gallery"
    assert strip_gid_prefix("9876_Another Gallery") == "Another Gallery"
    assert strip_gid_prefix("001 Title") == "Title"
    assert strip_gid_prefix("111-222-Deep Title") == "Deep Title"
    assert strip_gid_prefix("") == ""
    assert strip_gid_prefix("NoPrefix") == "NoPrefix"


def test_natural_key_sorting():
    filenames = ["10.jpg", "1.jpg", "2.jpg", "20.jpg", "03.jpg"]
    sorted_files = sorted(filenames, key=natural_key)
    assert sorted_files == ["1.jpg", "2.jpg", "03.jpg", "10.jpg", "20.jpg"]

    mixed = ["page_1.png", "page_10.png", "page_2.png"]
    assert sorted(mixed, key=natural_key) == ["page_1.png", "page_2.png", "page_10.png"]


def test_parse_spider_info_version1():
    raw = """VERSION1
0
10001
tokenABC123
0
5
0
10
0 tok001
1 tok002
"""
    info = parse_spider_info(raw)
    assert isinstance(info, SpiderInfo)
    assert info.version == "VERSION1"
    assert info.start_page == 0
    assert info.gid == 10001
    assert info.token == "tokenABC123"
    assert info.mode == 0
    assert info.preview_pages == 5
    assert info.preview_per_page is None
    assert info.pages == 10
    assert len(info.page_entries) == 2
    assert info.p_tokens == ["tok001", "tok002"]
    assert any("missing pToken entries" in w for w in info.warnings)

    meta = info.source_meta()
    assert meta["gid"] == 10001
    assert meta["p_tokens"] == ["tok001", "tok002"]
    assert len(meta["page_entries"]) == 2


def test_parse_spider_info_version2():
    raw = """VERSION2
a
20002
tokenXYZ789
1
3
20
2
0 ptok0
1 ptok1
"""
    info = parse_spider_info(raw)
    assert info.version == "VERSION2"
    assert info.start_page == 10  # 0xa
    assert info.gid == 20002
    assert info.token == "tokenXYZ789"
    assert info.mode == 1
    assert info.preview_pages == 3
    assert info.preview_per_page == 20
    assert info.pages == 2
    assert len(info.page_entries) == 2
    assert info.warnings == []
    assert info.p_tokens == ["ptok0", "ptok1"]


def test_parse_spider_info_no_version_marker():
    raw = """0
30003
token333
0
2
0
2
0 p0
1 p1
"""
    info = parse_spider_info(raw)
    assert info.version == "VERSION1"
    assert info.gid == 30003
    assert info.token == "token333"
    assert info.pages == 2
    assert len(info.page_entries) == 2


def test_parse_spider_info_errors():
    # Empty string
    with pytest.raises(ValueError, match="empty .ehviewer"):
        parse_spider_info("")

    # Unsupported version
    with pytest.raises(ValueError, match="unsupported SpiderInfo version"):
        parse_spider_info("VERSION3\n0\n1\ntok\n0\n0\n1\n")

    # Incomplete header
    with pytest.raises(ValueError, match="malformed VERSION1 header"):
        parse_spider_info("VERSION1\n0\n1\ntok\n")

    # Malformed fields
    with pytest.raises(ValueError, match="malformed VERSION1 header fields"):
        parse_spider_info("VERSION1\nnothex\n1\ntok\n0\n0\n0\n1\n")

    # Invalid gid / token
    with pytest.raises(ValueError, match="invalid start_page, gid, or token"):
        parse_spider_info("VERSION1\n0\n0\ntok\n0\n0\n0\n1\n")
    with pytest.raises(ValueError, match="invalid start_page, gid, or token"):
        parse_spider_info("VERSION1\n0\n100\ninvalid token!\n0\n0\n0\n1\n")

    # Invalid pages
    with pytest.raises(ValueError, match="invalid page counts"):
        parse_spider_info("VERSION1\n0\n100\ntok\n0\n0\n0\n0\n")
    with pytest.raises(ValueError, match="invalid page counts"):
        parse_spider_info(f"VERSION1\n0\n100\ntok\n0\n0\n0\n{MAX_PAGES + 1}\n")

    # Invalid preview_per_page in VERSION2
    with pytest.raises(ValueError, match="invalid preview_per_page"):
        parse_spider_info("VERSION2\n0\n100\ntok\n0\n0\n-1\n1\n")


def test_parse_spider_info_page_entry_warnings():
    raw = """VERSION2
0
50005
token555
0
1
10
5
0 tok0
0 dup0
1 tok1
99 out_of_range
not_an_int ptoken
1_part
2 invalid_token!
"""
    info = parse_spider_info(raw)
    assert len(info.page_entries) == 2
    assert info.page_entries[0] == SpiderPageEntry(0, "tok0")
    assert info.page_entries[1] == SpiderPageEntry(1, "tok1")
    # Check warning messages
    warnings_text = "\n".join(info.warnings)
    assert "duplicate page index 0" in warnings_text
    assert "page index 99 out of range" in warnings_text
    assert "missing pToken" in warnings_text
    assert "invalid page index" in warnings_text
    assert "invalid pToken" in warnings_text
    assert "extra page entry lines" in warnings_text

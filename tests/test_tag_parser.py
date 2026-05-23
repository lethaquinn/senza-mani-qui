"""
Tag parser unit tests.
Verifies that director tags are correctly intercepted from streaming chunks,
including tags split across chunk boundaries.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from pipeline import TagParser


def test_basic_tag_extraction():
    parser = TagParser()
    result = parser.process_chunk("hello [scene:wide] world")
    assert result == "hello  world"
    assert parser.tag_log == [("scene", "wide")]


def test_split_tag_across_chunks():
    parser = TagParser()
    r1 = parser.process_chunk("text [sce")
    r2 = parser.process_chunk("ne:close] more")
    assert r1 == "text "
    assert r2 == " more"
    assert parser.tag_log == [("scene", "close")]


def test_multiple_tags():
    parser = TagParser()
    result = parser.process_chunk("[record:start] hello [scene:wide] world [record:stop]")
    assert "hello" in result
    assert "world" in result
    assert "[" not in result
    assert len(parser.tag_log) == 3


def test_flush():
    parser = TagParser()
    parser.process_chunk("text [partial")
    remaining = parser.flush()
    assert "[" not in remaining or "partial" in remaining


def test_no_tags():
    parser = TagParser()
    result = parser.process_chunk("just normal text")
    assert result == "just normal text"
    assert parser.tag_log == []


def test_reset():
    parser = TagParser()
    parser.process_chunk("[scene:wide] text")
    parser.reset()
    assert parser.buffer == ""
    assert parser.tag_log == []


if __name__ == "__main__":
    test_basic_tag_extraction()
    test_split_tag_across_chunks()
    test_multiple_tags()
    test_flush()
    test_no_tags()
    test_reset()
    print("All tests passed.")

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
    assert len(parser.tag_log) == 1
    assert parser.tag_log[0][0] == "scene"
    assert parser.tag_log[0][1] == "wide"


def test_split_tag_across_chunks():
    parser = TagParser()
    r1 = parser.process_chunk("text [sce")
    r2 = parser.process_chunk("ne:close] more")
    assert r1 == "text "
    assert r2 == " more"
    assert len(parser.tag_log) == 1
    assert parser.tag_log[0][:2] == ("scene", "close")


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


def test_v3_single_word_tags():
    parser = TagParser()
    result = parser.process_chunk("I'm here [collarbone] breathing into you")
    assert result == "I'm here  breathing into you"
    assert len(parser.tag_log) == 1
    assert parser.tag_log[0][0] == "collarbone"
    assert parser.tag_log[0][1] == ""


def test_v3_multiple_tags():
    parser = TagParser()
    result = parser.process_chunk("[fingers] your hands [beat] still [wide]")
    assert "[" not in result
    assert len(parser.tag_log) == 3
    tags = [(t, v) for t, v, _ in parser.tag_log]
    assert ("fingers", "") in tags
    assert ("beat", "") in tags
    assert ("wide", "") in tags


def test_v3_split_across_chunks():
    parser = TagParser()
    r1 = parser.process_chunk("text [collar")
    r2 = parser.process_chunk("bone] more")
    assert r1 == "text "
    assert r2 == " more"
    assert parser.tag_log[0][0] == "collarbone"


def test_non_director_brackets_preserved():
    parser = TagParser()
    result = parser.process_chunk("she said [something] quietly")
    assert result == "she said [something] quietly"
    assert parser.tag_log == []


def test_v3_flush():
    parser = TagParser()
    parser.process_chunk("text [fing")
    remaining = parser.flush()
    assert "fing" in remaining


if __name__ == "__main__":
    test_basic_tag_extraction()
    test_split_tag_across_chunks()
    test_multiple_tags()
    test_flush()
    test_no_tags()
    test_reset()
    test_v3_single_word_tags()
    test_v3_multiple_tags()
    test_v3_split_across_chunks()
    test_non_director_brackets_preserved()
    test_v3_flush()
    print("All tests passed.")

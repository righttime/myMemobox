from parser import WikiLinkExtractor

def test_extract_simple_links():
    content = "Check out [[Note A]] and [[Note B]]."
    links = WikiLinkExtractor.extract_links(content)
    assert links == [("Note A", None), ("Note B", None)]

def test_extract_links_with_alias():
    content = "Go to [[Note A|First Note]]."
    links = WikiLinkExtractor.extract_links(content)
    assert links == [("Note A", "First Note")]

def test_extract_mixed_links():
    content = "[[Note A]] and [[Note B|Alias B]] and some text."
    links = WikiLinkExtractor.extract_links(content)
    assert links == [("Note A", None), ("Note B", "Alias B")]

def test_empty_content():
    assert WikiLinkExtractor.extract_links("") == []

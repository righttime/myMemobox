from parser import WikiLinkExtractor

def test_link_extraction_integrity():
    # Regular Link
    assert WikiLinkExtractor.extract_links("Check [[Note A]]") == [("Note A", None)]
    # Multiple Links
    links = WikiLinkExtractor.extract_links("[[A]] and [[B]]")
    assert len(links) == 2
    # Empty
    assert WikiLinkExtractor.extract_links("") == []

if __name__ == "__main__":
    try:
        test_link_extraction_integrity()
        print("PARSER_OK")
    except Exception as e:
        print(f"PARSER_FAIL: {e}")
        exit(1)

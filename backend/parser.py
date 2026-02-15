import re
from typing import List, Tuple

class WikiLinkExtractor:
    # ... (기존 LINK_PATTERN 동일)
    LINK_PATTERN = re.compile(r"\[\[(.*?)\]\]")
    TAG_PATTERN = re.compile(r"(?:^|\s)#([a-zA-Z가-힣0-9_]+)")

    @classmethod
    def extract_links(cls, content: str) -> List[Tuple[str, str | None]]:
        # ... (기존 코드 동일)
        if not content: return []
        clean_content = content.replace(r"\[\[", "[[").replace(r"\]\]", "]]")
        matches = cls.LINK_PATTERN.findall(clean_content)
        links = []
        for match in matches:
            if not match.strip(): continue
            if "|" in match:
                parts = match.split("|", 1)
                links.append((parts[0].strip(), parts[1].strip()))
            else:
                links.append((match.strip(), None))
        return list(set(links))

    @classmethod
    def extract_tags(cls, content: str) -> List[str]:
        if not content: return []
        matches = cls.TAG_PATTERN.findall(content)
        return list(set(m.strip() for m in matches if m.strip()))

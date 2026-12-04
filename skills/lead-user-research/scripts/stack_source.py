"""Public question and answer access for selected Stack Exchange communities."""

from html import unescape
from html.parser import HTMLParser
import re
from urllib.parse import urlsplit

from social_providers import bounded, request_json, source_dicts, timestamp
from social_research import ProviderFailure, ProviderUnavailable, SearchHit

COMMUNITIES = {
    "crafts": ("bookbinding", "bookbindings", "book conservation", "ceramics", "sewing", "knitting"),
    "diy": ("drinking water", "water system", "water systems", "plumbing", "well pump"),
    "gardening": ("irrigation", "gardening", "greenhouse", "pruning"),
    "bicycles": ("cycling", "bicycle", "bicycles", "bike maintenance"),
    "cooking": ("food preservation", "fermentation", "cooking", "baking"),
    "sustainability": ("rainwater harvesting", "composting", "greywater"),
}
BASE = "https://api.stackexchange.com/2.3"
QUESTION = re.compile(r"/(?:q|questions)/([1-9][0-9]{0,11})(?:/[^/]+)?/?")


def route_communities(situation):
    text = " ".join(re.findall(r"\w+", situation.casefold()))
    matches = [(site, phrase) for site, phrases in COMMUNITIES.items() for phrase in phrases
               if f" {phrase} " in f" {text} "]
    selected = {}
    for site, phrase in matches:
        selected.setdefault(site, phrase)
    return list(selected.items())[:2]


def question_url(url):
    parsed = urlsplit(url)
    site = parsed.netloc.removesuffix(".stackexchange.com")
    match = QUESTION.fullmatch(parsed.path)
    if (parsed.scheme != "https" or parsed.netloc != f"{site}.stackexchange.com"
            or site not in COMMUNITIES or not match or parsed.fragment or parsed.query):
        return None
    return site, match[1]


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, _attrs):
        if tag in {"script", "style"}:
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in {"script", "style"} and self.hidden:
            self.hidden -= 1

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def plain_body(value):
    parser = VisibleText()
    parser.feed(bounded(value))
    return " ".join(" ".join(parser.parts).split())


class StackExchange:
    def __init__(self, site):
        if site not in COMMUNITIES:
            raise ValueError("use a supported public community")
        self.site = site
        self.name = f"stackexchange-{site}"
        self.backoff = False

    def accepts(self, query):
        if not query.startswith(("record:", "thread:")):
            return True
        target = question_url(query[7:])
        return target is not None and target[0] == self.site

    def search(self, query, limit):
        if self.backoff:
            raise ProviderUnavailable("RATE_LIMIT")
        if not self.accepts(query):
            raise ProviderFailure("EXPECTED_PUBLIC_QUESTION")
        thread = query.startswith("thread:")
        exact = query.startswith("record:") or thread
        identifier = question_url(query[7:])[1] if exact else None
        api_path = f"questions/{identifier}" if exact else "search/advanced"
        if thread:
            api_path += "/answers"
        params = {"site": self.site, "pagesize": min(limit, 100), "filter": "withbody"}
        if not exact:
            params.update(q=query, order="desc", sort="relevance")
        payload = request_json(f"{BASE}/{api_path}", params=params)
        if not isinstance(payload, dict) or not isinstance(payload.get("items"), list):
            raise ProviderFailure("UNUSABLE_RESPONSE")
        if payload.get("backoff") or payload.get("quota_remaining") == 0:
            self.backoff = True
        hits = []
        for row in source_dicts(payload["items"])[:limit]:
            question = row.get("question_id")
            if type(question) is not int or question < 1 or (exact and str(question) != identifier):
                continue
            root = f"https://{self.site}.stackexchange.com/questions/{question}"
            url = root
            if thread:
                answer = row.get("answer_id")
                if type(answer) is not int or answer < 1:
                    continue
                url = f"{root}#{answer}"
            hits.append(SearchHit(url, "Stack_Exchange", plain_body(row.get("body")),
                                  title=unescape(bounded(row.get("title"))), thread_url=root if thread else None,
                                  published_at=timestamp(row.get("creation_date")),
                                  retrieval_kind="public_question_answer" if thread else "public_question"))
        return hits

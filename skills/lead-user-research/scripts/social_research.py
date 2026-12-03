"""Bounded public social discovery for Phase B. This module performs no network I/O."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime
import hashlib
from itertools import islice
import json
import os
from pathlib import Path
import re
import stat
import tempfile
from typing import Any, Protocol
from urllib.parse import parse_qs, unquote, urlsplit, urlunsplit
from unicodedata import category

from screen_discovery import QUESTIONS as JEV_QUESTIONS, source_buckets


PATHS = {"TARGET_MARKET", "ADVANCED_ANALOG", "ATTRIBUTE_SPECIFIC"}
UNAVAILABLE_REASONS = {"MISSING_CREDENTIAL", "INVALID_CREDENTIAL", "ACCESS_DENIED", "RATE_LIMIT",
                       "BUDGET_EXHAUSTED", "ORIGINAL_TEXT_MISSING", "UNAVAILABLE"}
DERIVED = {"CROSS_POST", "DERIVATIVE", "DUPLICATE", "QUOTE", "REPOST"}
LABELS = {"ABANDONED_OR_REVERSED", "NEED_SOLUTION_LEAD", "NEED_ONLY", "SOLUTION_ONLY",
          "OUT_OF_SCOPE", "UNASSESSED"}
SIGNALS = {"ABANDONMENT", "CONSTRAINT", "FIRST_PERSON", "JOB", "NEED", "OUTCOME", "PROBLEM",
           "STRUGGLE", "TRADEOFF", "WORKAROUND", "SOLUTION", "FRAGILITY", "SWITCH", "CONTEXT",
           "ADVANCED_PRACTICE", "HIGH_BENEFIT", "COUNTEREXAMPLE", "REFERRAL", "INNOVATION",
           "EMERGING_NEED"}
JEV_RATIONALES = {
    "ABANDONED_OR_REVERSED": "The model flagged a possible abandoned or reversed workaround.",
    "NEED_SOLUTION_LEAD": "The model flagged a candidate need and attempted solution in the preview.",
    "NEED_ONLY": "The model flagged a possible need with no clearly described user response.",
    "SOLUTION_ONLY": "The model flagged a possible user response with insufficient need context.",
    "OUT_OF_SCOPE": "The model judged this preview outside the bounded study question.",
    "UNASSESSED": "The model could not classify the preview.",
}
RETRIEVAL_KINDS = {"NATIVE_SEARCH", "PUBLIC_WEB_SEARCH", "CONNECTOR_SEARCH", "IMPORTED_SNAPSHOT", "FIXTURE", "SEARCH_SNIPPET",
                   "native_x_search_semantic", "native_x_search_keyword", "native_x_search_user",
                   "native_x_search_thread", "native_x_search_public_post", "issue_search", "issue_comment", "post_search",
                   "video_description", "comment", "algolia_item"}
USAGE_KEYS = {"cost_in_usd_ticks", "x_search_calls", "x_posts_fetched", "x_users_fetched", "x_lookup_calls",
              "input_tokens", "output_tokens", "total_tokens", "prompt_tokens", "completion_tokens", "http_requests"}
TOKEN = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}\Z")
HOST = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z](?:[a-z0-9-]{0,61}[a-z0-9])?\Z")
CONTROL = re.compile(r"[\x00-\x20\x7f-\x9f]")
STRIP_TEXT = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]")
SECRET = re.compile(
    r"(?i)\b(?:bearer\s+[a-z0-9._~+/=-]{6,}|(?:sk-(?:proj-)?|gh[pousr]_|github_pat_|"
    r"xox[bpars]-|AIza|AKIA)[a-z0-9_-]{12,}|"
    r"(?:api[_-]?key|access[_-]?token|auth[_-]?token|password|authorization)\s*[:=]\s*\S+)"
)
EMAIL = re.compile(r"(?i)\b[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}\b")
PHONE = re.compile(r"(?<!\w)(?:\+?\d[ .-]?)?(?:\(\d{3}\)[ .-]?|\d{3}[ .-])\d{3}[ .-]\d{4}(?!\w)")
HANDLE = re.compile(r"(?<!\w)@[a-zA-Z0-9_]{1,32}\b")
INLINE_URL = re.compile(r"(?i)https?://[^\s<>]+")
QUERY_SECRET_KEYS = {"access_token", "api_key", "apikey", "auth", "authorization", "credential",
                     "key", "password", "secret", "session", "sig", "signature", "token"}
UNSAFE_HOST_ENDINGS = (".internal", ".invalid", ".lan", ".local", ".localhost", ".test")
SHORTENER_HOSTS = {"bit.ly", "buff.ly", "l.facebook.com", "l.instagram.com", "lnkd.in",
                   "ow.ly", "t.co", "tinyurl.com", "www.googleadservices.com"}
MAX_CHECKPOINT_BYTES = 4 * 1024 * 1024
MAX_CALLS = 120
MAX_HITS = 1000
MAX_PER_CALL = 50
MAX_ROUTES = 120
MAX_CLASSIFICATIONS = 100


@dataclass(frozen=True)
class SearchHit:
    primary_url: str
    platform: str
    snippet: str = ""
    original_url: str | None = None
    lineage: str = "UNKNOWN"
    published_at: str | None = None
    provider_request_id: str | None = None
    retrieval_kind: str | None = None
    thread_url: str | None = None
    public: bool = True
    title: str = ""


@dataclass(frozen=True)
class QueryRoute:
    query: str
    path: str = "TARGET_MARKET"
    rationale: str = ""
    target_attribute: str = ""
    purpose: str = "NEED_SOLUTION"


class SearchProvider(Protocol):
    name: str

    def search(self, query: str, limit: int) -> Iterable[SearchHit]: ...


class ProviderUnavailable(Exception):
    """Communicate retry and fallback decisions through a fixed, credential-free reason."""

    def __init__(self, reason: str = "UNAVAILABLE") -> None:
        self.reason = reason if reason in UNAVAILABLE_REASONS else "UNAVAILABLE"
        super().__init__(self.reason)


class ProviderFailure(Exception):
    """Report a failed retrieval without retaining raw provider error text."""

    def __init__(self, *_details: object) -> None:
        super().__init__("PROVIDER_FAILURE")


def _contains_secret(value: str, redactions: Sequence[str]) -> bool:
    if SECRET.search(value):
        return True
    # Known credentials may arrive URL-encoded in provider metadata or results.
    return any(secret in value for secret in redactions if secret)


def _scrub(value: str, redactions: Sequence[str], *, personal: bool = False) -> str:
    for secret in sorted({secret for secret in redactions if secret}, key=len, reverse=True):
        value = value.replace(secret, "[redacted]")
    value = SECRET.sub("[redacted]", value)
    if personal:
        value = EMAIL.sub("[redacted]", value)
    return " ".join(STRIP_TEXT.sub("", value).split())


def sanitize_text(value: str, redactions: Sequence[str] = ()) -> str:
    """Reduce exposure from text explicitly shared for provisional classification."""
    text = _scrub(value, redactions, personal=True)
    text = INLINE_URL.sub("[link withheld]", text)
    text = HANDLE.sub("[handle withheld]", text)
    return PHONE.sub("[phone withheld]", text)


def _safe_token(value: object, redactions: Sequence[str], default: str = "UNKNOWN") -> str:
    if isinstance(value, str) and TOKEN.fullmatch(value) and not _contains_secret(value, redactions):
        return value
    return default


def normalize_primary_url(value: object, redactions: Sequence[str] = ()) -> str | None:
    """Return a public-link candidate without credentials, tracking, or redirect wrappers.

    This is URL hygiene for stored research references. A normalized URL does
    not establish public access or authorize fetching a provider-supplied URL.
    """
    if not isinstance(value, str) or len(value) > 2048:
        return None
    value = value.strip()
    decoded = unquote(unquote(value))
    if not value or any(char.isspace() for char in value) or CONTROL.search(value) or any(char in value for char in '\\<>"`'):
        return None
    if (STRIP_TEXT.search(decoded) or any(category(char) in {"Cf", "Cs"} for char in decoded)
            or any(char in decoded for char in '\\<>"`')
            or _contains_secret(decoded, redactions)):
        return None
    try:
        parsed = urlsplit(value)
        host = (parsed.hostname or "").rstrip(".").lower()
        port = parsed.port
    except ValueError:
        return None
    scheme = parsed.scheme.lower()
    if (scheme not in {"http", "https"} or parsed.username is not None or parsed.password is not None
            or not HOST.fullmatch(host) or host.endswith(UNSAFE_HOST_ENDINGS)
            or port not in (None, 80 if scheme == "http" else 443)):
        return None
    if host in SHORTENER_HOSTS or host.startswith(("search.", "redirect.")):
        return None
    path = parsed.path or "/"
    if host in {"bing.com", "www.bing.com"} and path.startswith("/ck/"):
        return None
    query = parse_qs(parsed.query, keep_blank_values=True)
    if any(key.lower().replace("-", "_") in QUERY_SECRET_KEYS
           or key.lower().startswith(("x-amz-", "x-goog-")) for key in query):
        return None

    if host in {"twitter.com", "x.com", "www.twitter.com", "www.x.com", "mobile.twitter.com", "mobile.x.com"}:
        post = re.fullmatch(r"/(?:[^/]+|i/web)/status/([0-9]{1,30})(?:/(?:photo|video)/[0-9]+)?/?", path)
        if post:
            return f"https://x.com/i/web/status/{post[1]}"
        profile = re.fullmatch(r"/([a-zA-Z0-9_]{1,15})/?", path)
        reserved = {"compose", "explore", "home", "i", "intent", "login", "messages",
                    "notifications", "search", "settings", "signup"}
        if profile and profile[1].lower() not in reserved:
            return f"https://x.com/{profile[1].lower()}"
        return None
    if host in {"reddit.com", "www.reddit.com", "old.reddit.com", "new.reddit.com", "redd.it"}:
        if host == "redd.it":
            short_post = re.fullmatch(r"/([a-zA-Z0-9]{1,20})/?", path)
            return f"https://www.reddit.com/comments/{short_post[1].lower()}" if short_post else None
        post = re.fullmatch(r"/(?:r/[^/]+/)?comments/([a-zA-Z0-9]{1,20})(?:/[^/]+(?:/([a-zA-Z0-9]{1,20}))?)?/?", path)
        if post:
            canonical = f"https://www.reddit.com/comments/{post[1].lower()}"
            return f"{canonical}/_/{post[2].lower()}" if post[2] else canonical
        return None
    if host in {"youtu.be", "youtube.com", "www.youtube.com", "m.youtube.com"}:
        if host == "youtu.be" or path.startswith(("/shorts/", "/live/")):
            video_id = path.rstrip("/").split("/")[-1]
        elif path == "/watch":
            video_id = query.get("v", [""])[0]
        else:
            return None
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
            return None
        comment = query.get("lc", [""])[0]
        suffix = f"&lc={comment}" if re.fullmatch(r"[A-Za-z0-9_.-]{1,110}", comment) else ""
        return f"https://www.youtube.com/watch?v={video_id}{suffix}"

    # Retain only known public object identifiers. Capability and tracking query
    # parameters from search intermediaries should never enter a checkpoint.
    query_string = ""
    fragment = ""
    if host == "news.ycombinator.com" and path == "/item":
        item_id = query.get("id", [""])[0]
        if not re.fullmatch(r"[0-9]{1,30}", item_id):
            return None
        query_string = f"id={item_id}"
    if host == "github.com" and re.fullmatch(
        r"(?:issuecomment|discussioncomment|pullrequestreview|issue)-[0-9]{1,30}", parsed.fragment
    ):
        fragment = parsed.fragment
    # The link is one primary record, rather than a search or redirect result.
    if re.search(r"(?:^|/)(?:search|redirect|url)(?:/|$)", path, re.IGNORECASE) and not query_string:
        return None
    return urlunsplit((scheme, host, path, query_string, fragment))


def build_query_routes(
    problem: str,
    *,
    problem_terms: Sequence[str] = (),
    solution_terms: Sequence[str] = (),
    analogs: Sequence[str] = (),
    attributes: Sequence[str] = (),
) -> list[QueryRoute]:
    """Build alternate searches from the study question and researcher-approved terms."""
    problem = " ".join(problem.split())
    if not problem:
        raise ValueError("a bounded workflow problem is required")
    workload = " or ".join(term.strip() for term in problem_terms if term.strip())
    attempts = " or ".join(term.strip() for term in solution_terms if term.strip())
    context = f"{problem}. {workload}" if workload else problem
    attempt_language = attempts or "a workaround, a tool they built, or a process they changed"
    routes = [
        QueryRoute(f"Firsthand examples of {context}. What happened, and what did people try?",
                   rationale="Find concrete episodes before interpreting the apparent need."),
        QueryRoute(f"{context}. Examples of people who tried a workaround then stopped using or replaced it.",
                   rationale="Seek abandonment, weak results, or a solution that created more work.",
                   purpose="REFUTATION"),
        QueryRoute(f"{context}. Cases describing {attempt_language}. Include the reason and resulting tradeoffs.",
                   rationale="Try different expressions of user action or compensating behavior."),
    ]
    for analog in analogs:
        if analog.strip():
            routes.append(QueryRoute(f"In {analog.strip()}, how do practitioners cope with {problem} under demanding conditions?",
                                     path="ADVANCED_ANALOG",
                                     rationale="Look for an independently discoverable, more demanding version of the workflow."))
    for attribute in attributes:
        if attribute.strip():
            routes.append(QueryRoute(f"Firsthand examples of practitioners who have pushed {attribute.strip()} unusually far.",
                                     path="ATTRIBUTE_SPECIFIC", target_attribute=attribute.strip(),
                                     rationale="Seek a strong example of one underlying attribute across settings."))
    return routes


def _screen_snippet(snippet: str) -> dict[str, Any]:
    """Tag explicit lexical cues for review; labels do not establish what occurred."""
    signals = []
    cue_patterns = {
        "FIRST_PERSON": r"\b(?:I|we|my|our)\b",
        "PROBLEM": r"\b(?:struggl\w*|hard|problem|manual\w*|kept losing|keeps losing|frustrat\w*|bottleneck)\b",
        "WORKAROUND": r"\b(?:built|wrote|adapted|workaround|switched|patched|created|ended up|started using)\b",
        "ABANDONMENT": r"\b(?:abandoned|gave up|stopped using|went back|rolled back|reverted|dropped)\b",
        "OUTCOME": r"\b(?:saved|reduced|took|faster|slower|less time|more time|worked|failed)\b",
        "CONSTRAINT": r"\b(?:only works? (?:if|when)|hard limit|fixed ceiling|cannot (?:connect|access|share|isolate)|no connectivity)\b",
    }
    for signal, pattern in cue_patterns.items():
        if re.search(pattern, snippet, re.IGNORECASE):
            signals.append(signal)
    if "ABANDONMENT" in signals:
        label = "ABANDONED_OR_REVERSED"
    elif "PROBLEM" in signals and "WORKAROUND" in signals:
        label = "NEED_SOLUTION_LEAD"
    elif "PROBLEM" in signals:
        label = "NEED_ONLY"
    elif "WORKAROUND" in signals:
        label = "SOLUTION_ONLY"
    else:
        label = "UNASSESSED"
    return {"label": label, "signals": signals, "method": "SNIPPET_CUES", "provisional": True}


def screen_source_kind(url, signals, *, title="", snippet=""):
    """Classify an inspection candidate using bounded public routing clues."""
    _, catalog = source_buckets(url)
    if catalog:
        return "PROPOSAL"
    if re.search(r"(?i)\b(?:has yet to run|not yet executed|no agents have been run)\b", snippet):
        return "PROPOSAL"
    signals = set(signals)
    if "FIRST_PERSON" in signals and signals & {"PROBLEM", "OUTCOME", "ABANDONMENT"}:
        return "EPISODE_CANDIDATE"
    if (title.casefold().startswith(("show hn:", "introducing "))
            or re.match(r"(?i)^\s*(?:\[?feature request\]?|proposal:|RFC:)", title)):
        return "PROPOSAL"
    return "UNRESOLVED"


def catalog_subject(url, preview, redactions):
    """Match explicit single-project links for catalog entries and launch posts."""
    project, _ = source_buckets(url)
    linked = set()
    for match in INLINE_URL.finditer(preview):
        candidate = normalize_primary_url(match[0].rstrip(").,]"), redactions)
        if not candidate:
            continue
        other, _ = source_buckets(candidate)
        parsed = urlsplit(candidate)
        if other and other != project and len(parsed.path.strip("/").split("/")) == 2:
            linked.add(other.removesuffix(".git"))
    return "catalog-subject:" + _identity(next(iter(linked))) if len(linked) == 1 else None


def _usage(raw: object) -> dict[str, int]:
    if not isinstance(raw, Mapping):
        return {}
    return {name: count for name, count in raw.items()
            if name in USAGE_KEYS and type(count) is int and 0 <= count <= 10**12}


def _classifier_result(raw: object, redactions: Sequence[str]) -> dict[str, Any]:
    if not isinstance(raw, Mapping):
        return {"status": "FAILED"}
    label = raw.get("label")
    if not isinstance(label, str) or label not in LABELS:
        return {"status": "FAILED"}
    signals = raw.get("signals")
    if not isinstance(signals, list) or any(
        not isinstance(signal, str) or signal not in SIGNALS for signal in signals
    ):
        return {"status": "FAILED"}
    result = {
        "status": "COMPLETED",
        "label": label,
        "signals": sorted(set(signals)),
        "model": _safe_token(raw.get("model"), redactions),
        "rationale": JEV_RATIONALES[label],
        "usage": _usage(raw.get("usage")),
        "escalate": raw.get("escalate") is True,
        "provisional": True,
    }
    if "scores" in raw:
        scores = raw["scores"]
        if not isinstance(scores, dict) or set(scores) != set(JEV_QUESTIONS) or any(
            type(value) not in (int, float) or not 0 <= value <= 1 for value in scores.values()
        ):
            return {"status": "FAILED"}
        result["scores"] = scores
        result["rationale"] = "Eight approved excerpt-level signals for source inspection."
    return result


def _date(value: object) -> str | None:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9TtZz:+.\-]{8,36}", value):
        return None
    try:
        datetime.fromisoformat(value)
    except ValueError:
        return None
    return value


def _identity(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _lead_id(url: str) -> str:
    return f"SD-{_identity(url)[:24]}"


def _register_hit(
    hit: SearchHit,
    leads: dict[str, dict[str, Any]],
    provider: str,
    route_id: str,
    redactions: Sequence[str],
) -> tuple[dict[str, Any] | None, SearchHit | None]:
    if not isinstance(hit, SearchHit) or hit.public is not True:
        return None, None
    url = normalize_primary_url(hit.primary_url, redactions)
    if not url:
        return None, None
    original = normalize_primary_url(hit.original_url, redactions)
    thread = normalize_primary_url(hit.thread_url, redactions)
    snippet = sanitize_text(hit.snippet[:8000], redactions)[:1500] if isinstance(hit.snippet, str) else ""
    platform = _safe_token(hit.platform, redactions)
    retrieval_kind = hit.retrieval_kind if isinstance(hit.retrieval_kind, str) and hit.retrieval_kind in RETRIEVAL_KINDS else "SEARCH_SNIPPET"
    route_meta = {"provider": provider, "route_id": route_id, "retrieval_kind": retrieval_kind}
    derived = (
        isinstance(hit.lineage, str) and hit.lineage.upper() in DERIVED
    ) or bool(original and original != url)
    lead = leads.get(url)
    if lead is None:
        lead = dict(lead_id=_lead_id(url), primary_url=url, platform=platform, lineage="UNKNOWN",
                    original_urls=[], thread_urls=[], routes=[], published_at=_date(hit.published_at),
                    screening=_screen_snippet(snippet), jev={"status": "NOT_REQUESTED"},
                    content_trust="UNTRUSTED_DATA", evidentiary_role="DISCOVERY_SIGNAL",
                    outward_citation_allowed=False, primary_inspection_required=True)
        leads[url] = lead
    elif lead["screening"]["label"] == "UNASSESSED" and snippet:
        lead["screening"] = _screen_snippet(snippet)
    # Persist only routing labels and hashed lineage, never the source text or title.
    title = sanitize_text(hit.title[:600], redactions) if isinstance(hit.title, str) else ""
    kind = screen_source_kind(url, lead["screening"]["signals"], title=title, snippet=snippet)
    if kind != "UNRESOLVED" and lead.get("source_kind") != "EPISODE_CANDIDATE":
        lead["source_kind"] = kind
    if kind == "EPISODE_CANDIDATE":
        lead.pop("event_ref", None)
    if kind == "PROPOSAL" and isinstance(hit.snippet, str):
        family = catalog_subject(url, hit.snippet[:3500], redactions)
        if family and "event_ref" not in lead:
            lead["event_ref"] = family
        elif family and lead["event_ref"] != family:
            # Conflicting subject links are too ambiguous to collapse.
            lead["event_ref"] = None
    if route_meta not in lead["routes"]:
        lead["routes"].append(route_meta)
    if derived:
        lead["lineage"] = "DERIVATIVE"
    if original and original != url and original not in lead["original_urls"]:
        lead["original_urls"].append(original)
    if thread and thread != url and thread not in lead["thread_urls"]:
        lead["thread_urls"].append(thread)

    # The classifier needs the candidate text only. URLs, provider IDs, and
    # known credentials never need to leave the retrieval boundary.
    candidate = SearchHit("", platform, snippet=snippet, lineage=lead["lineage"])
    return lead, candidate


def _bounded(value: int, name: str, maximum: int, minimum: int = 1) -> None:
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be an integer between {minimum} and {maximum}")


def _route_record(route: QueryRoute, number: int, redactions: Sequence[str]) -> dict[str, str]:
    if (not isinstance(route, QueryRoute) or route.path not in PATHS
            or route.purpose not in {"NEED_SOLUTION", "REFUTATION"}):
        raise ValueError("invalid social discovery route")
    for value in asdict(route).values():
        if not isinstance(value, str) or len(value) > 1200:
            raise ValueError("invalid or oversized social discovery route")
    query = _scrub(route.query, redactions, personal=True)
    attribute = _scrub(route.target_attribute, redactions, personal=True)
    if not query or (route.path == "ATTRIBUTE_SPECIFIC" and not attribute):
        raise ValueError("missing query or target attribute")
    if "[redacted]" in query:
        raise ValueError("a search query contains a credential or email address")
    return {"route_id": f"Q{number}", "query": query, "path": route.path,
            "rationale": _scrub(route.rationale, redactions, personal=True),
            "target_attribute": attribute, "purpose": route.purpose}


def _new_state(plan: dict[str, Any]) -> dict[str, Any]:
    return {"schema_version": 1, "kind": "lead_user_social_discovery",
            "plan_sha256": _identity(json.dumps(plan, sort_keys=True, ensure_ascii=True)),
            "evidentiary_role": "DISCOVERY_SIGNAL", "content_trust": "UNTRUSTED_DATA",
            "routes": plan["routes"], "providers": plan["providers"], "jev_enabled": plan["jev_enabled"],
            "all_providers": plan["all_providers"], "attempts": [], "leads": [], "completed_routes": [], "classifications_attempted": 0,
            "stop_reason": "IN_PROGRESS"}


def _save_size(state: dict[str, Any]) -> bytes:
    payload = (json.dumps(state, indent=2, ensure_ascii=True) + "\n").encode("utf-8")
    if len(payload) > MAX_CHECKPOINT_BYTES:
        raise ValueError("social discovery checkpoint exceeds the size limit")
    return payload


def save_checkpoint(path: Path | str, state: dict[str, Any]) -> None:
    """Atomically replace an existing social checkpoint or create a private one."""
    path = Path(path)
    data = _save_size(state)
    _validate_state(state)
    if path.is_symlink():
        raise ValueError("checkpoint must be a regular social discovery file")
    if path.exists() and load_checkpoint(path)["plan_sha256"] != state["plan_sha256"]:
        raise ValueError("cannot replace the checkpoint of another discovery plan")
    fd, temp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as target:
            target.write(data)
            target.flush()
            os.fsync(target.fileno())
        os.replace(temp_name, path)
    finally:
        Path(temp_name).unlink(missing_ok=True)


def load_checkpoint(path: Path | str) -> dict[str, Any]:
    """Read only bounded, private companion records and reject ordinary study files."""
    path = Path(path)
    if path.is_symlink():
        raise ValueError("checkpoint must be a regular social discovery file")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as source:
        metadata = os.fstat(source.fileno())
        if (not stat.S_ISREG(metadata.st_mode) or metadata.st_size > MAX_CHECKPOINT_BYTES
                or (os.name == "posix" and stat.S_IMODE(metadata.st_mode) & 0o077)):
            raise ValueError("invalid social discovery checkpoint file")
        raw = source.read(MAX_CHECKPOINT_BYTES + 1)
    if len(raw) > MAX_CHECKPOINT_BYTES:
        raise ValueError("social discovery checkpoint exceeds the size limit")
    try:
        state = json.loads(raw)
        _validate_state(state)
    except (TypeError, KeyError, AttributeError, ValueError, UnicodeError, RecursionError):
        raise ValueError("invalid social discovery checkpoint") from None
    return state


@contextmanager
def _checkpoint_lock(path: Path | str | None) -> Iterator[None]:
    """Hold a process lock across the lifetime of one checkpoint-backed run."""
    if path is None:
        yield
        return

    target = Path(path)
    lock = target.with_name(f".{target.name}.lock")
    if lock.is_symlink():
        raise ValueError("checkpoint lock must be a private regular file")
    flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    fd = os.open(lock, flags, 0o600)
    try:
        metadata = os.fstat(fd)
        if not stat.S_ISREG(metadata.st_mode) or (os.name == "posix" and stat.S_IMODE(metadata.st_mode) & 0o077):
            raise ValueError("checkpoint lock must be a private regular file")
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise ValueError("another process is using the discovery checkpoint") from None
        yield
    finally:
        # Closing also releases the OS lock after an interrupted process. Keep the
        # inode so competing processes can never lock two different files.
        os.close(fd)


def _validate_state(state: Any) -> None:
    if (not isinstance(state, dict) or state.get("kind") != "lead_user_social_discovery"
            or state.get("schema_version") != 1):
        raise ValueError("existing file is not a social discovery checkpoint")
    routes = state["routes"]
    providers = state["providers"]
    attempts = state["attempts"]
    leads = state["leads"]
    completed = state["completed_routes"]
    if (set(state) != set(_new_state({"routes": [], "providers": [], "jev_enabled": False, "all_providers": False}))
            or state["evidentiary_role"] != "DISCOVERY_SIGNAL" or state["content_trust"] != "UNTRUSTED_DATA"
            or type(state["jev_enabled"]) is not bool or type(state["all_providers"]) is not bool):
        raise ValueError("invalid social discovery checkpoint fields")
    if not all(isinstance(value, list) for value in (routes, providers, attempts, leads, completed)):
        raise ValueError("invalid social discovery checkpoint row types")
    if len(routes) > MAX_ROUTES or len(attempts) > MAX_CALLS or len(leads) > MAX_HITS:
        raise ValueError("social discovery checkpoint exceeds row limits")
    if not all(provider == _safe_token(provider, (), "") and provider for provider in providers):
        raise ValueError("invalid social discovery checkpoint provider")
    canonical_routes = [_route_record(QueryRoute(**{k: v for k, v in row.items() if k != "route_id"}),
                                      number, ()) for number, row in enumerate(routes, 1)]
    plan = dict(routes=canonical_routes, providers=providers, jev_enabled=state["jev_enabled"],
                all_providers=state["all_providers"])
    if routes != canonical_routes or state["plan_sha256"] != _new_state(plan)["plan_sha256"]:
        raise ValueError("invalid social discovery checkpoint route plan")
    route_ids = {row["route_id"] for row in routes}
    if not set(completed) <= route_ids or len(completed) != len(set(completed)):
        raise ValueError("invalid social discovery checkpoint route progress")
    if not type(state["classifications_attempted"]) is int or not 0 <= state["classifications_attempted"] <= MAX_CLASSIFICATIONS:
        raise ValueError("invalid social discovery checkpoint classification count")
    if state["stop_reason"] not in {
        "IN_PROGRESS", "COMPLETE", "CALL_BUDGET", "RESULT_BUDGET", "PROVIDERS_UNAVAILABLE", "INTERRUPTED",
    } | UNAVAILABLE_REASONS:
        raise ValueError("invalid social discovery checkpoint stop reason")

    lead_ids: set[str] = set()
    seen_results = 0
    for row in leads:
        url = row["primary_url"]
        if (not isinstance(url, str) or url != normalize_primary_url(url) or row["lead_id"] != _lead_id(url)
                or row["lead_id"] in lead_ids):
            raise ValueError("invalid social discovery lead identity")
        lead_ids.add(row["lead_id"])
        if (set(row) - {"source_kind", "event_ref"} != {"lead_id", "primary_url", "platform", "lineage", "original_urls", "thread_urls",
                         "routes", "published_at", "screening", "jev", "content_trust", "evidentiary_role",
                         "outward_citation_allowed", "primary_inspection_required"}
                or row["platform"] != _safe_token(row["platform"], ())
                or row["lineage"] not in {"UNKNOWN", "DERIVATIVE"}
                or row["content_trust"] != "UNTRUSTED_DATA" or row["evidentiary_role"] != "DISCOVERY_SIGNAL"
                or row["outward_citation_allowed"] is not False or row["primary_inspection_required"] is not True
                or (row["published_at"] is not None and row["published_at"] != _date(row["published_at"]))):
            raise ValueError("invalid social discovery lead state")
        if row.get("source_kind", "UNRESOLVED") not in {"UNRESOLVED", "PROPOSAL", "EPISODE_CANDIDATE"}:
            raise ValueError("invalid discovery source kind")
        family = row.get("event_ref")
        if family is not None and (not isinstance(family, str)
                                   or not re.fullmatch(r"catalog-subject:[a-f0-9]{64}", family)):
            raise ValueError("invalid discovery event reference")
        for key in ("original_urls", "thread_urls"):
            if not isinstance(row[key], list) or any(
                not normalize_primary_url(link) or link != normalize_primary_url(link) for link in row[key]
            ):
                raise ValueError("invalid social discovery lead link")
        if row["original_urls"] and row["lineage"] != "DERIVATIVE":
            raise ValueError("social discovery lead has inconsistent lineage")
        if not isinstance(row["routes"], list) or any(
            set(observation) != {"provider", "route_id", "retrieval_kind"}
            or observation["provider"] not in providers or observation["route_id"] not in route_ids
            or observation["retrieval_kind"] not in RETRIEVAL_KINDS
            for observation in row["routes"]
        ):
            raise ValueError("invalid social discovery lead route")
        screen = row["screening"]
        if (set(screen) != {"label", "signals", "method", "provisional"} or screen["label"] not in LABELS
                or screen["method"] != "SNIPPET_CUES" or screen["provisional"] is not True
                or not isinstance(screen["signals"], list) or not set(screen["signals"]) <= SIGNALS):
            raise ValueError("invalid social discovery lead screening")
        jev = row["jev"]
        if jev["status"] == "COMPLETED":
            if jev != _classifier_result(jev, ()):
                raise ValueError("invalid provisional model classification")
        elif set(jev) != {"status"} or jev["status"] not in (
            {"NOT_REQUESTED", "STARTED", "INTERRUPTED", "FAILED"} | UNAVAILABLE_REASONS
        ):
            raise ValueError("invalid provisional model classification status")
    for attempt in attempts:
        if (set(attempt) != {"provider", "route_id", "status", "result_count", "limit", "lead_ids", "usage"}
                or attempt["provider"] not in providers or attempt["route_id"] not in route_ids
                or attempt["status"] not in (
                    {"STARTED", "INTERRUPTED", "EMPTY", "NO_PUBLIC_HITS", "RETURNED", "PROVIDER_FAILURE"} | UNAVAILABLE_REASONS
                )
                or not isinstance(attempt["lead_ids"], list) or not set(attempt["lead_ids"]) <= lead_ids
                or attempt["usage"] != _usage(attempt["usage"])):
            raise ValueError("invalid social discovery provider attempt")
        _bounded(attempt["limit"], "result limit", MAX_PER_CALL)
        _bounded(attempt["result_count"], "result_count", attempt["limit"], 0)
        if len(attempt["lead_ids"]) > attempt["result_count"]:
            raise ValueError("invalid social discovery provider result count")
        seen_results += _result_charge(attempt)
    if not len(leads) <= seen_results <= MAX_HITS or state["classifications_attempted"] > seen_results:
        raise ValueError("invalid aggregate social discovery counts")


def _result_charge(attempt: dict[str, Any]) -> int:
    if attempt["status"] in {"STARTED", "INTERRUPTED"}:
        return attempt["limit"]
    return attempt["result_count"]


def _next_route(
    pending: list[dict[str, str]],
    plan: list[dict[str, str]],
    attempts: list[dict[str, Any]],
    leads: dict[str, dict[str, Any]],
) -> dict[str, str]:
    by_route = {route["route_id"]: route for route in plan}
    tried = [by_route[attempt["route_id"]] for attempt in attempts]
    has_positive = any(row["screening"]["label"] == "NEED_SOLUTION_LEAD" for row in leads.values())
    if has_positive and not any(route["purpose"] == "REFUTATION" for route in tried):
        for route in pending:
            if route["purpose"] == "REFUTATION":
                return route
    previous_ids = {lead_id for attempt in attempts[:-1] for lead_id in attempt["lead_ids"]}
    no_new_leads = attempts and attempts[-1]["status"] in {"RETURNED", "EMPTY", "NO_PUBLIC_HITS"} and (
        set(attempts[-1]["lead_ids"]) <= previous_ids
    )
    if no_new_leads:
        paths_tried = {route["path"] for route in tried}
        for route in pending:
            if route["path"] not in paths_tried:
                return route
    return pending[0]


def run_discovery(
    routes: Sequence[QueryRoute],
    providers: Sequence[SearchProvider],
    *,
    max_calls: int = 12,
    max_results: int = 40,
    per_call: int = 8,
    classifier: Callable[[SearchHit], Mapping[str, Any]] | None = None,
    jev: bool = False,
    max_classifications: int = 8,
    all_providers: bool = False,
    checkpoint: Path | str | None = None,
    resume: bool = False,
    retain_unavailable: bool = False,
    redactions: Sequence[str] = (),
) -> dict[str, Any]:
    """Screen public search results and write a separate Phase B companion checkpoint.

    Unavailable providers fall back in order. With all_providers=True, each
    route instead gives all configured providers a turn within cumulative caps.
    Result previews are provisional.
    Supplying both an explicit JEV flag and classifier authorizes bounded,
    redacted snippet classification. No output is promoted to study registries.
    """
    _bounded(len(routes), "route count", MAX_ROUTES)
    _bounded(len(providers), "provider count", MAX_CALLS)
    _bounded(max_calls, "max_calls", MAX_CALLS)
    _bounded(max_results, "max_results", MAX_HITS)
    _bounded(per_call, "per_call", MAX_PER_CALL)
    _bounded(max_classifications, "max_classifications", MAX_CLASSIFICATIONS, 0)
    if any(type(flag) is not bool for flag in (jev, all_providers, retain_unavailable)):
        raise ValueError("Discovery flags must be booleans")
    if classifier is not None and not callable(classifier):
        raise ValueError("invalid JEV screening classifier")
    names = [_safe_token(provider.name, redactions, "") for provider in providers]
    if any(not name for name in names) or len(set(names)) != len(names):
        raise ValueError("provider names must be unique credential-free identifiers")
    query_rows = []
    seen_queries: set[tuple[str, str, str]] = set()
    for route in routes:
        row = _route_record(route, len(query_rows) + 1, redactions)
        key = row["query"].casefold(), row["path"], row["target_attribute"].casefold()
        if key not in seen_queries:
            query_rows.append(row)
            seen_queries.add(key)

    plan = dict(routes=query_rows, providers=names, jev_enabled=jev, all_providers=all_providers)
    with _checkpoint_lock(checkpoint):
        return _run_plan(
            plan, providers, max_calls=max_calls, max_results=max_results, per_call=per_call,
            classifier=classifier, max_classifications=max_classifications, checkpoint=checkpoint,
            resume=resume, redactions=redactions, retain_unavailable=retain_unavailable,
        )


def _run_plan(
    plan: dict[str, Any],
    providers: Sequence[SearchProvider],
    *,
    max_calls: int,
    max_results: int,
    per_call: int,
    classifier: Callable[[SearchHit], Mapping[str, Any]] | None,
    max_classifications: int,
    checkpoint: Path | str | None,
    resume: bool,
    redactions: Sequence[str],
    retain_unavailable: bool,
) -> dict[str, Any]:
    names = plan["providers"]
    query_rows = plan["routes"]
    jev = plan["jev_enabled"]
    all_providers = plan["all_providers"]
    state = _new_state(plan)
    if resume:
        if checkpoint is None:
            raise ValueError("resuming social discovery requires a checkpoint path")
        previous = load_checkpoint(checkpoint)
        if previous["plan_sha256"] != state["plan_sha256"]:
            raise ValueError("checkpoint does not match the supplied routes, providers, or discovery strategy")
        # Newly supplied redactions may identify a value that was not known
        # to be a credential during the prior bounded run.
        if _contains_secret(unquote(json.dumps(previous, ensure_ascii=True)), redactions):
            raise ValueError("checkpoint contains a newly supplied credential and must be reviewed")
        state = previous
    elif checkpoint is not None and (Path(checkpoint).exists() or Path(checkpoint).is_symlink()):
        raise ValueError("checkpoint already exists; request resume or supply a new path")

    attempts = state["attempts"]
    for attempt in attempts:
        if attempt["status"] == "STARTED":
            attempt["status"] = "INTERRUPTED"
    if resume:
        for name, provider in zip(names, providers):
            if hasattr(provider, "resume_usage"):
                provider.resume_usage([attempt for attempt in attempts if attempt["provider"] == name])
    results_seen = sum(_result_charge(attempt) for attempt in attempts)
    leads = {lead["primary_url"]: lead for lead in state["leads"]}
    for lead in leads.values():
        if lead["jev"]["status"] == "STARTED":
            lead["jev"] = {"status": "INTERRUPTED"}
    completed = state["completed_routes"]
    pending = [row for row in query_rows if row["route_id"] not in completed]
    disabled = {attempt["provider"]: attempt["status"] for attempt in attempts
                if retain_unavailable and attempt["status"] in UNAVAILABLE_REASONS}
    classifier_unavailable = "UNAVAILABLE" if classifier is None else None
    state["stop_reason"] = "IN_PROGRESS"
    finished_statuses = {"RETURNED", "EMPTY", "NO_PUBLIC_HITS"}

    def persist() -> None:
        state["leads"] = list(leads.values())
        if checkpoint is not None:
            save_checkpoint(checkpoint, state)

    while pending and len(attempts) < max_calls and results_seen < max_results:
        route = _next_route(pending, query_rows, attempts, leads)
        pending.remove(route)
        route_id = route["route_id"]
        finished = {attempt["provider"] for attempt in attempts
                    if attempt["route_id"] == route_id and attempt["status"] in finished_statuses}
        interrupted = {attempt["provider"] for attempt in attempts
                       if attempt["route_id"] == route_id and attempt["status"] == "INTERRUPTED"}
        applicable = [(name, provider) for name, provider in zip(names, providers)
                      if not hasattr(provider, "accepts") or provider.accepts(route["query"])]
        searchable = [(name, provider) for name, provider in applicable
                      if name not in disabled and name not in finished and name not in interrupted]
        for index, (name, provider) in enumerate(searchable):
            result_budget = max_results - results_seen
            if all_providers and result_budget > 0:
                # Preserve room for additional platforms when the budget permits.
                result_budget = max(1, result_budget // (len(searchable) - index))
            remaining = min(per_call, result_budget)
            if len(attempts) >= max_calls or remaining <= 0:
                break
            attempt: dict[str, Any] = dict(provider=name, route_id=route_id, status="STARTED",
                                           result_count=0, limit=remaining, lead_ids=[], usage={})
            attempts.append(attempt)
            persist()
            hits = []
            status = "EMPTY"
            try:
                for hit in islice(provider.search(route["query"], remaining), remaining):
                    hits.append(hit)
            except ProviderUnavailable as exc:
                disabled[name] = exc.reason
                status = exc.reason
            except Exception:
                status = "PROVIDER_FAILURE"

            attempt["result_count"] = len(hits)
            try:
                attempt["usage"] = _usage(getattr(provider, "last_usage", None))
            except Exception:
                # Usage is optional and cannot invalidate a completed search.
                attempt["usage"] = {}

            for hit in hits:
                lead, candidate = _register_hit(hit, leads, name, route_id, redactions)
                if lead is None:
                    continue
                if lead["lead_id"] not in attempt["lead_ids"]:
                    attempt["lead_ids"].append(lead["lead_id"])
                if not (jev and candidate and candidate.snippet and lead["jev"]["status"] == "NOT_REQUESTED"):
                    continue
                if classifier is not None and hasattr(classifier, "accepts") and not classifier.accepts(candidate):
                    continue
                if classifier_unavailable:
                    lead["jev"] = {"status": classifier_unavailable}
                elif state["classifications_attempted"] >= max_classifications:
                    lead["jev"] = {"status": "BUDGET_EXHAUSTED"}
                elif classifier is not None:
                    state["classifications_attempted"] += 1
                    lead["jev"] = {"status": "STARTED"}
                    persist()
                    try:
                        lead["jev"] = _classifier_result(classifier(candidate), redactions)
                    except ProviderUnavailable as exc:
                        lead["jev"] = {"status": exc.reason}
                        classifier_unavailable = exc.reason
                    except Exception:
                        # Adapter errors may embed responses or credentials.
                        lead["jev"] = {"status": "FAILED"}

            if status == "EMPTY":
                finished.add(name)
                if attempt["lead_ids"]:
                    status = "RETURNED"
                elif hits:
                    status = "NO_PUBLIC_HITS"
            attempt["status"] = status
            results_seen += len(hits)
            if attempt["status"] == "RETURNED" and not all_providers:
                completed.append(route_id)
            persist()
            if route_id in completed:
                break
        if route_id not in completed and applicable and {name for name, _ in applicable} <= finished:
            completed.append(route_id)

    if len(completed) == len(query_rows):
        state["stop_reason"] = "COMPLETE"
    elif not leads and set(disabled) == set(names) and len(set(disabled.values())) == 1:
        state["stop_reason"] = next(iter(disabled.values()))
    elif len(attempts) >= max_calls:
        state["stop_reason"] = "CALL_BUDGET"
    elif results_seen >= max_results:
        state["stop_reason"] = "RESULT_BUDGET"
    elif any(attempt["status"] == "INTERRUPTED" for attempt in attempts):
        state["stop_reason"] = "INTERRUPTED"
    else:
        state["stop_reason"] = "PROVIDERS_UNAVAILABLE"
    persist()
    return state

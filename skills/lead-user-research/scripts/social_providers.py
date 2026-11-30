"""Bounded public-source adapters. A retrieved item is a discovery lead."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlsplit

from provider_http import USER_AGENT, fetch_json
from screen_discovery import ENDPOINT as JEV_ENDPOINT, digest, make_request, parse_response as parse_screen, plan as plan_screen
from search_grok_x import ENDPOINT as GROK_RESPONSES, native_payload, parse_response, post_id

from social_research import ProviderFailure, ProviderUnavailable, SearchHit, normalize_primary_url

X_HOSTS = {"x.com", "www.x.com", "twitter.com", "www.twitter.com"}
REPO_SLUG = r"[A-Za-z0-9_.-]+"
ISSUE_PATH = re.compile(rf"/({REPO_SLUG})/({REPO_SLUG})/(?:issues|pull)/([1-9][0-9]*)/?")
VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")
REDDIT_THREAD = re.compile(r"/(?:r/[A-Za-z0-9_]+/)?comments/([a-z0-9]+)(?:/.*)?")
def request_json(url: str, *, params=None, body=None, token=None, headers=None, timeout=30):
    try:
        return fetch_json(url, params=params, body=body, token=token, headers=headers, timeout=timeout)
    except HTTPError as exc:
        try:
            if exc.code == 429 or exc.code == 403 and (
                exc.headers.get("Retry-After") or exc.headers.get("X-RateLimit-Remaining") == "0"
            ):
                raise ProviderUnavailable("RATE_LIMIT") from None
            if exc.code in {401, 403}:
                raise ProviderUnavailable("ACCESS_DENIED") from None
            raise ProviderFailure(f"HTTP_{exc.code}") from None
        finally:
            exc.close()
    except (URLError, TimeoutError, OSError, ValueError, RecursionError):
        raise ProviderFailure("UNUSABLE_RESPONSE") from None


def credential(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise ProviderUnavailable("MISSING_CREDENTIAL")
    if not value.isascii() or any(ord(char) <= 32 or ord(char) == 127 for char in value):
        raise ProviderUnavailable("INVALID_CREDENTIAL")
    return value


def thread_target(query):
    if not query.startswith("thread:"):
        return None
    target = normalize_primary_url(query[7:].strip())
    if not target:
        raise ProviderFailure("EXPECTED_PUBLIC_THREAD_URL")
    return target


class PublicProvider:
    thread_hosts: set[str]

    def accepts(self, query):
        if query.startswith("record:") and self.name not in {"github", "hacker-news"}:
            return False
        if not query.startswith(("thread:", "record:")):
            return True
        target = normalize_primary_url(query[7:].strip())
        return bool(target and urlsplit(target).hostname in self.thread_hosts)


def bounded(value):
    return value[:3500] if isinstance(value, str) else ""


def timestamp(epoch):
    if type(epoch) not in {int, float}:
        return None
    try:
        return datetime.fromtimestamp(epoch, tz=timezone.utc).isoformat()
    except (ValueError, OverflowError, OSError):
        return None


def source_dicts(value):
    return [row for row in value if isinstance(row, dict)] if isinstance(value, list) else []


class XSearch(PublicProvider):
    name = "x"
    thread_hosts = X_HOSTS

    def __init__(self, model="grok-4.7", max_ticks=None, max_lookups=0, *, from_date=None, to_date=None):
        self.model = model
        self.max_ticks = max_ticks
        self.from_date = from_date
        self.to_date = to_date
        self.spent_ticks = 0
        self.max_lookups = max_lookups
        self.lookup_calls = 0
        self.lookup_blocked = False
        self.unmeasured = False
        self.last_usage = {}

    def resume_usage(self, attempts):
        """Restore the paid budget while the runner owns the checkpoint lock."""
        self.spent_ticks = 0
        self.lookup_calls = 0
        self.unmeasured = False
        unbilled = {"MISSING_CREDENTIAL", "INVALID_CREDENTIAL", "BUDGET_EXHAUSTED", "ACCESS_DENIED", "RATE_LIMIT"}
        for attempt in attempts:
            usage = attempt.get("usage", {})
            ticks = usage.get("cost_in_usd_ticks")
            self.lookup_calls += usage.get("x_lookup_calls", int(attempt["status"] == "INTERRUPTED"))
            if type(ticks) is int and ticks >= 0:
                self.spent_ticks += ticks
            elif attempt["status"] not in unbilled:
                self.unmeasured = True

    def search(self, query, limit):
        self.last_usage = {}
        if self.max_ticks is not None and (self.unmeasured or self.spent_ticks >= self.max_ticks):
            raise ProviderUnavailable("BUDGET_EXHAUSTED")
        operation, separator, value = query.partition(":")
        if not separator or operation not in {"semantic", "keyword", "user", "thread"}:
            operation, value = "semantic", query
        value = value.strip()
        if operation == "thread":
            value = thread_target(query)
            if not post_id(value):
                raise ProviderFailure("EXPECTED_PUBLIC_X_POST")
        token = credential("XAI_API_KEY")
        if self.max_ticks is not None:
            # An ambiguous timeout can still incur a charge. Stop this paid adapter until reconciled.
            self.unmeasured = True
        body = native_payload(
            self.model, {"operation": operation, "query_or_post": value, "max_citations": limit},
            self.from_date, self.to_date, 1, 512, profiles=operation == "user",
        )
        if not (self.from_date and self.to_date):
            # Direct consumers may omit a date scope. The executable CLI requires one.
            for field in ("from_date", "to_date"):
                body["tools"][0].pop(field)
        response = request_json(GROK_RESPONSES, token=token, timeout=45, body=body)
        try:
            receipt = parse_response(response, profiles=operation == "user")
        except ValueError:
            raise ProviderFailure("INVALID_NATIVE_RECEIPT") from None
        counts = receipt["counts"]
        ticks = receipt["cost_in_usd_ticks"]
        self.unmeasured = ticks is None
        if not self.unmeasured:
            self.spent_ticks += ticks
        self.last_usage = {key: value for key, value in {
            **counts, "cost_in_usd_ticks": ticks,
            "input_tokens": receipt["input_tokens"], "output_tokens": receipt["output_tokens"],
        }.items() if value is not None}
        if any(value is None for value in counts.values()) or receipt["response_status"] != "completed":
            self.unmeasured = True
            raise ProviderFailure("INCOMPLETE_NATIVE_RECEIPT")
        if counts["x_search_calls"] < 1 or (operation != "user" and counts["x_users_fetched"] > 0):
            self.unmeasured = True
            raise ProviderFailure("NATIVE_TOOL_RECEIPT_MISSING_OR_OUT_OF_SCOPE")
        urls = receipt["citation_urls"][:limit]
        texts = self.lookup(urls)
        return [self.hit(url, texts, operation, value) for url in urls]

    def lookup(self, urls):
        ids = [url.rsplit("/", 1)[-1] for url in urls if "/status/" in url]
        if not ids or self.lookup_blocked or self.lookup_calls >= self.max_lookups:
            return {}
        try:
            token = credential("X_API_BEARER_TOKEN")
            self.lookup_calls += 1
            self.last_usage["x_lookup_calls"] = 1
            raw = request_json("https://api.x.com/2/tweets", token=token, params={
                "ids": ",".join(dict.fromkeys(ids)), "tweet.fields": "author_id,created_at,referenced_tweets",
                "expansions": "author_id", "user.fields": "protected",
            })
        except (ProviderUnavailable, ProviderFailure):
            self.lookup_blocked = True
            return {}
        if not isinstance(raw, dict):
            return {}
        includes = raw.get("includes")
        users = source_dicts(includes.get("users")) if isinstance(includes, dict) else []
        public_ids = {user.get("id") for user in users if user.get("protected") is False and isinstance(user.get("id"), str)}
        return {row["id"]: row for row in source_dicts(raw.get("data"))
                if isinstance(row.get("id"), str) and row["id"] in ids and isinstance(row.get("author_id"), str)
                and row["author_id"] in public_ids}

    @staticmethod
    def hit(url, posts, operation, query):
        post = posts.get(url.rsplit("/", 1)[-1], {}) if "/status/" in url else {}
        originals = [ref["id"] for ref in source_dicts(post.get("referenced_tweets"))
                     if ref.get("type") in ("quoted", "retweeted") and isinstance(ref.get("id"), str)
                     and ref["id"].isdigit() and len(ref["id"]) <= 25]
        return SearchHit(
            url, "X", bounded(post.get("text")), published_at=post.get("created_at"),
            original_url=f"https://x.com/i/web/status/{originals[0]}" if originals else None,
            retrieval_kind="native_x_search_public_post" if post else f"native_x_search_{operation}",
            thread_url=query if operation == "thread" else None,
        )


class GitHub(PublicProvider):
    name = "github"
    thread_hosts = {"github.com"}

    def search(self, query, limit):
        record = query.startswith("record:")
        target = thread_target("thread:" + query[7:] if record else query)
        # Public-only search must not inherit a credential that can see private repositories.
        headers = {"X-GitHub-Api-Version": "2022-11-28", "Accept": "application/vnd.github+json"}
        if target:
            parsed = urlsplit(target)
            match = ISSUE_PATH.fullmatch(parsed.path)
            if parsed.scheme != "https" or parsed.netloc != "github.com" or not match:
                raise ProviderFailure("EXPECTED_GITHUB_ISSUE")
            owner, repo, issue = match.groups()
            parent = f"https://github.com{parsed.path.rstrip('/')}"
            endpoint = f"https://api.github.com/repos/{owner}/{repo}/issues/{issue}"
            if record:
                comment = re.fullmatch(r"issuecomment-([1-9][0-9]*)", parsed.fragment)
                if comment:
                    comment_endpoint = f"https://api.github.com/repos/{owner}/{repo}/issues/comments/{comment[1]}"
                    payload = request_json(comment_endpoint, headers=headers)
                    if not isinstance(payload, dict) or normalize_primary_url(payload.get("html_url")) != target:
                        return []
                    return [self.hit(payload, parent)]
                if parsed.fragment:
                    return []
                payload = request_json(endpoint, headers=headers)
                return [self.hit(payload)] if isinstance(payload, dict) else []
            payload = request_json(endpoint + "/comments",
                                   params={"per_page": min(limit, 100)}, headers=headers)
            return [self.hit(row, parent) for row in source_dicts(payload)]
        payload = request_json("https://api.github.com/search/issues",
                               params={"q": query, "per_page": min(limit, 100)}, headers=headers)
        return [self.hit(row) for row in source_dicts(payload.get("items"))] if isinstance(payload, dict) else []

    @staticmethod
    def hit(value, thread=None):
        text = "\n".join(filter(None, (bounded(value.get("title")), bounded(value.get("body")))))
        return SearchHit(value.get("html_url", ""), "GitHub", bounded(text), published_at=value.get("created_at"),
                         thread_url=thread, retrieval_kind="issue_comment" if thread else "issue_search",
                         title=bounded(value.get("title")))


class Reddit(PublicProvider):
    name = "reddit"
    thread_hosts = {"reddit.com", "www.reddit.com"}

    def search(self, query, limit):
        token = credential("REDDIT_ACCESS_TOKEN")
        agent = os.environ.get("REDDIT_USER_AGENT", USER_AGENT)
        target = thread_target(query)
        if target:
            parsed = urlsplit(target)
            match = REDDIT_THREAD.fullmatch(parsed.path)
            if parsed.scheme != "https" or parsed.netloc not in {"www.reddit.com", "reddit.com"} or not match:
                raise ProviderFailure("EXPECTED_REDDIT_THREAD")
            (item,) = match.groups()
            payload = request_json(f"https://oauth.reddit.com/comments/{item}",
                                   params={"limit": limit, "depth": 2, "raw_json": 1},
                                   token=token, headers={"User-Agent": agent})
            if not isinstance(payload, list) or len(payload) != 2 or not self.public_posts(payload[0]):
                return []
            return self.comments(payload[1], target, limit)
        payload = request_json("https://oauth.reddit.com/search",
                               params={"q": query, "limit": min(limit, 100), "sort": "relevance", "raw_json": 1},
                               token=token, headers={"User-Agent": agent})
        return [self.hit(row) for row in self.public_posts(payload)]

    @staticmethod
    def children(listing):
        data = listing.get("data") if isinstance(listing, dict) else None
        return source_dicts(data.get("children")) if isinstance(data, dict) else []

    def public_posts(self, listing):
        return [
            row["data"] for row in self.children(listing)
            if row.get("kind") == "t3" and isinstance(row.get("data"), dict)
            and row["data"].get("subreddit_type") == "public" and not row["data"].get("quarantine")
        ]

    def comments(self, listing, thread, limit):
        pending = self.children(listing)
        result = []
        while pending and len(result) < limit:
            row = pending.pop(0)
            data = row.get("data")
            if row.get("kind") == "t1" and isinstance(data, dict):
                result.append(self.hit(data, thread))
                pending.extend(self.children(data.get("replies")))
        return result

    @staticmethod
    def hit(data, thread=None):
        location = data.get("permalink")
        source = f"https://www.reddit.com{location}" if isinstance(location, str) and location.startswith("/r/") else ""
        text = "\n".join(filter(None, (bounded(data.get("title")), bounded(data.get("selftext") or data.get("body")))))
        return SearchHit(source, "Reddit", bounded(text), published_at=timestamp(data.get("created_utc")),
                         thread_url=thread, retrieval_kind="comment" if thread else "post_search")


class YouTube(PublicProvider):
    name = "youtube"
    thread_hosts = {"youtube.com", "www.youtube.com"}
    last_usage = {}

    def search(self, query, limit):
        self.last_usage = {}
        target = thread_target(query)
        token = credential("YOUTUBE_API_KEY")
        # The API accepts the project key in an HTTP header, keeping it out of the URL.
        headers = {"X-Goog-Api-Key": token}
        if target:
            parsed = urlsplit(target)
            video = parse_qs(parsed.query).get("v", [""])[0]
            if (parsed.scheme != "https" or parsed.netloc not in {"www.youtube.com", "youtube.com"}
                    or parsed.path != "/watch" or not VIDEO_ID.fullmatch(video)):
                raise ProviderFailure("EXPECTED_YOUTUBE_VIDEO")
            self.last_usage = {"http_requests": 1}
            metadata = request_json("https://www.googleapis.com/youtube/v3/videos",
                                    params={"part": "status", "id": video}, headers=headers)
            records = source_dicts(metadata.get("items")) if isinstance(metadata, dict) else []
            if not any(row.get("id") == video and isinstance(row.get("status"), dict)
                       and row["status"].get("privacyStatus") == "public" for row in records):
                return []
            self.last_usage = {"http_requests": 2}
            payload = request_json("https://www.googleapis.com/youtube/v3/commentThreads",
                                   params={"part": "snippet", "videoId": video, "maxResults": min(limit, 100),
                                           "textFormat": "plainText"}, headers=headers)
            return [self.comment(row, video) for row in source_dicts(payload.get("items"))] if isinstance(payload, dict) else []
        self.last_usage = {"http_requests": 1}
        payload = request_json("https://www.googleapis.com/youtube/v3/search",
                               params={"part": "snippet", "type": "video", "q": query, "maxResults": min(limit, 50)},
                               headers=headers)
        return [self.video(row) for row in source_dicts(payload.get("items"))] if isinstance(payload, dict) else []

    @staticmethod
    def video(row):
        item = row.get("id") or {}
        snippet = row.get("snippet") or {}
        key = item.get("videoId", "")
        url = f"https://www.youtube.com/watch?v={key}" if isinstance(key, str) and VIDEO_ID.fullmatch(key) else ""
        return SearchHit(url, "YouTube", bounded(snippet.get("description")),
                         published_at=snippet.get("publishedAt"), retrieval_kind="video_description")

    @staticmethod
    def comment(row, video):
        top = (row.get("snippet") or {}).get("topLevelComment") or {}
        snippet = top.get("snippet") or {}
        key = top.get("id")
        parent = f"https://www.youtube.com/watch?v={video}"
        url = f"{parent}&{urlencode({'lc': key})}" if isinstance(key, str) and key else ""
        return SearchHit(url, "YouTube", bounded(snippet.get("textDisplay")),
                         published_at=snippet.get("publishedAt"), thread_url=parent, retrieval_kind="comment")


class HackerNews(PublicProvider):
    name = "hacker-news"
    thread_hosts = {"news.ycombinator.com"}

    def search(self, query, limit):
        record = query.startswith("record:")
        target = thread_target("thread:" + query[7:] if record else query)
        if target:
            parsed = urlsplit(target)
            story = parse_qs(parsed.query).get("id", [""])[0]
            if (parsed.scheme != "https" or parsed.netloc != "news.ycombinator.com"
                    or parsed.path != "/item" or not re.fullmatch(r"[1-9][0-9]{0,12}", story)):
                raise ProviderFailure("EXPECTED_HACKER_NEWS_ITEM")
            if record:
                row = request_json(f"https://hacker-news.firebaseio.com/v0/item/{story}.json")
                if not isinstance(row, dict) or str(row.get("id")) != story or row.get("dead") or row.get("deleted"):
                    return []
                return [SearchHit(target, "Hacker_News", bounded(row.get("text") or row.get("title")),
                                  original_url=row.get("url") if not row.get("text") else None,
                                  published_at=timestamp(row.get("time")), title=bounded(row.get("title")))]
            payload = request_json("https://hn.algolia.com/api/v1/search", params={
                "tags": f"comment,story_{story}", "hitsPerPage": min(limit, 100),
            })
        else:
            payload = request_json("https://hn.algolia.com/api/v1/search", params={
                "query": query, "tags": "(story,comment)", "hitsPerPage": min(limit, 100),
            })
        rows = source_dicts(payload.get("hits")) if isinstance(payload, dict) else []
        results = []
        for row in rows:
            item_id = row.get("objectID")
            if not isinstance(item_id, str) or not item_id.isdigit():
                continue
            title = bounded(row.get("title"))
            body = bounded(row.get("comment_text") or row.get("story_text"))
            story_id = str(row.get("story_id", ""))
            story = (f"https://news.ycombinator.com/item?id={story_id}"
                     if story_id.isdigit() and story_id != item_id else target)
            results.append(SearchHit(
                f"https://news.ycombinator.com/item?id={item_id}", "Hacker_News", body or title,
                original_url=row.get("url") if not body else None,
                published_at=row.get("created_at"), thread_url=story, retrieval_kind="algolia_item", title=title,
            ))
        return results



class Jev:
    """Use the canonical eight-lane screener on the exact approved requests only."""

    name = "jev"

    def __init__(self, corpus, approval, *, model="jev-1.14.0", max_calls=8):
        manifest = plan_screen(corpus, model, max_calls)
        if approval != digest(manifest):
            raise ValueError("Jev approval must match the exact screening preview")
        self.context = corpus["context"]
        self.model = model
        self.calls = 0
        self.max_calls = max_calls
        self.disabled = False
        self.approved = {digest(make_request(self.context, item, model)) for item in corpus["items"][:max_calls]}

    def accepts(self, hit):
        return digest(self.payload(hit)) in self.approved

    def payload(self, hit):
        return make_request(self.context, {"excerpt": hit.snippet}, self.model)

    def __call__(self, hit):
        if self.disabled or self.calls >= self.max_calls:
            raise ProviderUnavailable("BUDGET_EXHAUSTED")
        payload = self.payload(hit)
        approved_request = digest(payload)
        if approved_request not in self.approved:
            raise ProviderUnavailable("ACCESS_DENIED")
        token = credential("TYPESAFE_API_KEY")
        self.calls += 1
        self.approved.remove(approved_request)
        try:
            response = request_json(JEV_ENDPOINT, token=token, body=payload)
        except ProviderUnavailable:
            self.disabled = True
            raise
        scores, usage = parse_screen(response, self.model)
        return {"label": "UNASSESSED", "scores": scores, "signals": [], "model": self.model,
                "usage": usage, "escalate": True}

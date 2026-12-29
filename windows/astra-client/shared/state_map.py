"""Ephemeral, per-tab UI snapshots. Only allowlisted controls leave the computer."""
from collections import Counter, OrderedDict
import hashlib
import json
import re
import secrets
import threading
import time
import unicodedata


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


_CLOCK = re.compile(r"(?<!\w)(?:\d{4}-\d\d-\d\d[T ])?\d{1,2}:\d\d(?::\d\d(?:\.\d+)?)?(?:Z|[+-]\d\d:\d\d)?(?!\w)")
_AUTO = re.compile(r"^(?:(?:css|react|radix|ember|mui|headlessui|generated|auto)[-_:]?\w{3,}|:r\w+:|[0-9a-f]{12,}|\d{10,})$", re.I)


def clean(text):
    text = unicodedata.normalize("NFKC", str(text or ""))
    return " ".join(_CLOCK.sub(" ", text).split()).strip(" |·")


def normalized_intent(text):
    return clean(text).casefold().replace("ё", "е").rstrip(".!? ")


def build_compact_state(window_title, url, elements):
    compact = []
    for item in elements:
        if not isinstance(item, dict):
            continue
        if (item.get("hidden") or item.get("disabled") or item.get("aria-hidden") in ("true", True)
                or item.get("visible", True) is False or item.get("clickable", True) is False):
            continue
        role = clean(item.get("role")).casefold()
        label = clean(item.get("text") or item.get("aria-label"))
        identity = clean(item.get("id"))
        if not role or not label:
            continue
        if not identity or _AUTO.fullmatch(identity):
            identity = "el-" + digest([role, label])[:12]
        compact.append({"id": identity, "role": role, "text": label})
    compact.sort(key=canonical)
    state = {"window_title": clean(window_title), "url": str(url or "").strip(), "elements": compact}
    state["state_hash"] = digest(state)[:8]
    return state


def compute_diff(prev_elements, curr_elements):
    # A multiset preserves duplicate buttons and detects changes to text or role.
    old, new = (Counter(map(canonical, seq)) for seq in (prev_elements, curr_elements))
    return {"added": [json.loads(k) for k in sorted((new-old).elements())],
            "removed": [json.loads(k) for k in sorted((old-new).elements())]}


def make_payload(intent, previous, current):
    data = {"intent": normalized_intent(intent), "state_hash": current["state_hash"]}
    if previous == current:
        data["unchanged"] = True
    else:
        data["diff"] = compute_diff(previous["elements"] if previous else [], current["elements"])
    return data


class StateCache:
    """Bounded cache. Never authorize a click from the eight-character hash alone."""
    def __init__(self, capacity=64, ttl=45):
        self.lock = threading.RLock()
        self.capacity, self.ttl = capacity, ttl
        self.tabs = OrderedDict()
        self.pending = {}

    def begin(self, tab, intent, state):
        now = time.monotonic()
        intent = normalized_intent(intent)
        with self.lock:
            self.pending = {k:v for k,v in self.pending.items() if v[0] != tab and v[1] > now}
            prev, actions, expires, _ = self.tabs.pop(tab, (None, {}, 0, None))
            if expires <= now:
                prev = None
            if prev != state:
                actions = {}
            token = secrets.token_hex(16)
            self.tabs[tab] = (state, actions, now+self.ttl, token)
            if len(self.tabs) > self.capacity:
                self.tabs.popitem(last=False)
            key = (intent, state["state_hash"])
            self.pending[token] = (tab, now+min(self.ttl,6), key, None)
            if len(self.pending)>self.capacity:
                self.pending.pop(next(iter(self.pending)))
            return token, actions.get(key), make_payload(intent, prev, state)

    def invalidate(self,tab):
        with self.lock:
            self.tabs.pop(tab,None)
            self.pending={k:v for k,v in self.pending.items() if v[0]!=tab}

    def propose(self, token, action):
        with self.lock:
            entry = self.pending.get(token)
            if not entry or entry[1] <= time.monotonic() or entry[0] not in self.tabs:
                return False
            self.pending[token] = (*entry[:3], action)
            return True

    def finish(self, tab, token, success):
        with self.lock:
            entry = self.pending.get(token)
            if not entry or entry[0] != tab:
                return False
            del self.pending[token]
            current = self.tabs.get(tab)
            if not current or current[3] != token or entry[1] <= time.monotonic():
                return False
            actions, key = current[1], entry[2]
            if not success or not entry[3]:
                actions.pop(key, None)
                return False
            if len(actions) >= 64 and key not in actions:
                actions.pop(next(iter(actions)))
            actions[key] = entry[3]
            return True


# The cloud may choose one navigation label. No DOM IDs, input values, URLs,
# personal titles, arbitrary user instructions, forms or executable code are sent.
LABELS = frozenset(("далее", "назад", "вперед", "еще", "показать еще", "следующая", "предыдущая",
                    "следующая страница", "предыдущая страница", "next", "previous", "load more",
                    "show more", "more", "next page", "previous page", "další", "předchozí",
                    "больше", "показать больше", "следующая страница результатов"))
YEAR = re.compile(r"(?:19|20)\d{2}")
NAV = re.compile(r"(?:(?:еще|больше|увидеть|показать|хочу|дальше|продолжить|открыть|перейти|вывести|результатов|"
                 r"результаты|страниц[аыу]|следующ(?:ая|ую|ие)|предыдущ(?:ая|ую|ие)|другие|где|можно|"
                 r"на|к|вперед|назад|дальнейшие|покажи|видео|фильмы|списк[ау]|загрузить|новые|листать|далее) ?){1,12}")


def public_state(title, url, rows):
    controls = []
    for row in rows:
        if not isinstance(row, dict) or row.get("role") not in ("button", "link", "option"):
            continue
        text = normalized_intent(row.get("text"))
        if text in LABELS or YEAR.fullmatch(text):
            controls.append(dict(row, id="", text=text))
    return build_compact_state(title, url, controls)


def measure(state, intent, payload):
    before = canonical({"elements": state["elements"], "intent": normalized_intent(intent)})
    after = canonical(payload) if payload else ""
    return {"full_chars": len(before), "sent_chars": len(after),
            "saved_chars": len(before)-len(after),
            "estimated_tokens_saved": (len(before)+3)//4 - (len(after)+3)//4}

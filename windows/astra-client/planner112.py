"""Local task calendar. Client owns the lock and atomically protects the full profile."""
import datetime as dt
import re
import secrets
import time

MINUTES = (-1, 0, 5, 10, 15, 30, 60, 1440)
WORDS = {w: i for i, w in enumerate(
    "ноль один два три четыре пять шесть семь восемь девять десять одиннадцать "
    "двенадцать тринадцать четырнадцать пятнадцать шестнадцать семнадцать "
    "восемнадцать девятнадцать двадцать".split())}
WORDS.update({"одну": 1, "одна": 1, "две": 2, "тридцать": 30, "сорок": 40,
              "пятьдесят": 50, "полчаса": 30})
PREFIX = re.compile(r"^(?:астра[, ]+)?(?:напомни(?: мне)?|(?:создай|добавь|запиши) задачу)\b[,: ]*", re.I)
SECRET = re.compile(r"nvapi-|gsk_|sk-or-|AIza|sk-(?:proj-)?[\w-]{15,}|gh[pours]_|"
                    r"(?:пароль|password|api.?key|токен|bearer)\s*[:= ]\s*\S+", re.I)


class Invalid(Exception):
    """Only these curated local messages are suitable for display."""


def is_command(text):
    """Keep dated memory questions on the existing local recall route."""
    if not isinstance(text, str) or not PREFIX.match(text):
        return False
    phrase = PREFIX.sub("", text)
    if re.match(r"^(?:о ч[её]м|чем|что|как|сколько|где|когда|какие)\b", phrase, re.I):
        return False
    return True


def _title(value):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= 140:
        raise Invalid("Введи название задачи длиной до 140 символов.")
    if SECRET.search(value):
        raise Invalid("Убери пароли и ключи из названия задачи.")
    return " ".join(value.split())


def _local(day, clock):
    # A naive datetime here explicitly uses the OS timezone, including DST on that date.
    try:
        if not (isinstance(day, str) and isinstance(clock, str)
                and re.fullmatch(r"\d{4}-\d\d-\d\d", day)
                and re.fullmatch(r"\d\d:\d\d", clock)):
            raise ValueError()
        point = dt.datetime.fromisoformat(day + "T" + clock)
        if not 2000 <= point.year <= 2099:
            raise ValueError()
        stamp = int(point.timestamp())
        if dt.datetime.fromtimestamp(stamp) != point:
            raise ValueError()
        return stamp
    except (ValueError, OverflowError, OSError):
        raise Invalid("Проверь местную дату и время. Такого момента нет в календаре.") from None


def _number(text):
    if text.isdecimal():
        return int(text) if len(text) <= 4 else -1
    parts = text.lower().split()
    if len(parts) == 1:
        return WORDS.get(parts[0], -1)
    if len(parts) == 2 and WORDS.get(parts[0]) in (20, 30, 40, 50) and 1 <= WORDS.get(parts[1], 0) <= 9:
        return WORDS[parts[0]] + WORDS[parts[1]]
    return -1


def _parse(text, now, selected):
    if not isinstance(text, str) or len(text) > 280:
        raise Invalid("Укажи время и короткое название.")
    text = PREFIX.sub("", " ".join(text.split())).strip(" ,.!?")
    # Preserve sub-minute precision for existing voice commands.
    match = re.fullmatch(r"через\s+(?:(\d{1,4}|[а-яё]+(?: [а-яё]+)?)\s+)?"
                         r"(секунд[уы]?|минут[уы]?|час(?:а|ов)?|полчаса)(?:[, ]+(.+))?", text, re.I)
    if match:
        n = _number(match[1]) if match[1] else 1
        seconds = n * {"сек": 1, "мин": 60, "час": 3600, "пол": 1800}[match[2][:3].lower()]
        if not 1 <= seconds <= 2678400:
            raise Invalid("Укажи интервал от секунды до 31 дня.")
        return _title(match[3] or "Напоминание"), int(now) + seconds + 1
    if re.match(r"^через\b", text, re.I):
        raise Invalid("Укажи интервал, например «Через пять минут сделать перерыв».")
    today = dt.datetime.fromtimestamp(now).date()
    date = re.search(r"\b(сегодня|завтра|послезавтра)\b", text, re.I)
    if date:
        day = today + dt.timedelta(days={"сегодня": 0, "завтра": 1, "послезавтра": 2}[date[0].lower()])
        text = (text[:date.start()] + text[date.end():]).strip(" ,")
    else:
        day = dt.datetime.fromtimestamp(_local(selected, "12:00")).date() if selected else today
    match = re.search(r"(?<!\S)(?:в\s+)?([0-9]{1,2})[:.]([0-9]{2})(?=[, ]|$)", text, re.I)
    if match:
        hour, minute = int(match[1]), int(match[2])
    else:
        match = re.search(r"(?<!\S)в\s+(\d{1,2}|двадцать (?:один|два|три)|[а-яё]+)(?: час(?:а|ов)?)?(?=[, ]|$)", text, re.I)
        if not match or _number(match[1]) < 0:
            raise Invalid("Укажи время, например «Завтра в 10:30 встреча».")
        hour, minute = _number(match[1]), 0
    when = _local(day.isoformat(), f"{hour:02}:{minute:02}")
    if not date and day == today and when <= now:
        when = _local((day + dt.timedelta(days=1)).isoformat(), f"{hour:02}:{minute:02}")
    return _title((text[:match.start()] + text[match.end():]).strip(" ,")), when


def _task(title, when, lead=0):
    return dict(id=secrets.token_hex(10), text=title, when=when, lead=lead, done=False, sent=False)


def _armed(row):
    return row["lead"] >= 0 and not row["done"] and not row["sent"]


def _read(settings):
    tasks = [dict(t) for t in settings.get("calendar112", [])]
    known = {t["id"] for t in tasks}
    imported = False
    # Migrate legacy skills_core alarms once. Keep the pending alarm mirror
    # compatible with older clients and their existing 100-alarm cap.
    for alarm in settings.get("alarms", []):
        if alarm.get("task") not in known:
            tasks.append(_task(alarm["text"], int(alarm["when"])))
            imported = True
    return tasks, imported


def _view(row):
    point = dt.datetime.fromtimestamp(row["when"])
    return dict(row, date=point.date().isoformat(), clock=point.strftime("%H:%M"))


def execute(settings, request, *, now=None):
    """Return (RPC reply, profile changes). No database, file, model or network side effects."""
    now = time.time() if now is None else now
    tasks, changed = _read(settings)
    action = request.get("action", "list")
    target = None
    reply = {}
    if action == "due":
        items = []
        for row in sorted(tasks, key=lambda t: t["when"] - t["lead"] * 60):
            if _armed(row) and row["when"] - row["lead"] * 60 <= now:
                items.append(row["text"])
                row["sent"] = changed = True
        reply = dict(items=items)
    elif action == "quick":
        title, when = _parse(request.get("text"), now, request.get("date"))
        if when <= now:
            raise Invalid("Это время уже прошло. Укажи будущее время.")
        target = _task(title, when)
        tasks.append(target)
        changed = True
    elif action in ("save", "check", "delete"):
        key = request.get("id")
        row = next((t for t in tasks if t["id"] == key), None)
        if not row and (key is not None or action != "save"):
            raise Invalid("Задача уже удалена. Обнови календарь.")
        if action == "delete":
            tasks.remove(row)
        elif action == "check":
            if type(request.get("done")) is not bool:
                raise Invalid("Проверь статус задачи.")
            row["done"] = request["done"]
            if not row["done"] and row["when"] - row["lead"] * 60 <= now:
                row["sent"] = True
        else:
            title = _title(request.get("text"))
            when = _local(request.get("date"), request.get("clock"))
            lead = request.get("lead", 0)
            if type(lead) is not int or lead not in MINUTES:
                raise Invalid("Выбери время напоминания из списка.")
            if row:
                # A title-only edit must not change a voice alarm's exact second or re-arm it.
                if (request["date"], request["clock"]) == (_view(row)["date"], _view(row)["clock"]):
                    when = row["when"]
                if (when, lead) != (row["when"], row["lead"]):
                    if lead >= 0 and when - lead * 60 <= now:
                        raise Invalid("Напоминание уже в прошлом. Измени время или отключи его.")
                    row.update(when=when, lead=lead, sent=False)
                row["text"] = title
                target = row
            else:
                weekdays = request.get("weekdays") is True
                start = dt.datetime.fromtimestamp(when).date()
                if weekdays and start.weekday() > 4:
                    raise Invalid("Для серии по будням выбери рабочий день.")
                if lead >= 0 and when - lead * 60 <= now:
                    raise Invalid("Напоминание уже в прошлом. Измени время или отключи его.")
                for i in range(14 if weekdays else 1):
                    day = start + dt.timedelta(days=i)
                    if weekdays and day.weekday() > 4:
                        continue
                    task = _task(title, _local(day.isoformat(), request["clock"]), lead)
                    if weekdays:
                        task["weekdays"] = True
                    tasks.append(task)
                    target = target or task
        changed = True
    elif action != "list":
        raise Invalid("Неизвестное действие планировщика.")
    if action in ("save", "quick", "check"):
        if (len(tasks) > 1000 and not request.get("id")) or sum(_armed(t) for t in tasks) > 100:
            raise Invalid("Можно хранить 1000 задач и 100 активных напоминаний. Удали ненужные.")
    if action != "due":
        reply = dict(items=[_view(t) for t in sorted(tasks, key=lambda t: t["when"])],
                     today=dt.datetime.fromtimestamp(now).date().isoformat())
        if target:
            reply["saved"] = _view(target)
    updates = {}
    if changed:
        pending = [dict(when=t["when"] - t["lead"] * 60, text=t["text"], task=t["id"]) for t in tasks if _armed(t)]
        updates = dict(calendar112=tasks, alarms=pending)
    return reply, updates

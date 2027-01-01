"""Document-only validation and verifiable, restartable chapter checkpoints."""
from difflib import SequenceMatcher
import hashlib
import json
import re

_SERVICE=re.compile(r"(?i)^(?:визуализация|візуалізація|visualization|иллюстрация|генерация изображения|visual)[*: —-]+.*(?:ключ|квот|очеред|недоступ|генерац|API|BYOK|provider|key|timeout|таймаут)|^(?:лог генерации|image prompt|статус очереди|диагностика очереди|статус экспорта|подготовка голоса|инструкции для модели|системный промпт|требования к выводу)\s*[:—]|^(?:ввиду |из-за |при |если )?(?:нет |отсутств\w* |не подключ\w* |без |не задан\w* )(?:активн\w* )?(?:API[- ]?)?ключ\w*\b|^(?:добавь|выведи|покажи|без дублей|обнови заголовок).*(?:H1|H2|чата|lazy.byok|диагностику)")
_OFFTOPIC=re.compile(r"(?i)\b(?:бытов\w* предмет\w*|личн\w* вещ\w*|складск\w* систем\w*|сезонн\w* хранени\w* теплов\w* энерги\w*|household items|personal belongings|warehouse systems|seasonal thermal energy storage)\b")

def clean(text):
    result=[]
    code=False
    for line in text.splitlines():
        stripped=line.strip()
        if stripped.startswith(chr(96)*3):code=not code
        if not code and (_SERVICE.search(stripped.strip(" *#>_–-")) or
                re.search(r"(?i)lazy.byok.*(?:карто|чат|ключ|connect|пропуск)|(?:ключ|пропус|карточк|подключ).*lazy.byok",line)):
            while result and (not result[-1].strip() or re.fullmatch(r"[-*_]{3,}",result[-1].strip())):result.pop()
            continue
        result.append(line)
    return "\n".join(result).strip()

def similar(left,right):
    def norm(s):
        s=re.sub(r"(?i)^\W*(?:(?:глава|раздел|розділ|chapter|section)\s+)?\d+[.): -]+\s*","",s)
        return ' '.join(re.findall(r"\w+",s.casefold().replace("ё","е")))
    a,b=norm(left),norm(right)
    return bool(a and b and SequenceMatcher(None,a,b,autojunk=False).ratio()>.75)

def minimum_rows(task):
    count=re.findall(r"(?i)\b(\d{1,2})\s+(?:позици\w*|строк\w*|рядк\w*|решени\w*|вендор\w*|rows?|vendors?|entries)\b",task)
    count+=re.findall(r"(?i)\(\s*(?:минимум|не менее|at least|minimum)\s+(\d{1,2})\s*\)",task)
    if count:return max(map(int,count))
    return 3 if re.search(r"(?i)сравнительн\w*\s+таблиц|таблиц\w* сравнения|порівняльн\w+ таблиц|comparison table",task) else 0

def tables(text):
    rows=[]
    code=False
    for line in [*text.splitlines(),""]:
        s=line.strip()
        if s.startswith(chr(96)*3):code=not code
        if not code and s.startswith("|") and s.count("|")>=2:
            rows.append([x.strip() for x in re.split(r"(?<!\\)\|",s[1:].removesuffix("|"))])
        elif rows:
            yield rows
            rows=[]

def insert_analysis(body,additional,final_pattern):
    anchor=re.search(r"(?im)^#{1,4}\s+(?:"+final_pattern+r")\b",body)
    at=anchor.start() if anchor else len(body)
    chunk=additional.strip()
    if (not chunk or chunk in body or "|" in chunk or re.search(r"(?m)^\s*#",chunk)):
        return body
    return (body[:at].rstrip()+"\n\n"+chunk+"\n\n"+body[at:]).strip()

def check_table(text,required=0,refs=()):
    found=0
    for rows in tables(text):
        width=len(rows[0])
        if (len(rows)<3 or width<2 or any(len(row)!=width or not all(row) for row in rows)
                or not all(re.fullmatch(r":?-{3,}:?",v) for v in rows[1])):
            return "Проверь таблицу. В каждой строке одинаковое число заполненных ячеек, после шапки нужна строка | --- | … |."
        names=set()
        for row in rows[2:]:
            name=re.sub(r"\[S?\d+\]","",row[0],flags=re.I).strip(" *").casefold()
            if not name or name in names:return "Повтор или пустое название в таблице."
            if required and re.match(r"(?i)^(?:прочие|другие|остальные|иные|стандартные|типовые|other|miscellaneous|інші)\b",name):
                return "Замени обобщённую строку конкретным объектом из источников."
            names.add(name)
            if refs:
                ids=[int(n) for n in re.findall(r"(?i)\[S?(\d+)\]",' '.join(row))]
                if not ids or not all(1<=n<=len(refs) for n in ids):
                    return "Каждой строке нужна ссылка [номер] на прочитанный материал об этом объекте."
                if any(not re.sub(r"\[S?\d+\]","",v).strip(" *") for v in row):
                    return "Не оставляй ячейки только с номером источника."
        found=max(found,len(names))
    if found<required:return f"Нужна таблица минимум из {required} разных строк, сейчас {found}."
    return ""

def noise(text,topic,refs):
    if refs and re.search(r"(?i)\b(?:станов\w+|явля\w+|стал\w*)\s+(?:отраслевым |общепринятым )?стандартом\b|\bindustry standard\b",text):
        if not any(re.search(r"(?i)\b(?:стандарт\w*|standard[s]?|ISO|IEC|IEEE)\b",r.get("excerpt","")) for r in refs):
            return "Не приписывай статус стандарта без прямого подтверждения. Опиши конкретный пример применения."
    for match in _OFFTOPIC.finditer(text):
        phrase=match[0].casefold()
        if phrase not in topic.casefold() and not any(phrase in r.get("excerpt","").casefold() for r in refs):
            return "Удали неподтверждённое отступление «"+match[0]+"». Держись темы исследования."
    return ""

class ExportGate:
    @staticmethod
    def markdown(text,title):
        lines=text.splitlines()
        code=False
        visible=[]
        for line in lines:
            if line.strip().startswith(chr(96)*3):code=not code
            elif not code:visible.append(line)
        if code or sum(line.startswith("# ") for line in visible)!=1:raise ValueError("Invalid Markdown title or code block")
        first=next((line[3:] for line in visible if line.startswith("## ")),"")
        if similar(first,title):raise ValueError("Repeated document heading")
        issue=check_table(text)
        if issue:raise ValueError(issue)
        if clean(text)!=text.strip():raise ValueError("Production notes in exported file")

def checkpoint(state,index):
    import documents117 as docs
    run=state["run"]
    part=state["parts"][index]
    raw=run["raw"][index]
    ids=sorted({int(n) for n in re.findall(r"(?i)\[S?(\d+)\]",raw["text"])})
    if any(n<1 or n>len(run["records"]) for n in ids):raise ValueError("Unknown source in saved chapter")
    payload=[state["id"],run["id"],state["title"],index,part["title"],part["text"],raw,
             [(run["records"][n-1].get("url"),run["records"][n-1].get("excerpt")) for n in ids]]
    digest=hashlib.sha256(json.dumps(payload,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
    return dict(section_index=index+1,status="validated",content_hash=digest,
                source_ids=["S"+str(n) for n in ids],word_count=docs._words(part["text"]))

def recover(state):
    """Retain valid later sections in a backlog. Only the broken gap is generated."""
    import documents117 as docs
    run=state["run"]
    if "checks" not in run:return False
    valid={}
    for i,record in enumerate(run["checks"][:len(state["chapters"])]):
        try:
            if record==checkpoint(state,i):
                valid[str(i)]=[state["parts"][i],run["raw"][i],record]
        except (ValueError,TypeError,KeyError,IndexError):
            continue
    size=0
    while str(size) in valid:size+=1
    if size==len(state["parts"])==len(run["raw"])==len(run["checks"]):return False
    run.setdefault("pending",{}).update({k:v for k,v in valid.items() if int(k)>size})
    del state["parts"][size:],run["raw"][size:],run["checks"][size:]
    state["words"]=sum(docs._words(p["text"]) for p in state["parts"])
    return True

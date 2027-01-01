"""Read current public tariffs, keeping price, unit, product and seller together."""
from html.parser import HTMLParser
import re
from urllib.parse import urlsplit

# Entry points, not cached rates. Each page must still pass DNS, TLS and content checks.
CATALOGS={
    "https://lambda.com/instances":"Lambda",
    "https://www.runpod.io/pricing":"Runpod",
    "https://docs.digitalocean.com/products/droplets/details/pricing/":"DigitalOcean",
    "https://nebius.com/prices":"Nebius",
    "https://www.coreweave.com/pricing":"CoreWeave",
    "https://docs.digitalocean.com/products/paperspace/pricing/":"Paperspace",
    "https://vast.ai/pricing":"Vast.ai",
    "https://www.runpod.io/product/cloud-gpus":"Runpod",
}
SKU=re.compile(r"(?i)(?<!\w)(?:[ABH][12435689]\d{1,2}[a-z]?|L4(?:0S?)?|T4|V100|MI[23]\d{2}X|RTX\s*(?:PRO\s*)?[2-6]\d{3}(?:\s*Ti)?)(?!\w)")
MONEY=re.compile(r"(?i)(?:[$€£₽]\s*\d+(?:[.,]\d+)?|(?<![\w.,])\d+(?:[.,]\d+)?\s*(?:USD|EUR|руб\.?|₽|€|\$(?!\s*\d)))")
HOUR=re.compile(r"(?i)(?:\bhour(?:ly|s)?\b|/\s*(?:gpu[ -/]?)?(?:ч\b|h(?:r|rs)?\b)|\bчас\w*)")
def pricing(q):
    return bool(re.search(r"(?i)\b(?:тариф\w*|цен[аыоуе]|прайс\w*|цін\w*|вартіст\w*|pricing|rates?|prices?|rental|стоимост\w*|аренд\w*)\b",q))

def gpu(q):
    return bool(re.search(r"(?i)\b(?:gpus?|гпу|видеокарт\w*|відеокарт\w*)\b",q) and
                (pricing(q) or re.search(r"(?i)\b(?:облачн\w*|хмарн\w*|cloud|rental|on-demand)\b",q)
                 and re.search(r"(?i)сравн|порівн|рендер|render|llm|compar",q)))

class Visible(HTMLParser):
    """Bounded, visible text. Do not execute scripts or ingest hidden JSON."""
    def __init__(self):
        super().__init__()
        self.skip=[]
        self.chunks=[]
        self.rows=[]
        self.row=None
        self.meta=[]
        self.title=[]
        self.head=False
    def handle_starttag(self,t,attrs):
        if self.skip:
            if t==self.skip[-1]:self.skip.append(t)
            return
        a=dict(attrs)
        if t=="title":self.head=True
        if t=="meta" and (a.get("name") or a.get("property")) in ("description","og:description"):
            self.meta.append((a.get("content") or "")[:550])
        if t in ("script","style","nav","footer","aside","iframe","svg","form","template","noscript") or (t in ("div","span","section","tr","p") and ("hidden" in a or a.get("aria-hidden")=="true")):
            self.skip.append(t)
        elif t=="tr":self.row=[]
    def handle_endtag(self,t):
        if self.skip:
            if t==self.skip[-1]:self.skip.pop()
            return
        if t=="title":self.head=False
        if t=="tr" and self.row:
            self.rows.append(" ".join(self.row))
            self.row=None
    def handle_data(self,d):
        d=" ".join(d.split())
        if self.skip or not d:return
        if self.head:self.title.append(d)
        elif len(d)<=1600:
            self.chunks.append(d)
            if self.row is not None:self.row.append(d)

def read(raw,url,safe):
    doc=Visible()
    doc.feed(raw)
    title=" ".join(doc.title)[:200]
    name=CATALOGS.get(url,urlsplit(url).hostname)
    if not title or not safe(title) or re.search(r"(?i)captcha|access denied|not found|forbidden",title):return []
    body=re.sub(r"([$€£])\s+(?=\d)",r"\1"," ".join(doc.chunks))
    if not HOUR.search(body) or not re.search(r"(?i)GPU|NVIDIA|VRAM",body):return []
    # Prefer native table rows. For card layouts split at product boundaries
    # rather than joining a price to a GPU from a neighbouring card.
    rows=[row for row in doc.rows if SKU.search(row) and MONEY.search(row)]
    match=re.search(r"(?i)Item vCPUs RAM, GB Preemptible, GPU-hour .{0,6}On-demand, GPU-hour",body)
    if match:
        rows.extend(re.findall(r"NVIDIA (?:HGX )?[A-Z0-9]+ [0-9]+ [0-9]+ from [$][\d.]+ [$][\d.]+",body[match.end():match.end()+1000]))
    if not rows:
        hits=list(SKU.finditer(body))
        for i,m in enumerate(hits):
            end=hits[i+1].start() if i+1<len(hits) else len(body)
            s=body[m.start():min(end,m.start()+200)]
            if MONEY.search(s) and HOUR.search(s):rows.append(s)
    rows=[r.strip() for r in dict.fromkeys(rows) if len(r)<=290 and safe(r) and len({m[0].lower() for m in SKU.finditer(r)})==1]
    if not rows:return []
    headings=[t for t in doc.rows if HOUR.search(t) and not MONEY.search(t) and len(t)<150 and safe(t)]
    rows.sort(key=lambda r:(not bool(re.search(r"(?i)\bH100\b",r)),not bool(re.search(r"(?i)\bA100\b|4090",r))))
    heading=match[0] if match else next((x for x in headings if "GPU" in x), "Hourly GPU pricing")
    if name=="CoreWeave":
        rows=[r for r in rows if "GPU Count" in r]
        if not rows:return []
        heading="Hourly price for the whole instance, see GPU Count"
    excerpt=(name+" · "+heading+". "+" ; ".join(rows[:5]))
    if not safe(excerpt):return []
    return [dict(title=name+" — "+title,url=url,excerpt=excerpt,verified=True,source_kind="page")]

def relevant(excerpt):
    return bool(MONEY.search(excerpt) and HOUR.search(excerpt) and SKU.search(excerpt))

def anchors(refs):
    """Extract one comparable offer from each tariff sheet. Never infer GPU RAM from CPU RAM."""
    result={}
    for n,r in enumerate(refs,1):
        site=CATALOGS.get(r.get("url"))
        if not site or site in result:continue
        row=r.get("excerpt","").split(" ; ")[0]
        sku=SKU.search(row)
        values=MONEY.findall(row)
        if not (sku and values):continue
        value=values[-1] if "Preemptible" in row and "On-demand" in row else values[0]
        if "GPU Count" in row or re.search(r"\b(?:[2-9]|[1-9]\d+)\s*[x×]",row,re.I):continue  # whole cluster, not a single-card rate
        model=sku[0]
        if re.match(r"\s+(PCIe|SXM)",row[sku.end():]):model+=" "+row[sku.end():].split()[0]
        memory=re.match(r"\s+(\d+ GB)\b",row[sku.end():]) if "VRAM/GPU" in row else None
        result[site]=(model,memory[1] if memory else "",value,n)
    return result

def guide(refs):
    entries=anchors(refs)
    if not entries:return ""
    return ("В сравнительную таблицу включай только эти варианты с сопоставимой стоимостью. Не добавляй в неё узлы из нескольких карт. Цены сохрани со знаком $ перед числом. "
            "Пустая VRAM означает, что в этом тарифе объём не указан. Не дополняй по памяти, пиши «объём не указан». "
            "RAM, vCPU и ёмкость SSD не являются VRAM. Условные примеры с произвольными числами запрещены. "
            "Не используй сравнительные оценки и превосходные степени, в том числе слова дороже, дешевле, выше, ниже, быстрее. "
            "Не обещай доступность или гарантии для on-demand. Указывай конкретные цены в сравнительной таблице, "
            "в абзацах не повторяй числовые ставки и не указывай суммарные диапазоны неоднородных тарифов. "
            "Отсутствие сведений о спотовой ставке в таблице не означает отсутствие услуги. Не заявляй об отсутствии услуг. "
            "Когда требуется пригодность для задач, включай в каждую строку конкретное условие для LLM или рендера, "
            "например проверить размер весов и KV-кэша для LLM или время загрузки сцены для рендера. "
            "Не придумывай биллинг и подписки. В двух правых колонках дай разные прикладные условия выбора и ограничения, избегай повтора «подходит для LLM». "
            "Покажи различия точными данными из тарифов. Для рекомендаций явно называй условие выбора и компромисс. "
            "Пиши цену с точкой, код модели и номер подтверждающего материала на одной строке. "
            +"\n".join(f"{site}: {gpu}, {mem or 'объём не указан'}, {value}/ч [{n}]" for site,(gpu,mem,value,n) in entries.items()))

def tariff_issue(text,refs):
    """A row must use the price *of its own SKU and seller*, not a nearby row."""
    from export_gate127 import tables
    offers=anchors(refs)
    if offers:
        for line in text.splitlines():
            if line.lstrip().startswith("|"):continue
            if re.search(r"(?i)\b(?:гарантиру\w*|гарантированн\w*|guarantees?|guaranteed)\s+(?:доступ\w*|наличи\w*|availability|capacity|access)",line) and not re.search(r"(?i)\b(?:не|not|no)\s+гарант|\b(?:not|no)\s+guarante",line):
                return "Почасовой тариф не гарантирует наличия свободных GPU. Опиши проверку доступности."
            for sentence in re.split(r"(?<=[.!?])\s+",line):
                vals=[x[0].replace(",",".").replace(" ","") for x in MONEY.finditer(sentence)]
                if not vals:continue
                if len(vals)>1 and re.search(r"(?i)\b(?:от|до|from|between|варьиру\w*|диапазон\w*|range)\b|[–—]",sentence):
                    return "Не объединяй в один диапазон ставки разных планов. Сопоставь тарифы в таблице."
                for rate in vals:
                    matches=[r for r in refs if any(x[0].replace(",",".").replace(" ","")==rate for x in MONEY.finditer(r.get("excerpt","")))]
                    if not matches:return "Используй только суммы из тарифов. Модель и ставку укажи в таблице."
                    if all("GPU Count" in r["excerpt"] for r in matches) and not re.search(r"(?i)уз[ел]|инстанс|сервер|node|instance",sentence):
                        return "Не указывай ставку узла в качестве цены карты."
                    if any("Single CPU Price: "+rate in r["excerpt"] for r in matches):
                        return "Не переноси отдельную цену CPU на ускоритель. Удали несопоставимую сумму."

    for table in tables(text):
        for cells in table[2:]:
            row=" ".join(cells)
            if re.search(r"(?i)\b(?:отсутствие|нет|отсутствуют|no)\s+(?:спот\w*|spot|on-demand|подписок)",row):
                return "Не делай вывод об отсутствии услуг по неполной таблице. Укажи только явно описанные возможности или ограничение данных."
            ids={int(i) for i in re.findall(r"\[S?(\d+)\]",row,re.I)}
            rates=[m[0].replace(",",".").replace(" ","") for m in MONEY.finditer(row)]
            gpus={g[0].casefold() for g in SKU.finditer(row)}
            if not rates or not gpus:return "Для каждой строки укажи модель GPU и цену в виде $0.00 по прочитанному тарифу."
            for price in rates:
                def match(r):
                    vendor=CATALOGS.get(r["url"])
                    if vendor:
                        if vendor.lower() not in row.lower():return False
                        # This comparison is per accelerator. Bind the amount to the
                        # single-card, on-demand line instead of any matching SKU.
                        offer=anchors([r]).get(vendor)
                        if not offer:return False
                        model,memory,amount,_=offer
                        if price!=amount.replace(",",".").replace(" ","") or gpus!={model.split()[0].casefold()}:return False
                        ram=re.findall(r"(?i)\b(\d+)\s*(?:GB|ГБ)\b",row)
                        if ram and (not memory or set(ram)!={memory.split()[0]}):return False
                    return any(gpus & {m[0].casefold() for m in SKU.finditer(part)}
                        and price in [m[0].replace(",",".").replace(" ","") for m in MONEY.finditer(part)]
                        for part in r["excerpt"].split(" ; "))
                if not any(match(refs[i-1]) for i in ids if 0<i<=len(refs)):
                    return "Сверь название провайдера, GPU и цену с одной строкой тарифного листа и процитируй именно её."
    return ""

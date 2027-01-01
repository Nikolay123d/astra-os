"""Offline tariff and Exa regression checks. Historical samples, not current price quotes."""
import contextlib
import io
import json
from pathlib import Path
import sys
import threading
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0,str(Path(__file__).resolve().parent/"shared"))
import pricing127 as prices
import research113 as web
import searchproviders125 as exa
import services125

DO="https://docs.digitalocean.com/products/droplets/details/pricing/"
RUN="https://www.runpod.io/pricing"
NEB="https://nebius.com/prices"
CORE="https://www.coreweave.com/pricing"
QUERY="Cloud GPU rental pricing H100"

def table(*rows):
    return "<table>"+"".join("<tr><td>"+r.replace("|","</td><td>")+"</td></tr>" for r in rows)+"</table>"

# Short visible rows from the public pricing pages, preserved independently of out/.
SAMPLES={
    DO:table("NVIDIA H100|$4.41 per hour","NVIDIA H100 (8x)|$35.28 per hour","AMD MI300X|$2.59 per hour"),
    RUN:"H100 PCIe at $2.89/hr on Secure Cloud, billed per second with no commitment.",
    "https://www.runpod.io/product/cloud-gpus":"H100 PCIe instances are available on-demand from $2.89/hr and A100 PCIe from $1.39/hr",
    "https://docs.digitalocean.com/products/paperspace/pricing/":table("GPU Machine|Hourly Price|Subscription Plan","H100|$5.95/hr","A100|$3.09/hr|Growth"),
    "https://lambda.com/instances":table("Plan|VRAM/GPU|vCPUs|RAM|STORAGE|PRICE/GPU/HR*","NVIDIA HGX H100|80 GB|208|1800 GiB|22 TiB SSD|$4.59"),
    NEB:"Item vCPUs RAM, GB Preemptible, GPU-hour * On-demand, GPU-hour NVIDIA HGX H100 16 200 from $0.79 $4.50",
}

def page(url):
    return "<title>GPU Pricing</title><h1>NVIDIA GPU pricing</h1>"+SAMPLES[url]

class Pricing(unittest.TestCase):
    def setUp(self):
        deny=patch("socket.socket.connect",side_effect=AssertionError("network not allowed"))
        self.addCleanup(deny.stop)
        deny.start()
        self.refs=[prices.read(page(u),u,web._safe_content)[0] for u in SAMPLES]

    def test_chapter_end_before_checkpoint(self):
        import editorial120 as ed
        body="## A\nПолный вывод [1], [2].\n\n## B\nОборванная фраза без точки"
        self.assertIn("не закончено",ed.section_end_issue(ed.reader_body(body)))
        self.assertFalse(ed.section_end_issue(ed.reader_body(body+".")))
        self.assertEqual(ed.reader_body("Факт [1], [2]."),"Факт.")

    def test_rates(self):
        anchors=prices.anchors(self.refs)
        self.assertEqual(anchors["DigitalOcean"],("H100","","$4.41",1))
        self.assertEqual(anchors["Lambda"],("H100","80 GB","$4.59",5))
        self.assertEqual(anchors["Nebius"],("H100","","$4.50",6))
        self.assertNotIn("$35.28",prices.guide(self.refs))
        self.assertFalse(prices.anchors(prices.read("<title>Pricing</title>NVIDIA H100 On-Demand Price: $64.56 / Hour 8 GPU Count",CORE,web._safe_content)))
        self.assertEqual(prices.read("<title>Pricing</title><script>NVIDIA GPU H100 $4.41/hr</script>",DO,web._safe_content),[])

    def test_unreliable_prose(self):
        for line in ("Диапазон от $4.41 до $5.95.", "On-demand гарантирует доступ.", "Цена $88.22 в час."):
            self.assertTrue(prices.tariff_issue(line,self.refs))
        self.assertFalse(prices.tariff_issue("On-demand не гарантирует доступ.",self.refs))

    def test_seller_and_price(self):
        head="| Vendor | GPU | Hourly | Ref |\n|---|---|---|---|\n"
        row="| DigitalOcean | H100 | $4.41 | [1] |"
        self.assertFalse(prices.tariff_issue(head+row,self.refs))
        for before,after in [("H100","H100 нет спотовых цен"),("$4.41","$35.28"),("H100","H100 270 GB"),("DigitalOcean","Runpod"),("$4.41","$4.42"),("$4.41","$2.59"),("[1]","[2]"),("H100","MI300X")]:
            with self.subTest(after=after):
                self.assertTrue(prices.tariff_issue(head+row.replace(before,after),self.refs))

    def test_official_first(self):
        seen=[]
        def fake(url,*args):
            seen.append(str(url))
            return (200,page(url),"ok") if url in SAMPLES else (404,"","not_found")
        query=web._DocumentQuery(QUERY,QUERY)
        with patch.object(web,"_http1222",side_effect=fake):
            refs,events=web.cascade1222(query,threading.Event(),minimum=6)
        self.assertTrue(set(seen)<=set(prices.CATALOGS),events)
        self.assertEqual({r["url"] for r in refs},set(SAMPLES))
        self.assertEqual(len(web._domains(refs)),4)
        self.assertTrue(all(r["tier"]=="tier_1_official" and r["verified"] for r in refs))

    def test_exa(self):
        key="offline-credential-127"
        for bad in ["short","sk-"+key,"tvly-"+key,key+"\n"]:
            self.assertFalse(exa.check("exa",bad)[0])
        with self.assertRaises(ValueError):exa.exa_request(key,QUERY+" "+key)
        data=json.dumps({"results":[{"title":"GPU","url":DO},{"url":"http://localhost"},None]}).encode()
        for status,payload,ok in [(200,data,True),(401,key.encode(),False),(429,key.encode(),False),(200,b"{}",False),(200,b'{"results":[]}',False)]:
            conn=MagicMock()
            res=conn.getresponse.return_value.__enter__.return_value
            res.status=status
            res.getheader.side_effect=lambda n,d="":"application/json" if n=="Content-Type" else d
            res.read1.side_effect=[payload,b""]*2
            res.read.return_value=payload
            log=io.StringIO()
            with patch.object(web.http.client,"HTTPSConnection",return_value=conn) as https,patch.object(services125,"search_key",return_value=key),patch.dict(web._BACKOFF1222,{},clear=True),contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
                result=exa.check("exa",key)
                self.assertEqual(result[0],ok)
                self.assertEqual(https.call_args.args[0],"api.exa.ai")
                self.assertEqual(conn.request.call_args.args,("POST","/search"))
                probe=conn.request.call_args.kwargs
                self.assertEqual(json.loads(probe["body"])["numResults"],1)
                url=web._PublicPost(QUERY,"exa",keyed=True)
                rows,events=web._batch1222([("exa",1,url,web._exa_rows)],threading.Event(),5)
                if ok:
                    self.assertEqual(list(map(str,rows)),[DO])
                    req=conn.request.call_args.kwargs
                    self.assertEqual(json.loads(req["body"]),dict(query=QUERY,numResults=6,type="lite"))
                    self.assertTrue(req["headers"].get("x-api-key")==key)
                else:self.assertFalse(rows)
                self.assertFalse(key in str((log.getvalue(),result,events,url,probe["body"])))

if __name__=="__main__":unittest.main()

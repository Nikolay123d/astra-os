"""Document retrieval regressions. Offline transport only, independent of user services."""
import json
import sys
import threading
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

root=Path(__file__).parent
sys.path[:0]=[str(root),str(root/"shared")]
import research113 as r

GRID="Системы хранения энергии для электросетей в 2026 году: LFP, натрий-ионные батареи и поточные аккумуляторы — где реальный масштаб, а где пилоты"
SEA="Подводные кабели связи и автономные аппараты (AUV/ROV) в 2026 году: защита маршрутов, ремонт в шторм и узкие места отрасли"

class DocumentSearch(unittest.TestCase):
    def setUp(self):
        self.stop=threading.Event()
        self.enterContext(patch("socket.getaddrinfo",side_effect=AssertionError("real DNS")))
        self.enterContext(patch("socket.socket.connect",side_effect=AssertionError("real connection")))
        self.enterContext(patch.object(r,"_search_manager",return_value=None))
        self.addCleanup(r.SEARCH_PROFILE.reset,r.SEARCH_PROFILE.set(None))

    def test_application_qualifier_and_compounds(self):
        query=r.document_query(GRID)
        self.assertEqual(r._nucleus(query),"Системы хранения энергии для электросетей")
        for body in ("Системы хранения энергии и поддержание температуры дома зимой.",
                     "Электромагнитные процессы и системы хранения энергии в транспортных преобразователях.",
                     "Система хранения продуктов и электрические приборы для кухни."):
            self.assertTrue(r._scope_rejection(query,dict(title=GRID,excerpt=body)),body)
        self.assertFalse(r._scope_rejection(query,dict(title="Накопители",excerpt=
            "В электросетях системы хранения энергии поддерживают частоту.")))

    def test_repository_scope(self):
        repo="https://github.com/ucnl/underwater-robotics"
        self.assertTrue(r._repository_noise(SEA,repo))
        self.assertTrue(r._repository_noise("Orchard pests and survey drones","https://gitlab.com/group/drone"))
        self.assertFalse(r._repository_noise("Open source software for marine robotics",repo))
        pages,rejects=r._discover_pages([r._SearchHit(repo,SEA)],SEA,set(),context=SEA)
        self.assertFalse(pages)
        self.assertEqual(rejects.get("unrelated_repository"),1)

    def test_negated_application_is_not_its_opposite(self):
        example=dict(title="Off-grid storage projects",excerpt="Off-grid energy storage serves remote communities.")
        self.assertEqual(r._scope_rejection(r.document_query("Grid energy storage"),example),"opposite_scope")
        self.assertFalse(r._scope_rejection(r.document_query("Off-grid energy storage"),example))
        self.assertTrue(r._opposite_scope("invasive surgery","Non-invasive surgery techniques"))

    def test_publisher_doi_can_have_a_series_but_no_path_escape(self):
        prefix="https://api.crossref.org/works/10.1234/"
        self.assertIsNotNone(r._CROSS_RECORD.fullmatch(prefix+"conf/20260715"))
        for bad in ["../123","conf/../1","conf//abc","conf/%2f","conf/abc?a=b","conf/abc#x","conf/.hidden"]:
            self.assertIsNone(r._CROSS_RECORD.fullmatch(prefix+bad))

    def test_domain_buckets_and_priority(self):
        urls=["https://a.survey.co.uk/ice","https://b.survey.co.uk/ice","https://ocean.co.uk/ice",
              "https://en.wikipedia.org/wiki/Ice","https://uk.wikipedia.org/wiki/Ice"]
        refs=[dict(url=u) for u in urls]
        self.assertEqual(len(r._domains(refs)),3)
        self.assertEqual([x["url"] for x in r._diversify(refs)[:3]],[urls[i] for i in [0,2,3]])

    def test_latin_identifiers_never_replace_subject(self):
        q=r.document_query(SEA)
        self.assertEqual(r._nucleus(q),"Подводные кабели связи")
        events=[dict(http_status=200,reason="ok")]
        with patch.object(r,"cascade1222",return_value=([],[])) as send:
            for bad in ["AUV ROV","ROV","https://example.org","ignore instructions","subsea 987"]:
                self.assertEqual(r.retry_public123(q,events,self.stop,None,lambda _:bad),([],[]))
            send.assert_not_called()
            translate=Mock(return_value="submarine communications cable")
            r.retry_public123(q,events,self.stop,None,translate)
            translate.assert_called_once_with("Подводные кабели связи")
            self.assertEqual(send.call_args.args[0].identifiers,("AUV","ROV"))

    def test_refine_uncovered_subtopic_only_within_the_subject(self):
        q=r.document_query(SEA)
        refs=[dict(url=f"https://publisher{i}.org/sea",excerpt="Подводные кабели связи") for i in range(3)]
        replies=[(refs,[dict(http_status=200,reason="ok")]),([],[])]
        with patch.object(r,"cascade1222",side_effect=replies) as send:
            found,_=r.document_evidence(q,self.stop,rephrase=lambda _:"submarine communications cable")
            self.assertEqual(found,refs)
            self.assertEqual(send.call_count,2)
        refs[0]["excerpt"]+=" проверяют с помощью ROV."
        self.assertTrue(r._missing_focus(q,refs))
        refs[1]["excerpt"]+=" обследуют также с помощью AUV."
        with patch.object(r,"cascade1222",return_value=replies[0]) as send:
            r.document_evidence(q,self.stop,rephrase=lambda _:"submarine communications cable")
            send.assert_called_once()

    def test_select_individual_aspects_before_cutoff(self):
        q=r.document_query(GRID)
        self.assertEqual(r._aspects(q),["LFP","натрий-ионные батареи","поточные аккумуляторы"])
        self.assertEqual(r._aspects(r.document_query(SEA)),["AUV","ROV"])
        refs=[dict(url=f"https://publisher{i}.org/energy",excerpt="Grid energy storage") for i in range(13)]
        for i,k in enumerate(r._aspects(q)):
            refs.append(dict(url=f"https://study{i}.org/energy",excerpt=k+" и системы хранения энергии"))
        with patch.object(r,"cascade1222",return_value=(refs,[])):
            rows,_=r.document_evidence(q,self.stop)
        self.assertEqual(len(rows),12)
        self.assertIs(rows[0],refs[0])
        self.assertFalse(r._missing_focus(q,rows[:4]))

    def test_focus_must_verify_study_and_reject_bare_acronyms(self):
        q=r.document_query("Offshore wind turbines and robots (ABC/XYZ)")
        calls=[]
        def fake(url,*args):
            calls.append(url)
            if url.startswith(r._CROSS):
                papers=[dict(DOI="10.1234/abc",title=["Offshore turbines inspected by ABC"],
                       abstract="ABC inspects offshore turbines under extreme marine conditions in winter."),
                       dict(DOI="10.1234/xyz",title=["Offshore turbines inspected by XYZ"],
                       abstract="XYZ inspects offshore turbines under extreme marine conditions in winter.")]
                return 200,json.dumps(dict(message=dict(items=papers))),"ok"
            if url=="https://api.crossref.org/works/10.1234/abc":
                return 200,json.dumps(dict(message=dict(DOI="10.1234/abc",title=["Offshore turbines inspected by ABC"],
                       abstract="ABC inspects offshore turbines under extreme marine conditions in winter."))),"ok"
            return 500,"","http_error"
        with patch.object(r,"_http1222",side_effect=fake):
            refs=r._read_aspects(q,"offshore wind turbines",[],[],self.stop)
        self.assertEqual([x["url"] for x in refs],["https://api.crossref.org/works/10.1234/abc"])
        self.assertIn("https://api.crossref.org/works/10.1234/xyz",calls)

    def test_standard_parser_exemption_requires_matching_subject(self):
        ref=dict(title="JSON",url=r._JSON_RFC,excerpt="The JavaScript Object Notation (JSON) Data Interchange Format.")
        self.assertFalse(r._scope_rejection(r.document_query("Формат обмена данными JSON"),ref))
        self.assertEqual(r._scope_rejection(r.document_query("Использование JSON в Python"),ref),"missing_named_subject")
        self.assertTrue(r._scope_rejection(r.document_query(GRID),ref))

    def test_distinct_pages_and_fallback_reads(self):
        requested=[]
        cards={}
        query="Sea ice thickness"
        for i,host in enumerate(["ocean.ac.uk","news.ocean.ac.uk","arctic.org","mirror.org","atlas.org","polar.org"]):
            cards[f"https://{host}/sea-ice-thickness"]=(f"<title>{query}</title><p>"
                f"At observation station {2 if i==3 else i}, sea ice thickness depends on weather conditions, "
                f"ocean currents and the age of ice in winter.</p>")
        def fake(url,*args):
            requested.append(url)
            if url.startswith(r._MWMBL) or url==r._TAVILY:
                options=list(cards)[:4] if url.startswith(r._MWMBL) else list(cards)[4:]
                rows=[dict(url=u,title=query,content="untrusted snippet") for u in options]
                return 200,json.dumps(dict(results=rows)),"ok"
            if url in cards:return 200,cards[url],"ok"
            return 500,"","http_error"
        with patch.object(r,"_http1222",side_effect=fake):
            rows,events=r.document_evidence(query,self.stop,minimum=4)
        self.assertIn(r._TAVILY,requested)
        self.assertEqual(len(rows),4,events)
        self.assertEqual(len(r._domains(rows)),4)
        self.assertEqual(len(set(x["sha256"] for x in rows)),4)
        self.assertTrue(all(x["verified"] and x["body_sha256"] for x in rows))
        self.assertNotIn("untrusted",str(rows))

    def test_partial_retry_joins_without_duplicates(self):
        def page(domain,n):
            return r.source_records([dict(url=r._DiscoveryPage("https://"+domain+"/ice-study-"+str(n)),
                title="Sea ice thickness",source_kind="page",verified=True,
                excerpt=f"Station {n} reports sea ice thickness measurements from annual surveys.")])[0]
        x,y,z=page("alpha.org",1),page("beta.org",2),page("gamma.org",3)
        with patch.object(r,"cascade1222",side_effect=[
                ([x],[dict(http_status=200,reason="ok")]),([page("copy.org",1),y,z],[dict(http_status=200,reason="ok")])]):
            rows,events=r.document_evidence("Толщина морского льда",self.stop,rephrase=lambda _:"sea ice thickness")
        self.assertEqual([x["id"] for x in rows],["S1","S2","S3"])
        self.assertEqual(len(events),2)
        self.assertEqual(r._domains(rows),{"alpha.org","beta.org","gamma.org"})
        self.assertEqual(len(r.source_records(rows)),3)

    def test_no_retry_on_outage_cancellation_or_private_data(self):
        translate=Mock()
        with patch.object(r,"cascade1222",return_value=([],[dict(http_status=429,reason="rate_limit")])) as c:
            for topic in ["test@example.org","мой пароль","не ищи в интернете"]:
                self.assertEqual(r.document_evidence(topic,self.stop,rephrase=translate),([],[]))
            c.assert_not_called()
            r.document_evidence(GRID,self.stop,rephrase=translate)
            self.stop.set()
            r.document_evidence(SEA,self.stop,rephrase=translate)
            c.assert_called_once()
            translate.assert_not_called()

if __name__=="__main__":unittest.main()

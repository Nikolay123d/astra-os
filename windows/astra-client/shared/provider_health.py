"""Read-only public synthetic checks. A tool request is validated, never executed."""
import json, threading, time, queue
from urllib.request import build_opener, ProxyHandler, Request
from urllib.error import HTTPError
from http.client import HTTPException

def bounded(fn,timeout):
    q=queue.Queue(1)
    def run():
        try:q.put(fn())
        except Exception:q.put(dict(state="ERROR"))
    threading.Thread(target=run,daemon=True).start()
    try:return q.get(timeout=timeout)
    except queue.Empty:return dict(state="TIMEOUT")

def probe(name,key,tools=False,timeout=8):
    import expert_api as api
    _,url,model,_=api.PROVIDERS[name]
    if not api.valid(name,key):return dict(state="DISABLED")
    started=time.monotonic()
    elapsed=lambda:round(time.monotonic()-started,3)
    def exchange():
        result={"http":None,"ttft":None,"state":"ERROR"}
        body=dict(model=model,stream=not tools,messages=[dict(role="user",content="Call check_value with integer 17." if tools else "Ответь одним словом: готово.")],max_tokens=260)
        if name=="groq":
            body.update(reasoning_effort="low",max_completion_tokens=body.pop("max_tokens"))
        if name=="nvidia":body["chat_template_kwargs"]={"enable_thinking":False}
        if name=="openrouter":body["provider"]=api.free_options(model)
        if tools:
            body["tools"]=[dict(type="function",function=dict(name="check_value",description="Test only",
                parameters=dict(type="object",properties={"value":dict(type="integer")},required=["value"],additionalProperties=False)))]
            body["tool_choice"]="required"
        request=Request(url,json.dumps(body).encode(),{"Authorization":"Bearer "+key,"Content-Type":"application/json",
            "User-Agent":"AstraDesktop/7.17 (Windows; personal assistant)"})
        try:
            with build_opener(ProxyHandler({}),api.NoRedirect(),api.ExpertHTTPS()).open(request,timeout=timeout) as response:
                result["http"]=response.status
                api.record_quota(result,response.headers)
                if tools:
                    calls=json.loads(response.read(65536))["choices"][0]["message"].get("tool_calls",[])
                    ok=len(calls)==1 and calls[0].get("type")=="function" and bool(calls[0].get("id")) and calls[0]["function"]["name"]=="check_value" and json.loads(calls[0]["function"]["arguments"])=={"value":17}
                    result["state"]="OK" if ok else "BAD_TOOL"
                else:
                    content=""
                    for _ in range(512):
                        line=response.readline(16384)
                        if not line or line.strip()==b"data: [DONE]":break
                        if not line.startswith(b"data:"):continue
                        choices=json.loads(line[5:]).get("choices",[])
                        piece=(choices[0].get("delta",{}).get("content") if choices else "") or ""
                        if piece.strip() and result["ttft"] is None:result["ttft"]=elapsed()
                        content+=piece
                    result["state"]="OK" if "готово" in content.casefold() else "EMPTY"
        except HTTPError as exc:
            api.record_quota(result,exc.headers)
            result.update(http=exc.code,state="NO_ACCESS" if exc.code in (401,402,403,404) else "COOLDOWN")
            exc.close()
        except TimeoutError:result["state"]="TIMEOUT"
        except (ValueError,TypeError,KeyError,AttributeError,IndexError,OSError,HTTPException):pass
        return result
    result=bounded(exchange,timeout)
    result.update(seconds=elapsed(),mode="tool" if tools else "stream")
    return result

def check(name,key):
    first=probe(name,key)
    report={"stream":first,"state":first["state"]}
    if name=="groq" and first["state"]=="OK":
        test=probe(name,key,True,4)
        report.update(tool=test,state=test["state"])
    return report

if __name__=="__main__":
    from pathlib import Path
    import expert_api,memory_profile
    root=Path(__file__).parent.resolve()
    st=expert_api.Store(memory_profile.connect(root,root/"chat.sqlite3"))
    keys=st.load()
    for k in ("groq","gemini","nvidia","openrouter"):
        print(k,json.dumps(check(k,keys[k]) if k in keys and k in expert_api.PROVIDERS else {"state":"DISABLED"}),flush=True)

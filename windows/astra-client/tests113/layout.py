"""RC3 layout checks only. One headless Edge page, local resources, no audio or WebGL.
Run python -B -X utf8 tests113/layout.py [--staged]. No build or real profile required.
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

C=Path(__file__).resolve().parents[1]
OUT=C/"out/win113"
BASE="http://127.0.0.1:17813/"
SIZES=((1280,720),(1366,768),(1536,960),(1920,1080),(2560,1440))
SCALES=(1,1.25,1.5)

# No server socket, credentials, microphone, system shell or active model. The real
# frontend builds all pages. Synthetic data only substitutes for the native pipe.
BRIDGE=r"""
(()=>{
 const events=new EventTarget();
 const providers={groq:["Groq","GPT-OSS"],gemini:["Gemini","Gemini"],nvidia:["NVIDIA","Qwen"],openrouter:["OpenRouter","Gemma"]};
 const data={speech:{speaker:"kseniya",enabled:false,installed:true,rate:1.16},order:Object.keys(providers),
    providers,states:Object.fromEntries(Object.keys(providers).map(k=>[k,"Не задан"])),progress:{state:"idle"},
    modules:{vision:true,tools:true,chess_lib:true},sessions:[],mode:"commands",wake:{auto:false,device:"default",threshold:0},entered:true};
 const bad=window.layoutBlocked=[];
 events.postMessage=raw=>{
    if(!raw.startsWith("rpc "))return;
    const q=JSON.parse(raw.slice(4));
    let r={};
    switch(q.op){
      case "init":case "commands":r=data;break;
      case "memory":r={enabled:true,items:[{id:"a",text:"Люблю прогулки в хорошую погоду",kind:"Общение"}],name:"Астра"};break;
      case "planner":r={items:[],today:new Date().toLocaleDateString("sv-SE")};break;
      case "reminders-due":r={items:[]};break;
      case "listen":if(q.mode==="configure"&&!q.auto){r={wake:{device:"default",threshold:0,configured:true,auto:false}};break}
         if(q.mode!=="devices")bad.push("listen:"+q.mode);
         r={devices:[{id:"default",label:"Устройство Windows по умолчанию"}]};break;
      case "models":r={models:[{name:"Qwen3 1.7B Q8_0",compatible:true,kind:"GGUF",status:"Доступна",size:1830000000}],ram:8*2**30,qwen:true};break;
      default: bad.push(q.op);r={error:"Unavailable in layout QA"};
    }
    queueMicrotask(()=>events.dispatchEvent(new MessageEvent("message",{data:"reply "+JSON.stringify({...r,i:q.i})})));
 };
 window.chrome=window.chrome||{};
 Object.defineProperty(window.chrome,"webview",{value:events,configurable:true});
})()
"""

SUITE=r"""
async detached=>{
 const results={};
 const flush=()=>new Promise(r=>setTimeout(r,0));
 const at=id=>document.getElementById(id);
 const click=id=>{if(!at(id)||at(id).disabled)throw Error('Missing button '+id);at(id).click()};
 const identify=e=>e.id?'#'+e.id:(e.closest('[id]')?.id||'body')+'/'+(e.title||e.getAttribute('aria-label')||e.textContent.trim().slice(0,25)||e.tagName);
 const style=getComputedStyle;
 const rect=e=>e.getBoundingClientRect();
 const visible=e=>e&&e.getClientRects().length&&rect(e).width>0&&rect(e).height>0&&style(e).visibility==='visible';
 const sample=async(name,scope,required=[])=>{
   await flush();
   if(!visible(scope))throw Error('Invisible screen '+name);
   const area={errors:[],warnings:[],scroll:[],decorative:[],controls:0},seen=new Set();
   function record(kind,x){
     const key=kind+' '+x;
     if(!seen.has(key)){area[kind].push(x);seen.add(key)}
   }
   for(const id of required){
     if(!visible(at(id)))record('errors','#'+id+' not visible');
     if(document.querySelectorAll('#'+id).length>1)record('errors','#'+id+' duplicate id');
   }
   if(document.documentElement.scrollWidth>innerWidth+2)record("errors","page width "+document.documentElement.scrollWidth);
   const selector='button,input:not([type=hidden]),textarea,select';
   const controls=[...scope.querySelectorAll(selector)].filter(visible);
   area.controls=controls.length;
   if(!area.controls)record('errors','no controls');
   const prev=[];
   for(const e of controls){
     const b=rect(e),key=identify(e);
     if(!b.width||!b.height)continue;
     const clips=[],painted={left:b.left,right:b.right,top:b.top,bottom:b.bottom};
     const test=(axis,lo,hi,why,scrollable)=>{
       const a=axis==='x'?b.left:b.top,z=axis==='x'?b.right:b.bottom;
       if(a<lo-2||z>hi+2){
         const pixels=Math.ceil(Math.max(lo-a,z-hi));
         clips.push({axis,why,pixels,scrollable});
       }
     };
     const scrollAxes=new Set();
     for(let p=e.parentElement;p&&p!==document.body;p=p.parentElement){
       const s=style(p),r=rect(p);
       for(const axis of ['x','y']){
         const x=axis==='x',overflow=x?s.overflowX:s.overflowY;
         if(overflow==='visible')continue;
         if(x){painted.left=Math.max(painted.left,r.left);painted.right=Math.min(painted.right,r.right)}
         else{painted.top=Math.max(painted.top,r.top);painted.bottom=Math.min(painted.bottom,r.bottom)}
         const scrollable=['auto','scroll'].includes(overflow)&&(x?p.scrollWidth>p.clientWidth:p.scrollHeight>p.clientHeight);
         if(scrollable)scrollAxes.add(axis);
         if(scrollAxes.has(axis)&&!scrollable)continue;
         test(axis,x?r.left:r.top,x?r.right:r.bottom,identify(p),scrollable);
       }
     }
     if(!scrollAxes.has('x'))test('x',0,innerWidth,'viewport',false);
     if(!scrollAxes.has('y'))test('y',0,innerHeight,'viewport',false);
     if(clips.length){
       for(const c of clips)record(c.scrollable?(c.axis==='x'?'warnings':'scroll'):'errors',
           key+' '+c.axis+' '+c.pixels+'px '+(c.scrollable?'scroll ':'clipped by ')+c.why);
     }else if(!e.disabled&&style(e).pointerEvents!=='none'){
       const hits=[.5,.25,.75].map(t=>document.elementFromPoint(b.x+b.width*t,b.y+b.height/2));
       if(!hits.some(hit=>hit&&(e.contains(hit)||hit.closest('label')?.control===e))){
         record('errors',key+' covered by '+(hits[0]?identify(hits[0]):'viewport'));
       }
     }
     if(e.tagName==='BUTTON'&&(e.scrollWidth>e.clientWidth+3||e.scrollHeight>e.clientHeight+3)){
       const labels=[...e.childNodes].filter(n=>n.nodeType===3&&n.textContent.trim());
       const decorative=e.querySelector('.toolArt')&&labels.length&&labels.every(n=>{
         const r=document.createRange();r.selectNodeContents(n);const box=r.getBoundingClientRect();
         return box.left>=b.left-1&&box.right<=b.right+1&&box.top>=b.top-1&&box.bottom<=b.bottom+1;
       });
       record(decorative?'decorative':'warnings',key+' inner overflow '+Math.max(0,e.scrollWidth-e.clientWidth)+'x'+Math.max(0,e.scrollHeight-e.clientHeight));
     }
     for(const [f,a] of prev){
       if(e.contains(f)||f.contains(e))continue;
       const dx=Math.min(painted.right,a.right)-Math.max(painted.left,a.left),dy=Math.min(painted.bottom,a.bottom)-Math.max(painted.top,a.top);
       if(dx>3&&dy>3)record('warnings',identify(f)+' overlaps '+key+' '+Math.round(dx)+'x'+Math.round(dy));
     }
     prev.push([e,painted]);
   }
   if(!detached&&scope===at('chat')){
      const frame=at('avatar'),box=rect(frame);
      if(!visible(frame)||box.left<0||box.right>innerWidth+1||box.bottom>innerHeight+1||box.top<0)
        record('errors','3D container missing or outside viewport');
      const pane=rect(at('pane112'));
      if(box.left<pane.right-3&&box.bottom>pane.top)record("warnings","3D container intersects center pane");
   }
   area.status=area.errors.length?'FAIL':area.warnings.length?'REVIEW':'PASS';
   results[name]=area;
 };
 if(detached){
    await sample('detached',document.body,['browserView','browserTabs']);
    return results;
 }
 const dialog=at('tour112'),panel=at('tourCard112'),chat=at('chat');
 if(!dialog.open)AstraTour.offer(true);
 const slide=async(i,ids)=>{
    if(!dialog.open||dialog.dataset.slide!==String(i))throw Error('Expected slide '+i);
    await sample('welcome'+i,dialog,['skipTop','skipGuide',...ids]);
 };
 await slide(1,['name113','startGuide']);
 click('startGuide');await slide(2,['local113','cloud113','installed113','later113','internet113']);
 click('later113');await slide(3,['device113','testMic113','trialSpeech113','auto113','startGuide']);
 click('startGuide');await flush();await slide(4,['startGuide']);
 click('startGuide');
 for(let i=1;i<=5;i++){
   if(panel.dataset.step!==String(i))throw Error('Expected lesson '+i);
   await sample('tour'+i,panel,['tourNext','tourSkip','tourPrev','tourStop',...(i===2?['tourMic113']:[])]);
   click('tourNext');
 }
 for(const [name,id,ids] of [
   ['chat','talk112',['draft','submit','mic','modelChoice112','quick112']],
   ['browser','web',['browserTabs','browserHome']],
   ['planner','plan112',['plDates','plNew']],
   ['memory','memory',['records112','add112']],
   ['models','models',['gguf112','inCloud112']],
   ['cloud','inCloud112',['connect112']],
   ['tools','more112',['toolGrid']],
   ['settings','prefs112',['device112','test112','wake112','appearance113']],
   ['access','permission112',['allowInternet113','access']],
   ['persona','persona112',['editBio112']]]){
   click(id);
   await sample(name,chat,['scene112','patrol','voice','prefs112',...ids]);
 }
 click('appearance113');await sample('appearance',at('design113'),['look-theme','look-wall']);at('design113').close();
 click('talk112');
 return results;
}
"""

def run(staged=False):
    stage=OUT/"release"/"web"
    roots=[stage] if staged else [C/"web",stage]
    info={"scope":"HTML/CSS layout only. Isolated native bridge. Empty 3D iframe, no device or model.",
          "source":"release" if staged else "web (missing shared assets from release)",
          "assets":{},"blocked":[],"errors":[],"rows":[]}
    def route(r):
        url=r.request.url
        if not url.startswith(BASE):
            info["blocked"].append("off-origin request")
            r.abort()
            return
        name=urlsplit(url).path[1:]
        if name=="astra_gideon_3d_overlay.html":
            r.fulfill(content_type="text/html",body="<!doctype html><title>QA frame bounds</title><style>html,body{background:transparent;color-scheme:dark}</style>")
            return
        if name=="favicon.ico":
            r.fulfill(status=204,body="")
            return
        if not name or Path(name).name!=name or Path(name).suffix.lower() not in {".js",".css",".html",".png",".jpg",".woff2",".svg"}:
            info["blocked"].append("non-layout asset")
            r.abort()
            return
        for root in roots:
            p=root/name
            if p.is_file():
                if name not in info["assets"]:
                    info["assets"][name]={"source":"stage" if root==stage else "web",
                                           "sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
                r.fulfill(path=p)
                return
        info["errors"].append("missing "+name)
        r.fulfill(status=404,body="")
    def save():
        OUT.mkdir(exist_ok=True,parents=True)
        (OUT/"layout.json").write_text(json.dumps(info,ensure_ascii=False,indent=2),"utf8")

    info["status"]="INCOMPLETE"
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(channel="msedge",headless=True,args=[
                "--disable-gpu","--disable-background-networking","--disable-sync","--mute-audio",
                "--disable-extensions","--disk-cache-size=1","--renderer-process-limit=1"])
            info["browser"]=b.version
            try:
                context=b.new_context(viewport={"width":1536,"height":960},service_workers="block",
                                      permissions=[],accept_downloads=False,reduced_motion="reduce")
                context.route("**/*",route)
                context.add_init_script(script=BRIDGE)
                page=context.new_page()
                page.set_default_timeout(30000)
                page.on("pageerror",lambda e:info["errors"].append(str(e).splitlines()[0][:230]))
                cdp=context.new_cdp_session(page)
                for detached in (False,True):
                    page.goto(BASE+("browser113.html" if detached else "index.html"))
                    page.wait_for_function("() => !!window.Browser112 && !!document.getElementById('browserTabs')" if detached else
                                           "() => window.AstraTour && window.Shell112 && document.getElementById('tour112')?.open")
                    cases=[(w,h,s) for w,h in SIZES for s in SCALES]
                    cases.sort(key=lambda t:t!=(1536,960,1))
                    for i,(w,h,scale) in enumerate(cases):
                        width,height=round(w/scale),round(h/scale)
                        cdp.send("Emulation.setDeviceMetricsOverride",dict(width=width,height=height,
                                 screenWidth=width,screenHeight=height,deviceScaleFactor=scale,mobile=False))
                        page.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true))))")
                        actual=page.evaluate("()=>[innerWidth,innerHeight,devicePixelRatio]")
                        assert actual==[width,height,scale],(actual,width,height,scale)
                        if not detached:
                            info["rows"].append({"physical":[w,h],"scale":scale,"css":[width,height],"views":{}})
                        row=info["rows"][i]
                        row["views"].update(page.evaluate(SUITE,detached))
                        if not detached and (w,h,scale)==(1536,960,1):
                            page.wait_for_timeout(900)
                            snap=base64.b64decode(cdp.send("Page.captureScreenshot",{"format":"png","fromSurface":True})["data"])
                            assert (int.from_bytes(snap[16:20]),int.from_bytes(snap[20:24]))==(1536,960)
                            (OUT/"layout-home-1536.png").write_bytes(snap)
                            row["rects"]=page.evaluate("""()=>Object.fromEntries(['#nav112','#chat','#pane112','#send','#draft','#empty','#quick112','#avatar','#patrol','aside','#actorHead','#voiceRow'].map(id=>{
                                const b=document.querySelector(id)?.getBoundingClientRect();
                                return [id,b?[b.x,b.y,b.width,b.height].map(Math.round):null];
                            }))""")
                        status={v["status"] for v in row["views"].values()}
                        row["status"]="FAIL" if "FAIL" in status else "REVIEW" if "REVIEW" in status else "PASS"
                        if not detached:save()
                        print(w,h,scale,"browser" if detached else "shell",row["status"],flush=True)
                    info["blocked"].extend(page.evaluate("()=>window.layoutBlocked"))
            finally:
                b.close()
        if info["errors"] or info["blocked"] or any(row["status"]=="FAIL" for row in info["rows"]):
            info["status"]="FAIL"
        elif any(row["status"]=="REVIEW" for row in info["rows"]):
            info["status"]="REVIEW"
        else:
            info["status"]="PASS"
    except Exception as error:
        info["errors"].append(type(error).__name__+": "+str(error).splitlines()[0][:240])
        raise
    finally:
        save()
    if info["status"]=="FAIL":
        raise SystemExit("Layout failures in out/win113/layout.json")

if __name__=="__main__":
    options=argparse.ArgumentParser()
    options.add_argument("--staged",action="store_true",help="Only use the assembled web assets")
    run(**vars(options.parse_args()))


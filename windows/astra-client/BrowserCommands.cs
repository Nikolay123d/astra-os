// Trusted chat requests only. Page contents never supply a command or a script.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

internal sealed partial class ChatWindow {
    int browserGeneration;
    bool browserRunning;
    WebView2 media111;
    string dom111;
    void RevokeBrowsers(){
        browserGeneration++;
        if(child113!=null)child113.browserGeneration++;
        if(service!=null&&!service.HasExited)service.StandardInput.WriteLine("{\"op\":\"browser111-revoke\",\"i\":-3}");
    }

    sealed class BrowserError : Exception {
        public string State;
        public BrowserError(string message,string state="FAILED"):base(message){State=state;}
    }
    void Guard111(int epoch){
        if(!entered||!full||userControl||epoch!=browserGeneration||IsDisposed||
            parent113!=null&&(!Visible||!parent113.entered||!parent113.full||parent113.userControl))
            throw userControl||parent113!=null&&parent113.userControl
                ?new BrowserError("Управление у тебя. Заверши ручной вход или проверку и верни управление Астре.","PERMISSION_REQUIRED")
                :new BrowserError("Управление остановлено.","CANCELLED");
    }
    async void Browser111(Dictionary<string,object> req){
        object id=req["i"];
        var channel=parent113??this;
        if(browserRunning){channel.Notify("reply",wire.Serialize(new{i=id,state="FAILED",message="Дождись завершения первого действия."}));return;}
        browserRunning=true;
        string state="VERIFIED",message="";
        int epoch=browserGeneration;
        try{
            Guard111(epoch);
            message=await Execute111(Convert.ToString(req["action"]),req.ContainsKey("arg")?Convert.ToString(req["arg"]):"",epoch,req.ContainsKey("engine119")&&"bing".Equals(req["engine119"]));
            Guard111(epoch);
        }catch(BrowserError e){state=e.State;message=e.Message;}
        catch(Exception){state="FAILED";message="Не удалось подтвердить действие. Проверь вкладку и повтори команду.";}
        finally{browserRunning=false;}
        // A newly created WebView has no content. Let the trusted local shell
        // render its start page until a real destination is requested.
        if(state=="VERIFIED"&&requested&&page.CoreWebView2!=null&&
           !Allowed(page.CoreWebView2.Source)&&!busy&&!userControl){
            requested=false;page.Visible=false;Notify("start112","1");
        }
        if(parent113!=null&&!IsDisposed)Notify("appstatus",message);
        channel.Notify("reply",wire.Serialize(new{i=id,state=state,message=message,count=tabs.Count}));
    }

    async Task<Dictionary<string,object>> Dev111(CoreWebView2 core,string method,object args,int epoch){
        Guard111(epoch);
        if(page.CoreWebView2!=core||!requested||!page.Visible)throw new BrowserError("Вкладка изменилась.");
        var call=core.CallDevToolsProtocolMethodAsync(method,wire.Serialize(args));
        if(await Task.WhenAny(call,Task.Delay(3000))!=call)throw new BrowserError("Браузер не ответил вовремя.");
        Guard111(epoch);
        if(page.CoreWebView2!=core)throw new BrowserError("Вкладка изменилась.");
        return wire.Deserialize<Dictionary<string,object>>(await call);
    }
    async Task<Dictionary<string,object>> Dom111(CoreWebView2 core,string action,object arg,int epoch){
        if(dom111==null)dom111=File.ReadAllText(Path.Combine(Root,"web","intent_dom.js"));
        var tree=await Dev111(core,"Page.getFrameTree",new object(),epoch);
        var frame=(Dictionary<string,object>)((Dictionary<string,object>)tree["frameTree"])["frame"];
        var isolated=await Dev111(core,"Page.createIsolatedWorld",new{frameId=frame["id"],worldName="AstraAction"},epoch);
        var answer=await Dev111(core,"Runtime.evaluate",new{
            expression=dom111+"("+wire.Serialize(new{action=action,arg=arg})+")",
            contextId=isolated["executionContextId"],returnByValue=true,userGesture=action=="play"||action=="fullscreen"
        },epoch);
        var result=(Dictionary<string,object>)((Dictionary<string,object>)answer["result"])["value"];
        if(result.ContainsKey("requiresLogin")&&true.Equals(result["requiresLogin"]))Handoff();
        if((string)result["state"]!="VERIFIED")throw new BrowserError((string)result["message"],(string)result["state"]);
        return result;
    }

    static readonly Dictionary<string,string> Known116=new Dictionary<string,string>{
        {"Gemini","https://gemini.google.com/"},{"YouTube","https://www.youtube.com/"},
        {"Chess.com","https://www.chess.com/"},{"ChatGPT","https://chatgpt.com/"},{"GitHub","https://github.com/"}
    };
    static bool AtSite116(string address,string target){
        Uri actual;
        if(!Uri.TryCreate(address,UriKind.Absolute,out actual))return false;
        return actual.GetLeftPart(UriPartial.Authority).Equals(new Uri(target).GetLeftPart(UriPartial.Authority),StringComparison.OrdinalIgnoreCase);
    }
    static string TabTitle116(string title){
        return String.Join(" ",(title??"").ToLowerInvariant().Replace('ё','е').Split((char[])null,StringSplitOptions.RemoveEmptyEntries));
    }
    async Task Switch111(string action,string arg,int epoch){
        Guard111(epoch);
        InvalidatePlan();
        if(switching||confirming)throw new BrowserError("Сначала заверши выбор вкладки.");
        switching=true;
        var old=page;
        try{
            int current=tabs.IndexOf(page),index=current;
            if(action=="new"){
                if(tabs.Count>=12)throw new BrowserError("Открыто 12 вкладок. Закрой одну из них.");
                var next=new WebView2{Visible=false,DefaultBackgroundColor=BackColor};
                Controls.Add(next);
                try{await CreatePage(next);Guard111(epoch);}catch{next.Dispose();throw;}
                index=tabs.Count;tabs.Add(next);
            }else if(action=="ordinal"){
                int ordinal;
                if(!int.TryParse(arg,out ordinal)||ordinal<1||ordinal>tabs.Count)
                    throw new BrowserError("Такой вкладки нет. Уточни номер.","NEEDS_CLARIFICATION");
                index=ordinal-1;
            }else if(action=="tab"){
                var name=TabTitle116(arg);
                if(name=="")throw new BrowserError("Уточни название вкладки.","NEEDS_CLARIFICATION");
                var matched=tabs.Where(t=>Known116.ContainsKey(arg)&&AtSite116(t.CoreWebView2.Source,Known116[arg])).ToArray();
                if(matched.Length==0)matched=tabs.Where(t=>TabTitle116(t.CoreWebView2.DocumentTitle)==name).ToArray();
                if(matched.Length==0)matched=tabs.Where(t=>TabTitle116(t.CoreWebView2.DocumentTitle).Contains(name)).ToArray();
                if(matched.Length==0)throw new BrowserError("Не нашла вкладку в окне Астры. Назови сайт или номер вкладки.","NEEDS_CLARIFICATION");
                if(matched.Length!=1)throw new BrowserError("Нашла несколько вкладок. Уточни номер.","NEEDS_CLARIFICATION");
                index=tabs.IndexOf(matched[0]);
            }else if(action=="video"){
                index=tabs.IndexOf(media111);
                if(index<0)throw new BrowserError("Не нашла вкладку с видео.");
            }else{
                if(tabs.Count<2)throw new BrowserError("Это единственная вкладка.");
                if(action=="close"){
                    tabs.Remove(old);navigating.Remove(old);
                    index=Math.Min(current,tabs.Count-1);
                }else index=(current+(action=="next"?1:tabs.Count-1))%tabs.Count;
            }
            old.CoreWebView2.IsMuted=true;
            old.Visible=false;
            requestedFilm=null;
            page=tabs[index];
            if(action=="close")old.Dispose();
            busy=navigating.Contains(page);
            LayoutPage();page.Visible=true;page.BringToFront();
            page.CoreWebView2.IsMuted=false;
            if(LoginSite(page.CoreWebView2.Source))Handoff();
            Guard111(epoch);
            State();
            if(tabs.IndexOf(page)!=index||!page.Visible)throw new BrowserError("Не удалось подтвердить выбор вкладки.");
        }finally{switching=false;}
    }

    async Task<string> Click118(CoreWebView2 core,string action,string arg,int epoch){
        var before=core.Source;
        var point=await Dom111(core,action,arg,epoch);
        object x=point["x"],y=point["y"];
        await Dev111(core,"Input.dispatchMouseEvent",new{type="mouseMoved",x=x,y=y},epoch);
        await Dom111(core,"pointerCheck","",epoch);
        await Dev111(core,"Input.dispatchMouseEvent",new{type="mousePressed",x=x,y=y,button="left",buttons=1,clickCount=1},epoch);
        await Dev111(core,"Input.dispatchMouseEvent",new{type="mouseReleased",x=x,y=y,button="left",buttons=0,clickCount=1},epoch);
        foreach(int delay in new[]{60,120,240,400,600}){
            await Task.Delay(delay);
            Guard111(epoch);
            if(core.Source!=before){
                if(!Allowed(core.Source))break;
                if(busy)continue;
                var info=await Dom111(core,"inspect","",epoch);
                if((bool)info["active"]&&(bool)info["ready"])return "После нажатия открылась другая страница.";
                continue;
            }
            var result=await Dom111(core,"pointerOutcome",delay==600?"last":"",epoch);
            if((bool)result["confirmed"])return (string)result["message"];
        }
        throw new BrowserError("Не удалось подтвердить результат нажатия. Не повторяю.");
    }

    async Task<string> Execute111(string action,string arg,int epoch,bool bing119=false){
        if(arg.Length>240)throw new BrowserError("Сократи запрос.");
        if(WindowState==FormWindowState.Minimized){WindowState=FormWindowState.Normal;Activate();}
        if(loading==null)loading=CreatePage();
        if(await Task.WhenAny(loading,Task.Delay(6000))!=loading)throw new BrowserError("WebView2 ещё запускается.");
        await loading;Guard111(epoch);
        requested=true;LayoutPage();page.Visible=true;page.BringToFront();
        if(!page.Visible||page.CoreWebView2==null)throw new BrowserError("Не получилось показать браузер.");
        State();
        if(action=="open")return "Открыла встроенный браузер.";
        if(action=="new"||action=="next"||action=="prev"||action=="tab"||action=="ordinal"||action=="close"||action=="video"){
            await Switch111(action,arg,epoch);
            return action=="new"?"Открыла новую вкладку.":action=="close"?"Закрыла вкладку.":"Перешла на вкладку.";
        }
        var core=page.CoreWebView2;
        if(LoginSite(core.Source)){Handoff();throw new BrowserError("Вход в аккаунт выполняешь ты.","PERMISSION_REQUIRED");}
        string url=null;
        bool site=action=="site"||action=="siteNew";
        if(site){
            if(!Known116.TryGetValue(arg,out url))throw new BrowserError("Незнакомый сайт.","UNSUPPORTED");
            string origin116=url;
            var matches=tabs.Where(t=>AtSite116(t.CoreWebView2.Source,origin116)).ToArray();
            if(action=="site"&&matches.Length>1)throw new BrowserError("Открыто несколько вкладок сайта. Уточни номер.","NEEDS_CLARIFICATION");
            if(action=="site"&&matches.Length==1){
                await Switch111("ordinal",(tabs.IndexOf(matches[0])+1).ToString(),epoch);
                await Dom111(page.CoreWebView2,"inspect","",epoch);
                if(!AtSite116(page.CoreWebView2.Source,url))throw new BrowserError("Вкладка успела измениться.");
                return "Перешла на вкладку "+arg+".";
            }
        }
        if(action=="search"||action=="searchNew")url=(bing119?"https://www.bing.com/search?q=":"https://www.google.com/search?q=")+Uri.EscapeDataString(arg);
        else if(action=="navigate")url=arg;
        else if(action=="result"||action=="resultNew"||action=="link")url=(string)(await Dom111(core,action,arg,epoch))["link"];
        if(url!=null&&!Allowed(url))throw new BrowserError("Этот адрес не разрешён.");
        if(action=="searchNew"||action=="resultNew"||site){await Switch111("new","",epoch);core=page.CoreWebView2;}
        if(url!=null||action=="back"||action=="forward"||action=="refresh"){
            if((action=="back"&&!core.CanGoBack)||(action=="forward"&&!core.CanGoForward))throw new BrowserError("В этом направлении нет страниц.");
            var finish=new TaskCompletionSource<bool>();
            EventHandler<CoreWebView2NavigationCompletedEventArgs> done=(s,e)=>finish.TrySetResult(e.IsSuccess);
            core.NavigationCompleted+=done;
            try{
                Guard111(epoch);
                if(url!=null)core.Navigate(url);
                else if(action=="refresh")core.Reload();
                else if(action=="back")core.GoBack();
                else core.GoForward();
                if(await Task.WhenAny(finish.Task,Task.Delay(9000))!=finish.Task)throw new BrowserError("Не дождалась загрузки страницы. Проверь соединение.");
                Guard111(epoch);
                if(!finish.Task.Result||page.CoreWebView2!=core||!Allowed(core.Source))throw new BrowserError("Загрузка страницы не подтверждена.");
                if(site||action=="link"){
                    if(!AtSite116(core.Source,url)){Handoff();throw new BrowserError("Сайт перенаправил на другую страницу. Проверь её вручную.","PERMISSION_REQUIRED");}
                }
                // A challenge can be returned with HTTP 200 on an ordinary
                // search URL. Detect that before reporting a verified search.
                await Dom111(core,"inspect","",epoch);
                if(action.StartsWith("search")){
                    var query=new Uri(core.Source).Query;
                    if(!query.TrimStart('?').Split('&').Any(s=>s.StartsWith("q=")&&Uri.UnescapeDataString(s.Substring(2).Replace("+"," "))==arg))
                        throw new BrowserError("Не смогла подтвердить поиск. Проверь адрес страницы.");
                    return "Отправила запрос в поиск.";
                }
                return "Проверила переход на страницу.";
            }finally{core.NavigationCompleted-=done;}
        }
        if(action=="click"||action=="color")return await Click118(core,action,arg,epoch);
        if(action=="fullscreen"||action=="play"){Activate();page.Focus();}
        var result=await Dom111(core,action,arg,epoch);
        if(action=="play"||action=="fullscreen"||action=="exitfull"){
            for(int i=0;i<4;i++){
                await Task.Delay(i==0?380:280);
                try{
                    result=await Dom111(core,action=="play"?"checkplay":action=="fullscreen"?"checkfull":"checkexit",
                                        action=="play"?result["time"]:"",epoch);
                    break;
                }catch(BrowserError e){if(e.State!="FAILED"||i==3)throw;}
            }
            if(action=="fullscreen"&&!insideFull)InsideScreen(true);
            if(action=="exitfull"&&insideFull)InsideScreen(false);
        }
        if(new[]{"play","pause","volume","fullscreen","mute","unmute","louder","softer","exitfull"}.Contains(action))media111=page;
        return (string)result["message"];
    }
}

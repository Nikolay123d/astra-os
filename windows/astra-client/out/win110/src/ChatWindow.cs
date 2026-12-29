using System;
using System.Drawing;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Diagnostics;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

internal sealed partial class ChatWindow : Form
{
    WebView2 chat = new WebView2();
    WebView2 page = new WebView2();
    readonly List<WebView2> tabs = new List<WebView2>();
    readonly HashSet<WebView2> navigating = new HashSet<WebView2>();
    bool switching;
    readonly string origin;
    readonly bool openPage;
    CoreWebView2Environment environment;
    Task loading;
    bool requested, busy;
    double left, top;
    string destination;
    string requestedFilm;
    bool confirming;
    string testProfile=null;
    internal Action<string,string> DeskCommand;

    const string VideoScript=@"(()=> {
        const ids=[];
        for(const link of document.querySelectorAll('a[href]')){
          if(!link.getClientRects().length || link.closest('ytd-ad-slot-renderer,ytd-promoted-video-renderer,[hidden],[aria-hidden=true]')) continue;
          let u;
          try{u=new URL(link.href)}catch{continue}
          if(!['https://www.youtube.com','https://youtube.com','https://m.youtube.com'].includes(u.origin) || u.pathname!='/watch') continue;
          const id=u.searchParams.get('v');
          if(!id || !/^[A-Za-z0-9_-]{11}$/.test(id) || ids.some(row=>row.id===id))continue;
          const card=link.closest('ytd-video-renderer,ytm-video-with-context-renderer,yt-lockup-view-model')||link;
          const duration=(card.innerText||'').match(/\b(?:(\d{1,2}):)?(\d{1,2}):(\d{2})\b/);
          const seconds=duration ? Number(duration[1]||0)*3600+Number(duration[2])*60+Number(duration[3]) : 0;
          ids.push({id,seconds});
          if(ids.length>=24)break;
        }
        return ids;
    })()";

    async Task ReadPlayerWindow(CoreWebView2 web, string kind, string key)
    {
        if (!Regex.IsMatch(key, @"^[0-9]{1,15}$")) return;
        var source = web.Source;
        var response = "";
        try {
            if (!requested || busy || !Allowed(source) || !page.Visible || WindowState == FormWindowState.Minimized) {
                System.Diagnostics.Debug.WriteLine("Capture unavailable: "+requested+" "+busy+" "+page.Visible+" "+WindowState);
                return;
            }
            var uri = new Uri(source);
            if (uri.Host == "accounts.google.com" || uri.Host == "login.live.com" ||
                await web.ExecuteScriptAsync("!!document.querySelector('input[type=password],input[autocomplete=one-time-code]')") != "false")
                return;
            if (kind=="videos") {
                if (uri.Scheme=="https" && uri.IsDefaultPort && uri.UserInfo.Length==0 &&
                    (uri.Host=="www.youtube.com" || uri.Host=="youtube.com" || uri.Host=="m.youtube.com" ||
                     uri.Host=="www.google.com" || uri.Host=="www.google.cz"))
                    response=await web.ExecuteScriptAsync(VideoScript);
            } else if (kind == "snapshot") {
                using (var buffer = new MemoryStream()) {
                    await web.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Jpeg,buffer);
                    if (buffer.Length <= 8000000) response = Convert.ToBase64String(buffer.ToArray());
                }
            } else {
                response = await web.ExecuteScriptAsync(@"(()=>{
                  const labels=new Set();
                  for(const el of document.querySelectorAll('button,a[href],[role=button]')){
                    const r=el.getBoundingClientRect();
                    if (!r.width || !r.height || r.top>innerHeight || r.bottom<0 || el.matches(':disabled,[aria-disabled=true]')) continue;
                    if (!el.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2))) continue;
                    const name=(el.getAttribute('aria-label')||el.innerText||el.title||'').trim().replace(/\s+/g,' ');
                    if (name && name.length<=80 && !/@|https?:|\d{5}/i.test(name)) labels.add(name);
                    if(labels.size===40) break;
                  }
                  return [...labels];
                })()");
            }
        } catch (Exception error) {
            System.Diagnostics.Debug.WriteLine("ReadPlayerWindow "+error.GetType().Name+" "+error.HResult);
            response = "";
        } finally {
            if (!IsDisposed) Notify(kind, key + " " + (requested && !busy && page.CoreWebView2 == web && web.Source == source ? response : ""));
        }
    }

    void ToggleScreen()
    {
        bool full = FormBorderStyle != FormBorderStyle.None;
        WindowState = FormWindowState.Normal;
        FormBorderStyle = full ? FormBorderStyle.None : FormBorderStyle.Sizable;
        WindowState = FormWindowState.Maximized;
        LayoutPage();
        Notify("full", full ? "1" : "0");
    }

    static bool LaunchProgram(string name)
    {
        string exe;
        switch (name) {
            case "calculator": exe = Path.Combine(Environment.SystemDirectory, "calc.exe"); break;
            case "notepad": exe = Path.Combine(Environment.SystemDirectory, "notepad.exe"); break;
            case "explorer": exe = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Windows), "explorer.exe"); break;
            case "paint": exe = Path.Combine(Environment.SystemDirectory, "mspaint.exe"); break;
            default: return false;
        }
        Process.Start(exe);
        return true;
    }

    // The local UI can request one exact, visible label. Never run dictated script or send
    // page text to the model. Recheck the page and the match after local confirmation.
    const string ButtonScript = @"((arg, activate) => {
        const [url,label] = JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(arg), c=>c.charCodeAt(0))));
        if (location.href !== url) return 'changed';
        const norm = s => (s || '').toLowerCase().replace(/ё/g,'е').replace(/\s+/g,' ').trim();
        const found = [...document.querySelectorAll('button,a[href],[role=button],input[type=button],input[type=submit]')].filter(el=>{
            if (el.matches(':disabled,[aria-disabled=true]') || el.closest('[inert]')) return false;
            if (![el.getAttribute('aria-label'),el.tagName==='INPUT'?el.value:el.innerText,el.title]
                 .some(s=>norm(s)===norm(label))) return false;
            const r=el.getBoundingClientRect();
            if (!r.width || !r.height || !el.checkVisibility({opacityProperty:true,visibilityProperty:true})) return false;
            const top=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
            return top && el.contains(top);
        });
        if (found.length!==1) return found.length?'multiple':'missing';
        if (activate) found[0].click();
        return 'match';
    })";

    async Task PressButton(CoreWebView2 web, string label, string hue="")
    {
        string url = web.Source;
        if (confirming || busy || !Allowed(url) || !page.Visible ||
            !Regex.IsMatch(label, @"^[\p{L}\p{N} .,+!?()-]{1,60}$")) return;
        var uri = new Uri(url);
        var data = new System.Web.Script.Serialization.JavaScriptSerializer().Serialize(new[]{url,label});
        var script = ButtonScript + "('" + Convert.ToBase64String(Encoding.UTF8.GetBytes(data)) + "',";
        confirming = true;
        try {
            var result = await web.ExecuteScriptAsync(script + "false)");
            if (IsDisposed || !requested || web.Source != url) return;
            if (result != "\"match\"") {
                if (result=="\"missing\"") Notify("miss",label);
                Notify("error", result == "\"multiple\"" ? "Таких кнопок несколько. Нажмите нужную вручную." :
                    "Не вижу кнопку «" + label + "». Назовите точную надпись на видимой кнопке.");
                return;
            }
            bool navigation = uri.Scheme == "https" && uri.Host == "www.youtube.com" &&
                Regex.IsMatch(label, @"^(главная|поиск|найти|ещё|еще|далее|развернуть|свернуть|описание|субтитры|настройки|следующее видео|подробнее|shorts|home|search|more|next)$");
            if (!navigation && MessageBox.Show(this, "Нажать «" + label + "» на " + uri.Authority + "?",
                "Подтвердите действие в браузере", MessageBoxButtons.YesNo, MessageBoxIcon.Question,
                MessageBoxDefaultButton.Button2) != DialogResult.Yes) return;
            if (IsDisposed || !requested || busy || web != page.CoreWebView2 || web.Source != url) return;
            if(hue!="" && (await PageColor(web,hue)!=label || web!=page.CoreWebView2 || url!=web.Source)){
                Notify("appstatus","Кнопка изменилась. Нажатие отменено.");return;
            }
            if (await web.ExecuteScriptAsync(script + "true)") != "\"match\"" && web.Source == url)
                Notify("error","Страница изменилась. Проверьте кнопку.");
        } finally { confirming = false; }
    }

    // At most one outstanding plan for this window. A tab change, navigation
    // or handoff invalidates it. No provider ever supplies JavaScript or a selector.
    string planId,planUrl,planTitle,planRows,planIntent;
    readonly System.Diagnostics.Stopwatch planAge=new System.Diagnostics.Stopwatch();
    WebView2 planTab;
    static readonly System.Web.Script.Serialization.JavaScriptSerializer PlanJson =
        new System.Web.Script.Serialization.JavaScriptSerializer();
    const string ControlsScript=@"((expected,label)=>{
        if(document.querySelector('input[type=password],input[autocomplete=one-time-code],iframe[src*=captcha],iframe[src*=challenges],.g-recaptcha,#challenge-form'))return false;
        const nodes=[],rows=[];
        for(const e of document.querySelectorAll('button,a[href],[role=button],[role=option]')){
          if(e.disabled||e.closest('form,[inert],[aria-disabled=true],[aria-hidden=true]')||e.hasAttribute('download')) continue;
          const text=(e.getAttribute('aria-label')||e.innerText||'').trim().toLowerCase().replace(/ё/g,'е').replace(/\s+/g,' ');
          if(!/^(?:(?:19|20)\d\d|далее|назад|вперед|еще|показать еще|следующая|предыдущая|следующая страница|предыдущая страница|next|previous|load more|show more|more|next page|previous page|další|předchozí|больше|показать больше|следующая страница результатов)$/.test(text))continue;
          const r=e.getBoundingClientRect();
          if(!r.width||!r.height||!e.checkVisibility({opacityProperty:true,visibilityProperty:true})||!e.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2))) continue;
          nodes.push(e);
          rows.push({role:e.tagName==='A'?'link':e.getAttribute('role')==='option'?'option':'button',text});
          if(rows.length>200)return false;
        }
        if(!expected)return rows;
        if(JSON.stringify(expected)!==JSON.stringify(rows)||rows.filter(r=>r.text===label).length!==1)return false;
        nodes[rows.findIndex(r=>r.text===label)].click();
        return true;
    })";

    async Task BeginPlan(string intent){
        if(userControl||confirming||!requested||!page.Visible||busy||intent.Length>90)return;
        var tab=page;
        var core=tab.CoreWebView2;
        if(core==null||!Allowed(core.Source))return;
        if(LoginSite(core.Source)){Handoff();return;}
        var url=core.Source;
        var id=Guid.NewGuid().ToString("N");
        planId=id;
        await InspectLogin(core);
        if(planId!=id||userControl||page!=tab||core.Source!=url)return;
        var capture=core.ExecuteScriptAsync(ControlsScript+"(null,null)");
        if(await Task.WhenAny(capture,Task.Delay(1600))!=capture){Notify("appstatus","Не дождалась списка кнопок.");return;}
        string rows=await capture;
        if(planId!=id||userControl||page!=tab||core.Source!=url||!requested||busy)return;
        if(!rows.StartsWith("[")){Notify("appstatus","Не могу безопасно выбрать элемент.");return;}
        planRows=rows;planIntent=intent;planTab=tab;planUrl=url;planTitle=core.DocumentTitle;
        planAge.Restart();
        Notify("state-plan",PlanJson.Serialize(new {id,tab=(string)tab.Tag,title=planTitle,url,rows,intent}));
    }

    async Task ApplyPlan(string value){
        var parts=value.Split(new[]{'|'},4);
        if(parts.Length!=4||parts[0]!=planId||planTab!=page||userControl||!requested||busy||confirming||!page.Visible)return;
        var id=planId;var tab=page;var core=tab.CoreWebView2;
        var label=parts[2];var token=parts[1];var rows=planRows;
        if(planAge.ElapsedMilliseconds>=6000||core.Source!=planUrl||core.DocumentTitle!=planTitle){
            planId=null;
            Notify("appstatus","Страница изменилась или снимок устарел. Повтори команду.");
            return;
        }
        bool year=Regex.IsMatch(planIntent,@"^(19|20)\d\d$");
        if(year)label=planIntent;
        if(!Regex.IsMatch(label,@"^[\p{L}\d ]{1,60}$")){
            Notify("appstatus","Не нашла однозначную кнопку. Назови точную надпись.");return;
        }
        bool ok=false;
        confirming=true;
        try {
            if(!year && MessageBox.Show(this,"Нажать «"+label+"» на "+new Uri(planUrl).Host+"?",
                "Подтвердите действие в браузере",MessageBoxButtons.YesNo,MessageBoxIcon.Question,
                MessageBoxDefaultButton.Button2)!=DialogResult.Yes)return;
            if(id!=planId||busy||userControl||tab!=page||!requested||!tab.Visible||planAge.ElapsedMilliseconds>=6000||
                core.Source!=planUrl||core.DocumentTitle!=planTitle)return;
            planId=null;
            var click=core.ExecuteScriptAsync(ControlsScript+"("+rows+","+PlanJson.Serialize(label)+")");
            if(await Task.WhenAny(click,Task.Delay(2500))==click)ok=await click=="true";
            Notify("appstatus",ok?"Нажала "+(year?"фильтр ":"")+label+".":"Не подтвердила нажатие. Проверь страницу.");
        } finally {
            confirming=false;
            if(token.Length==32)Notify("state-result",PlanJson.Serialize(new {tab=(string)tab.Tag,token,success=ok}));
        }
    }

    public ChatWindow(string url, bool browser, string start = "")
    {
        origin = url;
        openPage = browser;
        if (Allowed(start)) destination = start;
        Text = "Astra OS · Запуск";
        Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        BackColor = Color.FromArgb(17,19,25);
        StartPosition = FormStartPosition.CenterScreen;
        MinimumSize = new Size(800, 570);
        Size = new Size(1260, 850);
        WindowState = FormWindowState.Maximized;
        chat.Dock = DockStyle.Fill;
        chat.DefaultBackgroundColor = page.DefaultBackgroundColor = BackColor;
        page.Visible = false;
        Controls.Add(chat);
        Controls.Add(page);
        tabs.Add(page);
        page.BringToFront();
        Shown += Start;
        ClientSizeChanged += delegate { LayoutPage(); };
    }

    // On this computer .72 and .78 fail CreateCoreWebView2ControllerAsync
    // even on a fresh profile. Stop using the fallback on the next runtime update.
    static string RuntimeFolder()
    {
        if (!String.IsNullOrEmpty(Environment.GetEnvironmentVariable("WEBVIEW2_BROWSER_EXECUTABLE_FOLDER")))
            return null;
        var current=CoreWebView2Environment.GetAvailableBrowserVersionString();
        if (current!="159.0.4402.78" && current!="159.0.4402.72")
            return null;
        var folder=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),
                                "Microsoft","EdgeWebView","Application","159.0.4402.55");
        return File.Exists(Path.Combine(folder,"msedgewebview2.exe")) ? folder : null;
    }

    async void Start(object sender, EventArgs e)
    {
        string phase="environment";
        try {
            string data = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                                       "AstraOS", "WebView2");
            environment = await CoreWebView2Environment.CreateAsync(RuntimeFolder(), testProfile ?? data);
            if(testProfile!=null) Console.WriteLine("WebView2 "+environment.BrowserVersionString);
            phase="controller";
            string backup=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),"Microsoft","EdgeWebView","Application","159.0.4402.55");
            bool retry=false;
            try {await chat.EnsureCoreWebView2Async(environment);}
            catch(Exception failure) {
                if(failure.HResult!=unchecked((int)0x8007139F) || RuntimeFolder()!=null || !File.Exists(Path.Combine(backup,"msedgewebview2.exe")))throw;
                retry=true;
            }
            if(retry){
                Controls.Remove(chat);chat.Dispose();
                chat=new WebView2 {Dock=DockStyle.Fill, DefaultBackgroundColor=BackColor};
                Controls.Add(chat);page.BringToFront();
                environment=await CoreWebView2Environment.CreateAsync(backup,testProfile??data);
                await chat.EnsureCoreWebView2Async(environment);
            }
            phase="settings";
            var core = chat.CoreWebView2; Map(core);
            core.Settings.AreHostObjectsAllowed = false;
            core.Settings.IsStatusBarEnabled = false;
            core.NavigationStarting += delegate(object s, CoreWebView2NavigationStartingEventArgs a) {
                if (a.Uri != origin && !a.Uri.StartsWith(origin+"#") &&
                    !a.Uri.StartsWith(origin+"files/")) a.Cancel = true;
            };
            core.NewWindowRequested += delegate(object s, CoreWebView2NewWindowRequestedEventArgs a) {
                a.Handled = true;
                if (Allowed(a.Uri)) Notify("open", a.Uri);
            };
            core.WebMessageReceived += Message;
            core.NavigationCompleted += delegate {
                if (core.Source == origin || core.Source.StartsWith(origin+"#")) {
                    SendCatalog();
                    Notify("desktop-ready","1");
                }
            };
            core.NavigationStarting += delegate { requested = false; page.Visible = false; };
            phase="navigate";
            core.Navigate(origin + (openPage ? "#browser" : ""));
        } catch (Exception ex) {
            if(testProfile!=null) {
                Console.WriteLine(phase+" "+ex);
                Environment.ExitCode=1;
            } else MessageBox.Show("Не удалось открыть окно WebView2 ("+phase+"). " + ex.Message, Text);
            Close();
        }
    }

    static bool Allowed(string value)
    {
        Uri uri;
        return Uri.TryCreate(value, UriKind.Absolute, out uri) &&
            (uri.Scheme == "https" || uri.Scheme == "http") && !uri.IsLoopback &&
            uri.UserInfo.Length == 0;
    }

    void Notify(string kind, string value)
    {
        if (!IsDisposed && chat.CoreWebView2 != null)
            chat.CoreWebView2.PostWebMessageAsString(kind + " " + value);
    }

    void LayoutPage()
    {
        if(insideFull && requested){page.Bounds=ClientRectangle;return;}
        if (!requested || top <= 0 || left < 0 || WindowState == FormWindowState.Minimized) return;
        int x = (int)Math.Round(ClientSize.Width * left);
        int y = (int)Math.Round(ClientSize.Height * top);
        page.Bounds = new Rectangle(x, y, Math.Max(1, ClientSize.Width-x), Math.Max(1, ClientSize.Height-y));
    }

    void State()
    {
        var core = page.CoreWebView2;
        if (core == null) return;
        var titles = tabs.ConvertAll(tab => {
            var engine=tab.CoreWebView2;
            if (engine==null || !Allowed(engine.Source)) return "Новая вкладка";
            return new Uri(engine.Source).Host;
        });
        Notify("tabs",tabs.IndexOf(page)+" "+String.Join(" ",titles));
        Text = !requested ? "Astra OS" : "Astra OS · Браузер" +
            (core.IsDocumentPlayingAudio && !core.IsMuted ? " · Звук" : "");
        Notify("nav", (core.CanGoBack ? "1" : "0") + (core.CanGoForward ? "1" : "0") + (busy ? "1" : "0"));
        if (Allowed(core.Source)) Notify("url", userControl ? new Uri(core.Source).GetLeftPart(UriPartial.Authority) : core.Source);
        Notify("player", requested && !busy && IsFilm(core.Source) ? "ready" : "off");
    }

    static bool IsFilm(string url)
    {
        Uri uri;
        return Uri.TryCreate(url, UriKind.Absolute, out uri) &&
            uri.Scheme == "https" && uri.IsDefaultPort && uri.UserInfo.Length == 0 &&
            (uri.Host == "www.youtube.com" || uri.Host == "youtube.com" || uri.Host == "m.youtube.com") &&
            uri.AbsolutePath == "/watch";
    }

    // Keep playback local to the visible player. No mouse, focus changes or frame capture.
    const string PlayerScript = @"(action => {
        if (!['https://www.youtube.com','https://youtube.com','https://m.youtube.com'].includes(location.origin)
            || location.pathname !== '/watch') return 'missing';
        const v = document.querySelector('#movie_player video') || document.querySelector('video');
        if (!v) return 'missing';
        if (action === 'toggle') action = v.paused ? 'play' : 'pause';
        if (action === 'pause') { v.pause(); return 'paused'; }
        if (action === 'play') { v.play().catch(() => {}); return 'starting'; }
        if (!Number.isFinite(v.duration) || v.duration <= 0) return 'missing';
        v.currentTime = Math.min(v.duration, Math.max(0, v.currentTime + (action === 'forward' ? 10 : -10)));
        return 'seek';
    })";

    async Task ControlPlayer(CoreWebView2 web, string action)
    {
        if (action != "toggle" && action != "play" && action != "pause" &&
            action != "forward" && action != "rewind") return;
        string url = web.Source;
        if (busy || !IsFilm(url) || !page.Visible) return;
        requestedFilm = null;
        string result = await web.ExecuteScriptAsync(PlayerScript + "('" + action + "')");
        if (IsDisposed || !requested || web.Source != url) return;
        if (result == "\"starting\"") {
            bool paused = await web.ExecuteScriptAsync(
                "(document.querySelector('#movie_player video') || document.querySelector('video'))?.paused") != "false";
            if (!IsDisposed && requested && web.Source == url && paused)
                Notify("error", "Воспроизведение не началось. Нажмите ▶ в плеере YouTube.");
        } else if (result != "\"paused\"" && result != "\"seek\"") {
            Notify("error", "Плеер ещё не готов или перемотка недоступна.");
        }
    }

    // Only user-requested YouTube playback. A browser refusal leaves the native play button available.
    const string PlayingScript=@"(id=>{
        if (new URL(location.href).searchParams.get('v')!==id) return 'changed';
        const v=document.querySelector('#movie_player video')||document.querySelector('video');
        if (document.querySelector('.ytp-error-content-wrap,.yt-playability-error-supported-renderers')?.getClientRects().length) return 'error';
        if (!v) return 'loading';
        if (v.paused && !v.ended && !v.error) v.play().catch(()=>{});
        if (document.querySelector('#movie_player.ad-showing')) return 'ad';
        return !v.paused && !v.ended && v.readyState>=2 && v.currentTime>0 ? 'playing' : 'loading';
    })";
    async void StartFilm(string id)
    {
        var web=page.CoreWebView2;
        try {
            for (int i = 0; i < 80; ++i) {
                if (!requested || IsDisposed || requestedFilm != id || web!=page.CoreWebView2) return;
                var location = new Uri(web.Source);
                if (location.Host != "www.youtube.com" || location.AbsolutePath != "/watch" ||
                    !location.Query.StartsWith("?v=" + id)) return;
                var status = await web.ExecuteScriptAsync(PlayingScript+"('"+id+"')");
                if (IsDisposed || !requested || requestedFilm!=id || web!=page.CoreWebView2) return;
                if (status=="\"changed\"") return;
                if (status=="\"playing\"") {requestedFilm=null;Notify("playback",id+" playing");return;}
                if (status=="\"error\"" || (i>=22 && status!="\"ad\"")) break;
                await Task.Delay(400);
            }
        } catch (Exception) {}
        if (!IsDisposed && requested && requestedFilm==id && web==page.CoreWebView2) {
            requestedFilm=null; Notify("playback",id+" failed");
        }
    }

    async Task SelectTab(string value,string directUrl=null)
    {
        InvalidatePlan();
        if (switching || confirming) return;
        switching = true;
        try {
            if (loading == null) loading = CreatePage();
            await loading;
            int current=tabs.IndexOf(page), index=current;
            WebView2 previous=page;
            if (value=="new") {
                if (tabs.Count>=12) { Notify("error","Закройте одну из 12 вкладок.");return; }
                var fresh=new WebView2 { Visible=false, DefaultBackgroundColor=BackColor };
                Controls.Add(fresh);
                try { await CreatePage(fresh); }
                catch { fresh.Dispose(); throw; }
                tabs.Add(fresh);
                index=tabs.Count-1;
            } else if (value=="close") {
                if (tabs.Count==1) { Notify("error","Это единственная вкладка. Нажмите «Чат»."); return; }
                tabs.Remove(page);
                index=Math.Min(current,tabs.Count-1);
            } else if(value=="next") index=(current+1)%tabs.Count;
            else if(value=="prev") index=(current+tabs.Count-1)%tabs.Count;
            else if(!int.TryParse(value,out index) || index<0 || index>=tabs.Count) {
                Notify("error","Нет такой вкладки.");return;
            }
            previous.CoreWebView2.IsMuted=true;
            previous.Visible=false;
            requestedFilm=null;
            page=tabs[index];
            busy=navigating.Contains(page);
            if (value=="close") { navigating.Remove(previous);previous.Dispose(); }
            if (requested) {
                LayoutPage();page.Visible=true;page.BringToFront();
                page.CoreWebView2.IsMuted=false;
            }
            if(directUrl!=null&&Allowed(directUrl)&&!userControl)page.CoreWebView2.Navigate(directUrl);
            else if(!userControl&&!Allowed(page.CoreWebView2.Source)) page.CoreWebView2.Navigate("https://www.google.com/");
            if(LoginSite(page.CoreWebView2.Source))Handoff();
            State();
        } finally {switching=false;}
    }

    bool userControl,accountsOpened;
    async Task AccountPages(){
        if(accountsOpened||userControl||tabs.Count!=1||requested)return;
        accountsOpened=true;
        if(loading==null)loading=CreatePage();
        await loading;
        var studio=new WebView2{Visible=false,DefaultBackgroundColor=BackColor};
        Controls.Add(studio);
        try{await CreatePage(studio);}catch{studio.Dispose();throw;}
        if(requested||userControl||tabs.Count!=1){studio.Dispose();return;}
        tabs.Add(studio);
        requested=true;
        LayoutPage();page.Visible=true;page.BringToFront();
        Handoff();
        studio.CoreWebView2.Navigate("https://aistudio.google.com/api-keys");
        page.CoreWebView2.Navigate("https://openrouter.ai/settings/keys");
    }
    static bool LoginSite(string url){
        Uri uri;
        if(!Uri.TryCreate(url,UriKind.Absolute,out uri))return false;
        return Regex.IsMatch(uri.Host,@"^(accounts\.google\.com|login\.microsoftonline\.com|auth\.openai\.com)$",RegexOptions.IgnoreCase)
            || Regex.IsMatch(uri.AbsolutePath,@"(?:^|/)(?:sign-?in|log-?in|oauth|captcha|challenge|api-keys|keys)(/|$)",RegexOptions.IgnoreCase);
    }
    void InvalidatePlan(){
        planId=null;
        botEpoch++;
        botSnapshot=null;
        botPrevious=null;
        if(page!=null && page.Tag!=null)Notify("state-invalidate",PlanJson.Serialize(new{tab=(string)page.Tag}));
    }
    void Handoff(){
        InvalidatePlan();
        if(userControl)return;
        userControl=true;
        requestedFilm=null;
        if(WindowState==FormWindowState.Minimized)WindowState=FormWindowState.Normal;
        Activate();
        Notify("control","HANDOFF_TO_USER");
    }
    async Task InspectLogin(CoreWebView2 core){
        if(userControl||core!=page.CoreWebView2)return;
        try{
            var prompt=await core.ExecuteScriptAsync(@"!!document.querySelector('input[type=password],input[autocomplete=one-time-code],iframe[src*=captcha],iframe[src*=challenges],.g-recaptcha,#challenge-form')");
            if(prompt=="true"&&core==page.CoreWebView2)Handoff();
        }catch{}
    }
    async Task CreatePage(WebView2 target=null)
    {
        var tab=target??page;
        tab.Tag=Guid.NewGuid().ToString("N");
        await tab.EnsureCoreWebView2Async(environment);
        tab.KeyDown+=delegate(object sender,KeyEventArgs e){
            if(insideFull && (e.KeyCode==Keys.Escape||e.KeyCode==Keys.F11)){
                e.Handled=true;
                BeginInvoke(new Action(()=>InsideScreen(false)));
            }
        };
        var core = tab.CoreWebView2;
        core.Settings.IsWebMessageEnabled = false;
        core.Settings.AreHostObjectsAllowed = false;
        core.Settings.IsPasswordAutosaveEnabled = false;
        core.Settings.IsGeneralAutofillEnabled = false;
        core.NavigationStarting += delegate(object sender, CoreWebView2NavigationStartingEventArgs args) {
            if (!Allowed(args.Uri)) {
                args.Cancel = true;
                Notify("error","Можно открывать только внешние страницы HTTP и HTTPS.");
                return;
            }
            navigating.Add(tab);
            if (tab!=page) return;
            InvalidatePlan();
            if(LoginSite(args.Uri))Handoff();
            busy = true;
            State();
        };
        core.NavigationCompleted += async delegate(object s, CoreWebView2NavigationCompletedEventArgs a) {
            navigating.Remove(tab);
            if (tab!=page) return;
            busy = false;
            State();
            if(a.IsSuccess)await InspectLogin(core);
            if (!userControl && tab==page && a.IsSuccess && requestedFilm != null) StartFilm(requestedFilm);
            if (!a.IsSuccess && requestedFilm!=null && a.WebErrorStatus!=CoreWebView2WebErrorStatus.OperationCanceled) {
                string failed=requestedFilm;requestedFilm=null;Notify("playback",failed+" failed");
            }
            if (!a.IsSuccess && a.WebErrorStatus != CoreWebView2WebErrorStatus.OperationCanceled)
                Notify("error","Не удалось загрузить сайт. Проверьте адрес и соединение.");
        };
        core.HistoryChanged += delegate { if(tab==page) State(); };
        core.SourceChanged += delegate { if(tab==page) State(); };
        core.IsDocumentPlayingAudioChanged += delegate { if(tab==page) State(); };
        core.NewWindowRequested += delegate(object s, CoreWebView2NewWindowRequestedEventArgs a) {
            a.Handled = true;
            if (a.IsUserInitiated && Allowed(a.Uri)) core.Navigate(a.Uri);
        };
        core.LaunchingExternalUriScheme += delegate(object s, CoreWebView2LaunchingExternalUriSchemeEventArgs a) {
            a.Cancel = true;
        };
    }

    static ProcessStartInfo OperaLink(string url)
    {
        if (!Allowed(url) || !url.StartsWith("https://",StringComparison.OrdinalIgnoreCase) ||
            url.Length>4096 || url.IndexOfAny(new[]{'"','\r','\n','\\'})>=0)
            throw new ArgumentException();
        string exe=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                                "Programs","Opera","opera.exe");
        if (!File.Exists(exe)) throw new FileNotFoundException();
        return new ProcessStartInfo(exe,"\""+new Uri(url).AbsoluteUri+"\"") { UseShellExecute=false };
    }

    [System.Runtime.InteropServices.DllImport("user32.dll",EntryPoint="WindowFromPoint")]
    static extern IntPtr BotWindowAt(Point point);
    [System.Runtime.InteropServices.DllImport("user32.dll",EntryPoint="IsChild")]
    static extern bool BotChild(IntPtr parent,IntPtr child);
    [System.Runtime.InteropServices.DllImport("user32.dll",EntryPoint="mouse_event")]
    static extern void BotMouse(uint flags,uint x,uint y,uint data,UIntPtr info);
    [System.Runtime.InteropServices.DllImport("user32.dll",EntryPoint="GetAsyncKeyState")]
    static extern short BotKey(int key);
    int botEpoch;
    bool botReading;
    string botSnapshot,botPrevious;
    readonly System.Diagnostics.Stopwatch boardAge=new System.Diagnostics.Stopwatch();
    CoreWebView2 botCore;
    static bool BotSite(string source){
        return Regex.IsMatch(source??"",@"^https://www\.chess\.com/(?:[a-z]{2}/)?play/(?:computer|bots)(?:/[\w-]+)?/?(?:[?#].*)?$");
    }
    bool BotReady(CoreWebView2 core,int epoch){
        return epoch==botEpoch && !IsDisposed && !userControl && requested && !busy && page.Visible &&
            core!=null && core==page.CoreWebView2 && GetForegroundWindow()==Handle &&
            BotSite(core.Source) &&
            BotKey(27)>=0 && Control.MouseButtons==MouseButtons.None;
    }
    async Task<int[]> BotRect(CoreWebView2 core,string square){
        string js="("+File.ReadAllText(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"bot_board.js"))+")("+PlanJson.Serialize(square)+")";
        string raw=await core.ExecuteScriptAsync(js);
        for(int i=0;square==""&&raw=="null"&&i<4;i++){
            await Task.Delay(100);
            if(core!=page.CoreWebView2||!requested||busy||userControl)throw new Exception();
            raw=await core.ExecuteScriptAsync(js);
        }
        var a=PlanJson.Deserialize<int[]>(raw);
        if(a==null || a.Length<7 || a[2]<210 || a[3]<210 || a[0]<0 || a[1]<0 ||
           a[4]<a[0]+a[2]-1 || a[5]<a[1]+a[3]-1 || Math.Abs(a[2]-a[3])>3)throw new Exception();
        return a;
    }
    async Task BotInput(string request){
        var bits=request.Split(' ');
        if(!Regex.IsMatch(bits[0],@"^\d+$"))return;
        int epoch=botEpoch;
        if(botReading){Notify("bot-board",bits[0]+" ");return;}
        botReading=true;
        var core=page.CoreWebView2;
        string response="";
        string phase="focus";
        try{
            if(!BotReady(core,epoch))return;
            phase="detect";
            string sq=bits.Length==2?bits[1]:"";
            bool verifyMate=sq=="mate";
            bool poll=sq=="poll"||verifyMate;
            if(poll)sq="";
            if(!Regex.IsMatch(sq,@"^(?:[a-h][1-8][a-h][1-8]q?)?$"))return;
            if(sq==""){
                botSnapshot=null;
                boardAge.Restart();
                var a=await BotRect(core,"");
                phase="snapshot";
                if(!BotReady(core,epoch))return;
                if(poll&&core==botCore&&botPrevious==PlanJson.Serialize(a)){
                    response="{\"same\":true}";return;
                }
                if(verifyMate&&core==botCore){
                    response=PlanJson.Serialize(new{board=a});return;
                }
                using(var stream=new MemoryStream()){
                    bool cropped=false;
                    try{
                        var clip=new{x=a[0],y=a[1],width=a[2],height=a[3],scale=1.0};
                        var opts=PlanJson.Serialize(new{format="png",clip=clip,captureBeyondViewport=false,optimizeForSpeed=true});
                        string answer=await core.CallDevToolsProtocolMethodAsync("Page.captureScreenshot",opts);
                        var bytes=Convert.FromBase64String(PlanJson.Deserialize<Dictionary<string,string>>(answer)["data"]);
                        stream.Write(bytes,0,bytes.Length);
                        cropped=true;
                    }catch{cropped=false;}
                    if(!cropped){
                        if(!BotReady(core,epoch))return;
                        stream.SetLength(0);
                        await core.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,stream);
                    }
                    stream.Position=0;
                    using(var src=new Bitmap(stream)){
                        var box=new Rectangle((int)Math.Round(a[0]*src.Width/(double)a[4]),(int)Math.Round(a[1]*src.Height/(double)a[5]),
                            (int)Math.Round(a[2]*src.Width/(double)a[4]),(int)Math.Round(a[3]*src.Height/(double)a[5]));
                        if(cropped)box=new Rectangle(0,0,src.Width,src.Height);
                        using(var dst=new Bitmap(512,512))
                        using(var g=Graphics.FromImage(dst))
                        using(var png=new MemoryStream()){
                            g.DrawImage(src,new Rectangle(0,0,512,512),box,GraphicsUnit.Pixel);
                            dst.Save(png,System.Drawing.Imaging.ImageFormat.Png);
                            response=PlanJson.Serialize(new{frame=Convert.ToBase64String(png.ToArray()),board=a});
                        }
                    }
                }
                botPrevious=botSnapshot=PlanJson.Serialize(a);botCore=core;
            }else{
                string snapshot=botSnapshot;botSnapshot=null;
                phase="stale";
                if(core!=botCore||snapshot==null)return;
                for(int i=0;i<4;i+=2){
                    string target=sq.Substring(i,2);
                    phase="cell "+i;
                    var a=await BotRect(core,target);
                    if(boardAge.ElapsedMilliseconds>=6000||!BotReady(core,epoch)||PlanJson.Serialize(a)!=snapshot)return;
                    int x=target[0]-'a',y='8'-target[1];
                    if(a[6]==1){x=7-x;y=7-y;}
                    var point=page.PointToScreen(new Point((int)((a[0]+(x+.5)*a[2]/8)*page.ClientSize.Width/a[4]),
                        (int)((a[1]+(y+.5)*a[3]/8)*page.ClientSize.Height/a[5])));
                    phase="covered "+i;
                    if(!BotChild(page.Handle,BotWindowAt(point)))return;
                    Cursor.Position=point;
                    await Task.Delay(24);
                    if(!BotReady(core,epoch)||Cursor.Position!=point||!BotChild(page.Handle,BotWindowAt(point)))return;
                    BotMouse(2,0,0,0,UIntPtr.Zero);
                    BotMouse(4,0,0,0,UIntPtr.Zero);
                    await Task.Delay(i==0?62:24);
                    if(i==2 && sq.Length==5){
                        phase="promotion";
                        await Task.Delay(260);
                        if(!BotReady(core,epoch)||Cursor.Position!=point)return;
                        var check="(()=>{let p=document.elementFromPoint("+((int)(a[0]+(x+.5)*a[2]/8))+","+((int)(a[1]+(y+.5)*a[3]/8))+");return !!p?.closest('.promotion-piece."+(a[6]==1?"bq":"wq")+",.promotion-window ."+(a[6]==1?"bq":"wq")+"')})()";
                        if(await core.ExecuteScriptAsync(check)=="true"&&BotReady(core,epoch)&&Cursor.Position==point&&BotChild(page.Handle,BotWindowAt(point))){
                            BotMouse(2,0,0,0,UIntPtr.Zero);BotMouse(4,0,0,0,UIntPtr.Zero);
                        }
                    }
                }
                response="clicked";
            }
        }catch(Exception err){response="";phase+=" "+err.GetType().Name;}
        finally{
            botReading=false;
            if(!IsDisposed){
                if(!BotReady(core,epoch))response="";
                if(response=="")Debug.WriteLine("Astra bots "+phase);
                Notify("bot-board",bits[0]+" "+(response==""?PlanJson.Serialize(new{failure=phase}):response));
            }
        }
    }
    async void Message(object sender, CoreWebView2WebMessageReceivedEventArgs args)
    {
        if (args.Source != origin && !args.Source.StartsWith(origin+"#")) return;
        try {
            string[] parts = args.TryGetWebMessageAsString().Split(new[]{' '}, 2);
            string cmd = parts[0], value = parts.Length == 2 ? parts[1] : "";
            if(ClientCommand(cmd,value))return;
            if(cmd=="bot-stop"){botEpoch++;botSnapshot=null;return;}
            if(cmd=="bot-focus" && Regex.IsMatch(value,@"^\d+$")){
                var candidates=tabs.FindAll(v=>v.CoreWebView2!=null&&BotSite(v.CoreWebView2.Source));
                if(candidates.Count!=1||userControl||switching||confirming||GetForegroundWindow()!=Handle){
                    Notify("bot-focus",value+" none");return;
                }
                requested=true;
                await SelectTab(tabs.IndexOf(candidates[0]).ToString());
                Notify("bot-focus",value+" "+(page==candidates[0]?"ok":"none"));return;
            }
            if(cmd=="bot-board"){await BotInput(value);return;}
            if(cmd=="resume-control"){
                userControl=false;Notify("control","AGENT_CONTROL");return;
            }
            if(cmd=="handoff"){Handoff();return;}
            if(userControl&&cmd=="show"&&value.Length==0&&page.CoreWebView2!=null){
                requested=true;LayoutPage();page.Visible=true;page.BringToFront();State();return;
            }
            if(cmd=="accounts"&&Array.IndexOf(Environment.GetCommandLineArgs(),"--accounts")>=0){await AccountPages();return;}
            if(cmd=="manual-tab"&&requested&&Regex.IsMatch(value,@"^\d{1,2}$")){await SelectTab(value);return;}
            if(cmd=="open-login"&&!userControl&&(value=="studio"||value=="router"||value=="gemini")){
                requested=true;
                await SelectTab("new",value=="gemini"?"https://gemini.google.com/app":value=="studio"?"https://aistudio.google.com/api-keys":"https://openrouter.ai/settings/keys");
                Handoff();return;
            }
            if(userControl&&!Regex.IsMatch(cmd,@"^(hide|bounds|ui-ready|desk-state|desk-level|desk-show|desk-patrol|desk-toggle|desk-scale)$")){
                Notify("control","HANDOFF_TO_USER");return;
            }
            if(cmd=="search-tab"&&PublicQuery(value)){
                requested=true;
                await SelectTab("new","https://www.google.com/search?q="+Uri.EscapeDataString(value));return;
            }
            if(cmd=="year-filter"||cmd=="state-nav"){await BeginPlan(value);return;}
            if(cmd=="state-apply"){await ApplyPlan(value);return;}
            if(DeskCommand!=null && (cmd=="ui-ready" || cmd=="view-tab" || cmd.StartsWith("desk-"))){
                DeskCommand(cmd,value);
                if(cmd!="ui-ready")return;
            }
            if(cmd=="color"){await ColorAction(value);return;}
            if(cmd=="compose" || cmd=="compose-send"){await Compose(value,cmd=="compose-send");return;}
            if (cmd=="ui-ready") {
                if (!requested) Text="Astra OS";
                return;
            }
            if (cmd == "look") {
                string[] query=value.Split(new[]{' '},2);
                if(query.Length==2&&Regex.IsMatch(query[0],@"^\d{1,15}$"))
                    await LookAtWindow(query[0],query[1]);
                return;
            }
            if (cmd == "desktop") {
                string[] query=value.Split(new[]{' '},2);
                if(query.Length==2){
                    string key=query[0];
                    if(!Regex.IsMatch(key,@"\A[0-9]{1,15}\z"))return;
                    try {
                        if(!await FocusForShot(query[1])){Notify("desktop",key+" ");return;}
                    } catch { Notify("desktop",key+" ");return; }
                    DesktopShot(key);return;
                }
                if (requested && WindowState!=FormWindowState.Minimized && ContainsFocus) {
                    try {
                        var current=page.CoreWebView2;
                        var url=current.Source;
                        if (busy || Regex.IsMatch(url,@"login|sign.?in|accounts\.|password|checkout|payment|oauth|banking",RegexOptions.IgnoreCase)
                            || await current.ExecuteScriptAsync("!!document.querySelector('input[type=password],input[autocomplete=one-time-code]')")!="false"
                            || current!=page.CoreWebView2 || url!=current.Source || busy || !ContainsFocus) {
                            Notify("desktop",value+" ");return;
                        }
                    } catch { Notify("desktop",value+" ");return; }
                }
                DesktopShot(value); return;
            }
            if (cmd == "screen") { if(insideFull)InsideScreen(false);else ToggleScreen(); return; }
            if (cmd == "tab" && requested) { await SelectTab(value); return; }
            if (cmd == "catalog") { SendCatalog(); return; }
            if (cmd == "rescan") { scanned=DateTime.MinValue;SendCatalog();return; }
            if (cmd == "pickwindow") { ChooseWindow(); return; }
            if (cmd == "release") { allowedWindows.Clear();selected=null;Notify("windowname","");return; }
            if (cmd == "external") {
                var input=value.Split('|');
                if(input.Length==3 && input[1]=="tab"){FocusNamed("tab|"+input[0]+"|"+input[2]);return;}
                if(input.Length==3 && Regex.IsMatch(input[0],@"^[\p{L}\d._ -]{1,42}$"))
                    await PressControl(input[2],input[0],input[1]=="tab");
                return;
            }
            if (cmd == "invoke") { await PressControl(value); return; }
            if (cmd == "pin") { PinProgram(); return; }
            if (cmd == "program") { RunProgram(value); return; }
            if (cmd == "focus-window") { FindWindow(value); return; }
            if (cmd == "passkey" || cmd=="opera") {
                string url=cmd=="passkey" ? "https://accounts.google.com/ServiceLogin?service=youtube&continue=https%3A%2F%2Fwww.youtube.com%2F" : value;
                try {
                    Process.Start(OperaLink(url));
                    Notify("appstatus",cmd=="passkey" ? "Передала ссылку входа Google в Opera. Подтвердите вход самостоятельно." : "Передала ссылку в Opera.");
                } catch {
                    Notify("appstatus","Не удалось открыть ссылку в Opera. Проверьте установку Opera и адрес HTTPS.");
                }
                return;
            }
            if (cmd == "launch") {
                try { if ((testProfile!=null && Regex.IsMatch(value,"^(calculator|notepad|paint|explorer)$")) || (testProfile==null && LaunchProgram(value))) Notify("launched", value); }
                catch (Exception) { Notify("launch-error", value); }
                return;
            }
            if (cmd == "hide") {
                InvalidatePlan();
                if(insideFull)InsideScreen(false);
                requested = false;
                Text = "Astra OS";
                page.Visible = false;
                if (page.CoreWebView2 != null) page.CoreWebView2.IsMuted = true;
                chat.Focus();
                return;
            }
            if (cmd == "bounds") {
                string[] pos = value.Split(' ');
                if (pos.Length != 2) return;
                double x = double.Parse(pos[0], CultureInfo.InvariantCulture);
                double y = double.Parse(pos[1], CultureInfo.InvariantCulture);
                if (x >= 0 && x < 1 && y > 0 && y < 1) {
                    left = x; top = y;
                    LayoutPage();
                }
                return;
            }
            if (cmd == "warm") {
                if (loading == null) loading = CreatePage();
                await loading;
                return;
            }
            if (cmd == "show") {
                if (value.Length > 0 && !Allowed(value)) {
                    Notify("error","Укажите адрес внешнего сайта.");
                    return;
                }
                requested = true;
                if (value.Length > 0 || destination == null) destination = value;
                LayoutPage();
                if (loading == null) loading = CreatePage();
                await loading;
                if (!requested || IsDisposed) return;
                page.Visible = true;
                page.BringToFront();
                var core = page.CoreWebView2;
                core.IsMuted = testProfile!=null;
                if (destination.Length != 0) {
                    var film = System.Text.RegularExpressions.Regex.Match(destination,
                        @"^https://www\.youtube\.com/watch\?v=([a-zA-Z0-9_-]{11})&autoplay=1$");
                    requestedFilm = film.Success ? film.Groups[1].Value : null;
                    core.Navigate(destination);
                }
                else if (!Allowed(core.Source)) core.Navigate("https://www.google.com/");
                destination = "";
                State();
                return;
            }
            var web = page.CoreWebView2;
            if (!requested || web == null) return;
            if(LoginSite(web.Source)){Handoff();return;}
            await InspectLogin(web);
            if(userControl||web!=page.CoreWebView2||!requested)return;
            if((cmd=="scroll"||cmd=="scroll-auto") && Allowed(web.Source) && page.Visible && Regex.IsMatch(value,"^(down|up|top|bottom)$")){
                if(cmd=="scroll-auto" && GetForegroundWindow()!=Handle && testProfile==null){
                    Notify("appstatus","Уточни, где прокрутить страницу. Например, «Листай вниз в Опере» или «Листай вниз в чате».");return;
                }
                var target=web.Source;
                string delta=value=="up"?"-innerHeight*.8":value=="down"?"innerHeight*.8":value=="top"?"-scrollY":"document.documentElement.scrollHeight";
                var changed=await web.ExecuteScriptAsync("(()=>{const y=scrollY;window.scrollBy({top:"+delta+",behavior:'instant'});return scrollY!==y})()");
                if(requested && page.CoreWebView2==web && web.Source==target)
                    Notify("appstatus",changed=="true"?"Прокрутила страницу.":"Страница не сдвинулась.");
                return;
            }
            if (cmd == "snapshot" || cmd == "inspect" || cmd=="videos") { await ReadPlayerWindow(web,cmd,value); return; }
            if (cmd == "button") { await PressButton(web, value); return; }
            if (cmd == "media") { await ControlPlayer(web, value); return; }
            if (cmd == "back" && web.CanGoBack) web.GoBack();
            if (cmd == "forward" && web.CanGoForward) web.GoForward();
            if (cmd == "reload") { if (busy) web.Stop(); else web.Reload(); }
        } catch (Exception) {
            if (loading != null && loading.IsFaulted) loading = null;
            Notify("error", "Браузер не открыл страницу. Попробуйте ещё раз.");
        }
    }
}

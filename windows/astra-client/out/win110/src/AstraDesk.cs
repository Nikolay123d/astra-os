using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Linq;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Windows.Automation;
using System.Windows.Forms;
using System.Web.Script.Serialization;
using System.Runtime.InteropServices;
using Microsoft.Web.WebView2.WinForms;
using Microsoft.Web.WebView2.Core;

internal sealed partial class ChatWindow {
    IntPtr lastBrowser;
    [StructLayout(LayoutKind.Sequential)] struct LastInput { public uint Size,Time; }
    [DllImport("user32.dll")] static extern bool GetLastInputInfo(ref LastInput input);
    static bool AtDesk(){
        var v=new LastInput{Size=8};
        return GetLastInputInfo(ref v) && unchecked((uint)Environment.TickCount-v.Time)<90000;
    }
    async void SeeColor(string arg){
        if(!Regex.IsMatch(arg,@"^(inside|outside) (red|green|yellow|blue)$"))return;
        var hue=arg.Split(' ')[1];
        string label="";
        try{
            if(arg.StartsWith("inside ") && requested && page.CoreWebView2!=null && PublicTitle(page.CoreWebView2.DocumentTitle)!=""){
                label=await PageColor(page.CoreWebView2,hue);
            }else if(testProfile==null){
                var h=GetForegroundWindow();if(h==Handle)h=lastOutside;
                var item=WindowsFor("").FirstOrDefault(w=>w.Handle==h&&PublicTitle(w.Title)!=""&&!IsIconic(h));
                if(item!=null&&item.Current()&&GetForegroundWindow()==item.Handle){
                    var check=Task.Run(()=>WindowColor(item,hue).Current.Name);
                    if(await Task.WhenAny(check,Task.Delay(2800))==check && item.Current()&&GetForegroundWindow()==h)label=await check;
                }
            }
        }catch{}
        Notify("activeview",!String.IsNullOrWhiteSpace(label)&&SafeLabel(label)&&PublicTitle(label)!=""?"Вижу кнопку «"+PublicTitle(label)+"».":"Не удалось выделить одну кнопку этого цвета в активном окне.");
    }
    // Enumerate the browser's own tab strip, never tab-like controls inside a web page.
    static List<AutomationElement> BrowserTabs(TargetWindow item,out int selected,bool application=false){
        selected=-1;
        var tabs=new List<AutomationElement>();
        var root=AutomationElement.FromHandle(item.Handle);
        var walker=TreeWalker.RawViewWalker;
        var strips=root.FindAll(TreeScope.Descendants,new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.Tab));
        foreach(AutomationElement strip in strips){
            bool trusted=false;
            var parent=strip;
            for(int i=0;i<32 && parent!=null;i++){
                if(Automation.Compare(parent,root)){trusted=true;break;}
                if(parent.Current.ControlType==ControlType.Document)break;
                parent=walker.GetParent(parent);
            }
            if(!trusted)continue;
            var cache=new CacheRequest();
            cache.Add(SelectionItemPattern.IsSelectedProperty);
            cache.Add(AutomationElement.NameProperty);
            AutomationElementCollection candidates;
            using(cache.Activate())candidates=strip.FindAll(TreeScope.Descendants,
                new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.TabItem));
            var group=new List<AutomationElement>();
            int current=-1;
            foreach(AutomationElement tab in candidates){
                var value=tab.GetCachedPropertyValue(SelectionItemPattern.IsSelectedProperty,true);
                if(value is bool && (bool)value){
                    if(current!=-1){current=-1;break;}
                    current=group.Count;
                }
                group.Add(tab);
            }
            if(current<0)continue;
            if(application){selected=current;return group;}
            var caption=(group[current].Cached.Name??"").Trim();
            var plain=Regex.Replace(item.Title,@"\s+[-–—]\s+(?:Opera|Google Chrome|Microsoft Edge|Mozilla Firefox).*","",RegexOptions.IgnoreCase).Trim();
            if(caption.Length==0 || plain.Length==0 ||
                (caption.IndexOf(plain,StringComparison.OrdinalIgnoreCase)<0 &&
                 item.Title.IndexOf(caption.Substring(0,Math.Min(16,caption.Length)),StringComparison.OrdinalIgnoreCase)<0))continue;
            selected=current;return group;
        }
        return tabs;
    }
    static string KeyTitle(string text){
        var plain=Regex.Replace((text??"").ToLowerInvariant().Replace('ё','е'),@"[^\p{L}\d]+"," ").Trim();
        return Regex.Replace(plain,@"\b(?:(?:д[жj]|дж|г|j)[еэиe]?м[ие]?нн?(?:и|ай|ей)|gemini)\b","gemini");
    }
    static int TitleScore(string title,string query){
        string a=KeyTitle(title),b=KeyTitle(query);
        if(b.Length<2)return 0;
        if(a==b)return 3;
        if((" "+a+" ").Contains(" "+b+" "))return 2;
        return b.Length>=4 && a.Contains(b)?1:0;
    }
    // Compare words in any order. A single dictation error may suggest a
    // destination for focus, but cannot authorise entering text there.
    static string TabStem(string word){
        if(word.Length<6)return word;
        return Regex.Replace(word,@"(?:ами|ями|ах|ях|ом|ем|ой|ая|ые|ый|ое|ую|ов|ия|а|у|е|ы|и)$","");
    }
    static bool NearWord(string a,string b){
        if(a==b)return true;
        if(Math.Min(a.Length,b.Length)<5||Math.Abs(a.Length-b.Length)>1)return false;
        int i=0;
        while(i<a.Length&&i<b.Length&&a[i]==b[i])i++;
        if(a.Length==b.Length)return a.Substring(i+1)==b.Substring(i+1)||
            (i+1<a.Length&&a[i]==b[i+1]&&a[i+1]==b[i]&&a.Substring(i+2)==b.Substring(i+2));
        return a.Length>b.Length?a.Substring(i+1)==b.Substring(i):b.Substring(i+1)==a.Substring(i);
    }
    static int TabScore(string title,string query){
        int exact=TitleScore(title,query);
        if(exact>0)return exact+2;
        var terms=KeyTitle(query).Split(' ').Where(s=>s.Length>2||s.Any(Char.IsDigit)).ToArray();
        if(terms.Length==0||terms.Length>10||PublicTitle(title)=="")return 0;
        var available=KeyTitle(title).Split(' ').ToList();
        // A topic can identify a tab for focus, never for writing or reading.
        if(terms.Length==1){
            var topic=TabStem(terms[0]);
            if((topic=="шахмат" && available.Any(w=>w=="chess"||w=="lichess"||w.StartsWith("шахмат"))) ||
               (topic=="календарь" && available.Contains("calendar")) ||
               ((topic=="карт"||topic=="карты") && available.Contains("maps")) ||
               (topic=="переводчик" && available.Any(w=>w=="translate"||w=="deepl")) ||
               (topic=="погод" && available.Contains("weather")))return 2;
        }
        bool approximate=false;
        foreach(var term in terms.OrderByDescending(t=>t.Length)){
            int i=available.FindIndex(w=>TabStem(term)==TabStem(w));
            if(i<0){i=available.FindIndex(w=>NearWord(term,w));approximate=true;}
            if(i<0)return 0;
            available.RemoveAt(i);
        }
        return approximate?1:2;
    }
    static int TabTarget(string verb,int selected,int count){
        if(selected<0||selected>=count)return -1;
        if(verb=="next")return (selected+1)%count;
        if(verb=="prev")return (selected+count-1)%count;
        int n;
        return Int32.TryParse(verb,out n)&&n>=1&&n<=count?n-1:-1;
    }
    static string ChooseTab(TargetWindow item,string verb,System.Threading.CancellationToken cancel,Action<AutomationElement> chosen=null){
        int current;
        var tabs=BrowserTabs(item,out current);
        if(current<0)return null;
        var target=TabTarget(verb,current,tabs.Count);
        if(target<0)return "В этом окне только "+tabs.Count+" вкладок. Назови другой номер.";
        if(target==current)return tabs.Count==1?"В этом окне одна вкладка. Можно открыть новую.":"Эта вкладка уже выбрана.";
        if(PublicTitle(tabs[target].Current.Name)=="")return "Не переключаю защищённую вкладку.";
        var selection=(SelectionItemPattern)tabs[target].GetCurrentPattern(SelectionItemPattern.Pattern);
        if(cancel.IsCancellationRequested || !item.Current() || GetForegroundWindow()!=item.Handle)
            return "Окно изменилось. Вкладку не переключала.";
        try{
            selection.Select();
            for(int i=0;i<10;i++){
                if(GetForegroundWindow()!=item.Handle)break;
                if(selection.Current.IsSelected){
                    if(chosen!=null)chosen(tabs[target]);
                    return "Вкладка переключена.";
                }
                System.Threading.Thread.Sleep(45);
            }
        }catch{}
        return "Не удалось подтвердить смену вкладки.";
    }
    bool navigatingDesktop;
    static bool StillSelected(TargetWindow item,AutomationElement tab){
        return item.Current()&&GetForegroundWindow()==item.Handle&&PublicTitle(item.Title)!=""&&
            ((SelectionItemPattern)tab.GetCurrentPattern(SelectionItemPattern.Pattern)).Current.IsSelected;
    }
    // Keep an explicit reference to the tab, never paste into an arbitrary focused window.
    static bool BrowserChrome(AutomationElement field,IntPtr hwnd){
        var walker=TreeWalker.RawViewWalker;
        for(int i=0;i<32 && field!=null;i++,field=walker.GetParent(field)){
            if(field.Current.ControlType==ControlType.Document)return false;
            if(new IntPtr(field.Current.NativeWindowHandle)==hwnd)return true;
        }
        return false;
    }
    static bool PutDraft(TargetWindow item,AutomationElement tab,string text,bool pageField,System.Threading.CancellationToken cancel){
        if(!StillSelected(item,tab))return false;
        AutomationElement field=null;
        if(pageField){
            var root=AutomationElement.FromHandle(item.Handle);
            var edits=new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.Edit);
            foreach(AutomationElement el in root.FindAll(TreeScope.Descendants,edits)){
                if(el.Current.IsOffscreen||el.Current.IsPassword||!el.Current.IsEnabled||el.Current.ProcessId!=item.Id||
                   !Regex.IsMatch(el.Current.Name,@"поиск|search|prompt|запрос|введите сообщение|ask gemini",RegexOptions.IgnoreCase)||
                   BrowserChrome(el,item.Handle))continue;
                object pattern;
                if(!el.TryGetCurrentPattern(ValuePattern.Pattern,out pattern)||((ValuePattern)pattern).Current.IsReadOnly||
                   ((ValuePattern)pattern).Current.Value!="")continue;
                if(field!=null)return false;
                field=el;
            }
        }else{
            field=AutomationElement.FocusedElement;
            if(field==null||!field.Current.HasKeyboardFocus||!BrowserChrome(field,item.Handle)||
               !Regex.IsMatch(field.Current.Name,@"адрес|address|поиск|search|adresní",RegexOptions.IgnoreCase))return false;
        }
        if(field==null||field.Current.ControlType!=ControlType.Edit||field.Current.IsPassword||
           field.Current.IsOffscreen||!field.Current.IsEnabled||field.Current.ProcessId!=item.Id)return false;
        var input=(ValuePattern)field.GetCurrentPattern(ValuePattern.Pattern);
        if(input.Current.IsReadOnly||pageField&&input.Current.Value!=""||!StillSelected(item,tab)||cancel.IsCancellationRequested)return false;
        input.SetValue(text);
        // Chromium may return from SetValue before its accessibility tree
        // has been updated. Re-read the same field only, never retype.
        for(int i=0;i<12&&!cancel.IsCancellationRequested;i++){
            if(!StillSelected(item,tab))return false;
            if(input.Current.Value==text)return true;
            System.Threading.Thread.Sleep(60);
        }
        return false;
    }
    sealed class SearchDraft {
        public TargetWindow Window;
        public AutomationElement Tab,Bar;
        public string Query;
        public DateTime Until;
    }
    SearchDraft recentSearch;
    static bool PublicQuery(string query){
        return Regex.IsMatch(query,@"^[\p{L}\d ,.!?()-]{2,170}$") &&
            !Regex.IsMatch(query,@"\.\w|парол|секрет|токен|банк|код подтверждения|password|api.?key|\d{6}|паспорт|личн[аы]|номер карты|мой адрес|логин",RegexOptions.IgnoreCase);
    }
    async Task<string> OperaSearch(string query){
        if(!PublicQuery(query))return "Для поиска нужен обычный запрос без адреса или личных данных.";
        try{
            var before=WindowsFor("Opera").Select(w=>w.Title).ToList();
            System.Diagnostics.Process.Start(OperaLink("https://www.google.com/search?q="+Uri.EscapeDataString(query)));
            for(int i=0;i<20;i++){
                await Task.Delay(160);
                if(IsDisposed)break;
                if(WindowsFor("Opera").Any(w=>!before.Contains(w.Title)&&PublicTitle(w.Title).IndexOf(query,StringComparison.OrdinalIgnoreCase)>=0))
                    return "Открыла вкладку поиска в Опере.";
            }
            return "Передала запрос в Оперу. Загрузку результатов пока не подтвердила.";
        }catch{return "Не удалось открыть поиск в Опере.";}
    }
    async Task<string> SubmitSearch(){
        var saved=recentSearch;recentSearch=null;
        if(saved==null||DateTime.UtcNow>saved.Until)return "У меня нет свежего запроса. Что найти?";
        var item=saved.Window;
        // A local draft never triggers Enter in a page. Only the exact public
        // phrase from the user's command can become an encoded search URL.
        if(item==null)return await OperaSearch(saved.Query);
        if(!item.Current())return "Вкладка изменилась. Назови запрос ещё раз.";
        if(GetForegroundWindow()!=item.Handle)await BringForward(item);
        const string changed="Адресная строка изменилась. Поиск не запускала.";
        var check=Task.Run(delegate{
            var field=saved.Bar;
            if(!StillSelected(item,saved.Tab)||field==null||!field.Current.HasKeyboardFocus||
               field.Current.ProcessId!=item.Id||field.Current.IsPassword||!BrowserChrome(field,item.Handle))return false;
            return ((ValuePattern)field.GetCurrentPattern(ValuePattern.Pattern)).Current.Value==saved.Query;
        });
        if(await Task.WhenAny(check,Task.Delay(1000))!=check||!await check||!item.Current()||
           GetForegroundWindow()!=item.Handle||Control.ModifierKeys!=Keys.None||DateTime.UtcNow>saved.Until)return changed;
        // A search may not turn into a URL, a local path or arbitrary Enter in a page.
        if(!PublicQuery(saved.Query))
            return "Для поиска нужен обычный запрос без адреса или личных данных.";
        if(!Automation.Compare(AutomationElement.FocusedElement,saved.Bar)||GetForegroundWindow()!=item.Handle)return changed;
        SendKeys.SendWait("{ENTER}");
        for(int i=0;i<18;i++){
            await Task.Delay(150);
            if(GetForegroundWindow()!=item.Handle)break;
            var title=PublicTitle(TitleOf(item.Handle));
            if(title!=item.Title&&title.IndexOf(saved.Query,StringComparison.OrdinalIgnoreCase)>=0)
                return "Открыла результаты поиска.";
        }
        return "Отправила запрос из адресной строки. Загрузку результатов пока не подтвердила.";
    }
    async Task<string> DraftInTab(TargetWindow original,string verb,string text,bool pageField,AutomationElement expected=null,bool search=false){
        recentSearch=null;
        using(var limit=new System.Threading.CancellationTokenSource(4300)){
            var token=limit.Token;
            AutomationElement tab=null;
            var select=Task.Run(delegate{
                if(verb!="current")return ChooseTab(original,verb,token,t=>tab=t);
                int current;var strip=BrowserTabs(original,out current);
                if(current>=0)tab=strip[current];
                return "";
            });
            if(await Task.WhenAny(select,Task.Delay(2400))!=select){limit.Cancel();return "Не успела проверить вкладку. Ничего не вводила.";}
            var result=await select;
            if(tab==null)return (result??"Не вижу панель вкладок.")+" Текст не вводила.";
            if(expected!=null&&!Automation.Compare(expected,tab))return "Уже выбрана другая вкладка. Ввод отменён.";
            await Task.Delay(280);
            var item=WindowsFor(original.Name).FirstOrDefault(w=>w.Same(original));
            if(item==null||GetForegroundWindow()!=item.Handle||!item.Current()||PublicTitle(item.Title)==""||
               Control.ModifierKeys!=Keys.None)return "Не подтвердился фокус нужной вкладки. Ввод остановлен.";
            var check=Task.Run(()=>StillSelected(item,tab));
            if(await Task.WhenAny(check,Task.Delay(600))!=check||!await check||token.IsCancellationRequested)return "Вкладка изменилась. Текст не вводила.";
            if(!pageField){
                if(GetForegroundWindow()!=item.Handle||!item.Current())return "Фокус сменился.";
                SendKeys.SendWait("^l");
                await Task.Delay(140);
            }
            var write=Task.Run(()=>PutDraft(item,tab,text,pageField,token));
            if(await Task.WhenAny(write,Task.Delay(2400))!=write){limit.Cancel();return "Не дождалась подтверждения ввода. Проверь поле.";}
            if(!await write)return "Не удалось подтвердить ввод. Проверь поле на выбранной вкладке.";
            if(pageField)return "Вписала текст на странице. Не отправляла.";
            recentSearch=new SearchDraft{Window=item,Tab=tab,Bar=AutomationElement.FocusedElement,Query=text,Until=DateTime.UtcNow.AddSeconds(90)};
            return search?await SubmitSearch():"Вписала запрос. Скажи «Запускай поиск».";
        }
    }
    async void NavigateDesktop(string args){
        if(navigatingDesktop){Notify("appstatus","Ещё переключаю окно.");return;}
        navigatingDesktop=true;
        try{
            var parts=args.Split(new[]{'|'},3);
            var fields=parts[0].Split(' ');
            bool draft=parts.Length==3;
            if(parts.Length==2)return;
            if(draft && (!Regex.IsMatch(parts[1],"^(bar|page|search)$") || !Regex.IsMatch(parts[2],@"^[\p{L}\d ,.!?()-]{2,170}$") ||
                Regex.IsMatch(parts[2],@"парол|секрет|токен|код подтверждения|password|api.?key|\d{6}",RegexOptions.IgnoreCase))){
                Notify("appstatus","Проверь текст. Ввод в браузер отменён.");return;
            }
            bool download=fields.Length==3 && fields[0]=="download" && !draft && Regex.IsMatch(fields[2],"^(скачать|загрузить|download)$");
            if(fields.Length!=2&&!download)return;
            string verb=fields[0],name=fields[1];
            if(!Regex.IsMatch(name,"^(Opera|Chrome|Edge|Firefox|auto)$"))return;
            if(testProfile!=null){Notify("appstatus","Проверка · "+verb+" "+name);return;}
            if(verb=="submit"&&!draft){Notify("appstatus",await SubmitSearch());return;}
            recentSearch=null;
            if(verb=="new"&&name=="Opera"&&draft&&parts[1]=="search"){
                Notify("appstatus",await OperaSearch(parts[2]));return;
            }
            RememberBrowser();
            var active=GetForegroundWindow();
            var choices=WindowsFor(name=="auto"?"":name).Where(w=>BrowserProcess.IsMatch(w.Name)).ToList();
            var item=choices.FirstOrDefault(w=>w.Handle==active)??choices.FirstOrDefault(w=>w.Handle==lastBrowser)
                   ??choices.FirstOrDefault(w=>!IsIconic(w.Handle))??choices.FirstOrDefault();
            if(verb=="other" && choices.Count>1)item=choices.First(w=>w.Handle!=item.Handle);
            else if(verb=="other"){Notify("appstatus","Другого открытого окна этого браузера нет.");return;}
            if(item==null && (verb=="open" || verb=="new") && name!="auto"){
                RunProgram(name);
                for(int i=0;i<16 && item==null;i++){
                    await Task.Delay(300);if(IsDisposed)return;
                    item=WindowsFor(name).FirstOrDefault(w=>BrowserProcess.IsMatch(w.Name));
                }
            }
            if(item==null){Notify("appstatus","Доступного окна нет. Проверь, открылся ли браузер.");return;}
            if(!item.Current()){Notify("appstatus","Окно браузера изменилось. Повтори команду.");return;}
            await BringForward(item);
            if(GetForegroundWindow()!=item.Handle||!item.Current()){
                Notify("appstatus","Окно найдено, но Windows не передала фокус.");return;
            }
            lastBrowser=item.Handle;lastOutside=item.Handle;
            if(download){
                if(PublicTitle(item.Title)==""){Notify("appstatus","Эта вкладка защищена.");return;}
                await PressControl(fields[2],item.Name);
                return;
            }
            if(!draft&&Regex.IsMatch(verb,"^(down|up|top|bottom)$")){
                if(PublicTitle(item.Title)==""||Control.ModifierKeys!=Keys.None||GetForegroundWindow()!=item.Handle||!item.Current()){
                    Notify("appstatus","Не удалось подтвердить вкладку. Прокрутка отменена.");return;
                }
                SendKeys.SendWait(verb=="down"?"{PGDN}":verb=="up"?"{PGUP}":verb=="top"?"^{HOME}":"^{END}");
                Notify("appstatus","Передала браузеру команду прокрутки.");return;
            }
            if(draft){
                if(verb=="new"&&parts[1]!="page"&&PublicTitle(item.Title)!=""&&Control.ModifierKeys==Keys.None){
                    int old;var previousTabs=BrowserTabs(item,out old);
                    if(old<0||GetForegroundWindow()!=item.Handle||!item.Current()){Notify("appstatus","Не вижу исходную вкладку.");return;}
                    SendKeys.SendWait("^t");
                    string result="Не подтвердила новую вкладку. Ничего не вводила.";
                    for(int attempt=0;attempt<6;attempt++){
                        await Task.Delay(250);
                        var fresh=WindowsFor(item.Name).FirstOrDefault(w=>w.Same(item));
                        if(fresh==null||GetForegroundWindow()!=fresh.Handle){Notify("appstatus","Фокус изменился. Ввод отменён.");return;}
                        int current;var tabsNow=BrowserTabs(fresh,out current);
                        if(current<0||tabsNow.Count!=previousTabs.Count+1||previousTabs.Any(t=>Automation.Compare(t,tabsNow[current])))continue;
                        result=await DraftInTab(fresh,"current",parts[2],false,tabsNow[current],parts[1]=="search");
                        break;
                    }
                    if(parts[1]=="bar"&&recentSearch==null&&item.Name.Equals("opera",StringComparison.OrdinalIgnoreCase)&&PublicQuery(parts[2])){
                        recentSearch=new SearchDraft{Query=parts[2],Until=DateTime.UtcNow.AddSeconds(90)};
                        result="Ввод не подтверждён. Сохранила запрос на полторы минуты. Скажи «Запускай поиск», чтобы открыть его в Опере.";
                    }
                    Notify("appstatus",result);return;
                }
                if(!Regex.IsMatch(verb,"^(next|prev|current|[1-8])$")||PublicTitle(item.Title)==""){Notify("appstatus","Не удалось проверить исходную вкладку.");return;}
                try{Notify("appstatus",await DraftInTab(item,verb,parts[2],parts[1]=="page",null,parts[1]=="search"));}
                catch{Notify("appstatus","Не подтвердила поле ввода. Проверь выбранную вкладку.");}
                return;
            }
            if(verb=="open"||verb=="other"){Notify("appstatus","Открыто окно "+item.Name+".");return;}
            if(verb=="full"||verb=="exit"){await BrowserScreen(item,verb=="full");return;}
            if(verb!="new" && verb!="next" && verb!="prev" && !Regex.IsMatch(verb,"^[1-8]$"))return;
            if(PublicTitle(item.Title)==""){Notify("appstatus","Не переключаю защищённую вкладку.");return;}
            if(verb!="new"){
                using(var limit=new System.Threading.CancellationTokenSource()){
                    var token=limit.Token;
                    var select=Task.Run(()=>{try{return ChooseTab(item,verb,token);}catch{return null;}});
                    if(await Task.WhenAny(select,Task.Delay(1800))!=select){
                        limit.Cancel();
                        Notify("appstatus","Браузер долго отвечает. Не повторяю переключение.");return;
                    }
                    var result=await select;
                    if(result!=null){Notify("appstatus",result);return;}
                }
            }
            bool opera=item.Name.Equals("opera",StringComparison.OrdinalIgnoreCase);
            string keys=verb=="new"?"^t":verb=="next"?(opera?"^{TAB}":"^{PGDN}"):verb=="prev"?(opera?"^+{TAB}":"^{PGUP}"):"^"+verb;
            if(GetForegroundWindow()!=item.Handle||!item.Current()||Control.ModifierKeys!=Keys.None){
                Notify("appstatus","Сменилось окно или нажата клавиша. Вкладку не трогала.");return;
            }
            SendKeys.SendWait(keys);
            for(int attempt=0;attempt<10;attempt++){
                await Task.Delay(100);
                if(GetForegroundWindow()!=item.Handle || TitleOf(item.Handle)!=item.Title)break;
            }
            if(GetForegroundWindow()!=item.Handle){Notify("appstatus","Окно сменилось. Не могу проверить вкладку.");return;}
            var label=PublicTitle(TitleOf(item.Handle));
            Notify("appstatus",label!=""&&label!=item.Title?(verb=="new"?"Открыта новая вкладка.":"Вкладка переключена."):"Смена вкладки не подтверждена.");
            if(label!=""&&label!=item.Title)Notify("activeview",label);
        }catch(Exception){Notify("appstatus","Не получилось переключить окно. Уточни браузер.");}
        finally{navigatingDesktop=false;}
    }
    void KnownFolder(string id){
        var names=new Dictionary<string,Environment.SpecialFolder>{{"docs",Environment.SpecialFolder.MyDocuments},
            {"pictures",Environment.SpecialFolder.MyPictures},{"desktop",Environment.SpecialFolder.DesktopDirectory},
            {"music",Environment.SpecialFolder.MyMusic},{"video",Environment.SpecialFolder.MyVideos}};
        if(!names.ContainsKey(id)&&id!="downloads")return;
        if(testProfile!=null){Notify("appstatus","Папка · "+id);return;}
        var path=id=="downloads"?System.IO.Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),"Downloads"):Environment.GetFolderPath(names[id]);
        if(!System.IO.Directory.Exists(path)){Notify("appstatus","Папка недоступна.");return;}
        System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(path){UseShellExecute=true});
        Notify("appstatus","Передала папку Проводнику.");
    }
    IntPtr lastOutside;
    [DllImport("user32.dll")] static extern bool PostMessage(IntPtr h,int msg,IntPtr wp,IntPtr lp);
    static string SafeUrl(string address){
        Uri u;
        if(!Uri.TryCreate(address,UriKind.Absolute,out u)||u.Scheme!="https"||!String.IsNullOrEmpty(u.UserInfo))return "";
        var path=u.AbsolutePath;
        if(Regex.IsMatch(path,@"[a-zA-Z0-9_-]{20,}|@|login|password|token|payment|oauth|account|\d{6}",RegexOptions.IgnoreCase))return u.GetLeftPart(UriPartial.Authority);
        return u.GetLeftPart(UriPartial.Path);
    }
    static string AddressOf(AutomationElement root){
        var children=root.FindAll(TreeScope.Descendants,new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.Edit));
        foreach(AutomationElement box in children){
            if(box.Current.IsPassword||box.Current.IsOffscreen||!Regex.IsMatch(box.Current.Name,@"address|адрес|search bar|adresní",RegexOptions.IgnoreCase))continue;
            object pattern;
            if(box.TryGetCurrentPattern(ValuePattern.Pattern,out pattern)){
                var address=((ValuePattern)pattern).Current.Value;
                if(!address.Contains("://")&&Regex.IsMatch(address,@"^[a-z0-9.-]+\.[a-z]+(/|$)",RegexOptions.IgnoreCase))address="https://"+address;
                return SafeUrl(address);
            }
        }
        return "";
    }
    void WindowInfo(string mode){
        var front=GetForegroundWindow();
        if(front==Handle)front=lastOutside;
        var all=WindowsFor("").Where(w=>PublicTitle(w.Title)!="").ToList();
        if(mode=="cs"){
            var game=all.FirstOrDefault(w=>w.Name.Equals("hl",StringComparison.OrdinalIgnoreCase)&&Regex.IsMatch(w.Title,@"counter[- ]?strike|\bcs 1.6\b",RegexOptions.IgnoreCase));
            Notify("activeview",game==null?"Не вижу открытого окна CS 1.6. Для запуска скажи «Открой КС 1.6».":"CS 1.6 "+(IsIconic(game.Handle)?"свёрнута.":game.Handle==front?"на переднем плане.":"открыта в фоне."));return;
        }
        if(mode=="list"){
            Notify("activeview",all.Count==0?"Нет доступных окон.":"Доступные окна · "+all.Count+"\n"+String.Join("\n",all.Select(w=>w.Name+(IsIconic(w.Handle)?" (свёрнуто)":w.Handle==front?" (активно)":"")+" — "+PublicTitle(w.Title))));return;
        }
        var item=all.FirstOrDefault(w=>w.Handle==front&&!IsIconic(w.Handle));
        if(item==null||!item.Current()){Notify("activeview","Не нашла доступного активного окна.");return;}
        if(mode=="photo"){
            if(!Regex.IsMatch(item.Name,@"^(Photos|Microsoft.Photos|PhotoViewer|dllhost|ImageGlass|i_view64|i_view32)$",RegexOptions.IgnoreCase)||
               !Regex.IsMatch(item.Title,@"\.(png|jpe?g|bmp|heic|webp)\b|фотографии|photos",RegexOptions.IgnoreCase)
               ||Regex.IsMatch(item.Title,"редакт|edit|сохран|save",RegexOptions.IgnoreCase)){
                Notify("activeview","Не вижу активного просмотрщика фото. Остальные окна оставила открытыми.");return;
            }
            if(item.Current()&&PostMessage(item.Handle,0x10,IntPtr.Zero,IntPtr.Zero))Notify("activeview","Передала закрытие просмотрщику фото.");
            return;
        }
        Notify("activeview",item.Name+" · "+PublicTitle(item.Title));
    }
    static readonly Regex BrowserProcess=new Regex("^(opera|chrome|msedge|firefox|brave|vivaldi|browser)$",RegexOptions.IgnoreCase);
    static string PublicTitle(string title) {
        if(string.IsNullOrWhiteSpace(title)||Regex.IsMatch(title,@"https?://|@|\d{6}|парол|вход|почта|gmail|sign.?in|log.?in|payment|банк|платеж|password|секрет|приватн|инкогнито|private tab|кошелек|checkout|authenticat|account|подтвержден|security",RegexOptions.IgnoreCase))return "";
        return Regex.Replace(title.Substring(0,Math.Min(125,title.Length)),@"\s+"," ").Trim();
    }
    void RememberBrowser(){
        IntPtr h=GetForegroundWindow();
        if(h==Handle || h==IntPtr.Zero)return;
        lastOutside=h;
        if(lastBrowser==h)return;
        try{
            int id;GetWindowThreadProcessId(h,out id);
            using(var proc=System.Diagnostics.Process.GetProcessById(id)){
                if(BrowserProcess.IsMatch(proc.ProcessName))lastBrowser=h;
            }
        }catch{}
    }
    static string SummarizeExternal(TargetWindow w,bool list){
        string title=PublicTitle(w.Title);
        if(title=="" || !w.Current())return "Вкладка защищена или уже сменилась.";
        string prefix=w.Name+" · "+title;
        try{
            var element=AutomationElement.FromHandle(w.Handle);
            string url=AddressOf(element);
            if(url!="")prefix+=" · "+url;
            var what=list?ControlType.TabItem:ControlType.Document;
            var controls=element.FindAll(TreeScope.Descendants,new PropertyCondition(AutomationElement.ControlTypeProperty,what));
            var labels=new List<string>();
            foreach(AutomationElement control in controls){
                if(control.Current.IsOffscreen && !list)continue;
                if(list){
                    var label=PublicTitle(control.Current.Name);
                    if(label!="" && !labels.Contains(label))labels.Add(label);
                    if(labels.Count==48)break;
                }else{
                    var document=PublicTitle(control.Current.Name);
                    if(document=="" || !prefix.Contains(document))continue;
                    var headers=control.FindAll(TreeScope.Descendants,new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.Hyperlink));
                    foreach(AutomationElement link in headers){
                        if(link.Current.IsOffscreen)continue;
                        var name=PublicTitle(link.Current.Name);
                        if(name.Length>=14&&!labels.Contains(name))labels.Add(name);
                        if(labels.Count>=3)break;
                    }
                    break;
                }
            }
            if(!w.Current())return "Вкладка сменилась. Спроси ещё раз.";
            if(labels.Count>0)return prefix+(list?". Вкладки — ":". Видимые ссылки — ")+String.Join(". ",labels);
        }catch{}
        return prefix+". Браузер дал только заголовок.";
    }
    bool readingTab;
    static readonly System.Threading.SemaphoreSlim tabWorkers=new System.Threading.SemaphoreSlim(2);
    static async Task<string> TabGroup(TargetWindow w){
        string prefix=w.Name+(IsIconic(w.Handle)?" (свёрнуто)":"")+" · ";
        string fallback=prefix+PublicTitle(w.Title)+" (только заголовок окна)";
        if(!await tabWorkers.WaitAsync(1100))return fallback;
        var lookup=Task.Run(delegate{
            try{
                if(!w.Current())return "";
                int active;
                var group=BrowserTabs(w,out active);
                var names=group.Select((t,i)=>{
                    var name=PublicTitle(t.Cached.Name);
                    return name==""?"":(i+1)+". "+name+(active==i?" (выбрана)":"");
                }).Where(t=>t!="").ToArray();
                if(!w.Current())return "";
                return names.Length==0?fallback:prefix+String.Join(" · ",names);
            }catch(Exception){return fallback;}
            finally{tabWorkers.Release();}
        });
        return await Task.WhenAny(lookup,Task.Delay(2400))==lookup?await lookup:fallback;
    }
    sealed class NamedTarget {
        public TargetWindow Window;
        public WebView2 Inside;
        public AutomationElement Tab;
        public string Title;
        public int Score;
    }
    static async Task<List<NamedTarget>> NamedCandidates(TargetWindow w,string query,bool app){
        var empty=new List<NamedTarget>();
        if(!await tabWorkers.WaitAsync(1200))return empty;
        var work=Task.Run(delegate{
            try{
                if(!w.Current())return empty;
                int current;
                var strip=BrowserTabs(w,out current,app);
                var result=new List<NamedTarget>();
                foreach(var tab in strip){
                    var name=PublicTitle(tab.Cached.Name);
                    int score=TabScore(name,query);
                    if(score>0)result.Add(new NamedTarget{Window=w,Tab=tab,Title=name,Score=score});
                }
                return result;
            }catch(Exception){return empty;}
            finally{tabWorkers.Release();}
        });
        return await Task.WhenAny(work,Task.Delay(3200))==work?await work:empty;
    }
    static async Task<bool> BringForward(TargetWindow item){
        if(!item.Current())return false;
        if(IsIconic(item.Handle)){ShowWindowAsync(item.Handle,9);await Task.Delay(180);}
        if(GetForegroundWindow()!=item.Handle){SetForegroundWindow(item.Handle);await Task.Delay(170);}
        if(GetForegroundWindow()!=item.Handle&&item.Current()){
            var before=GetForegroundWindow();
            using(var cancel=new System.Threading.CancellationTokenSource()){
                var focus=Task.Run(delegate{
                    try{
                        var root=AutomationElement.FromHandle(item.Handle);
                        if(!cancel.IsCancellationRequested&&item.Current()&&before==GetForegroundWindow())root.SetFocus();
                    }catch(Exception){}
                });
                if(await Task.WhenAny(focus,Task.Delay(1000))!=focus)cancel.Cancel();
            }
            await Task.Delay(150);
        }
        return item.Current()&&GetForegroundWindow()==item.Handle&&!IsIconic(item.Handle);
    }
    static bool SelectNamed(NamedTarget choice,System.Threading.CancellationToken cancel){
        var item=choice.Window;
        var tab=choice.Tab;
        var select=(SelectionItemPattern)tab.GetCurrentPattern(SelectionItemPattern.Pattern);
        if(cancel.IsCancellationRequested || !item.Current() || GetForegroundWindow()!=item.Handle ||
           PublicTitle(tab.Current.Name)!=choice.Title)return false;
        if(!select.Current.IsSelected)select.Select();
        for(int i=0;i<16&&!cancel.IsCancellationRequested;i++){
            if(GetForegroundWindow()!=item.Handle)return false;
            if(select.Current.IsSelected && PublicTitle(tab.Current.Name)==choice.Title)return true;
            System.Threading.Thread.Sleep(60);
        }
        return false;
    }
    async void FocusNamed(string raw){
        if(navigatingDesktop){Notify("appstatus","Ещё переключаю окно.");return;}
        var args=raw.Split('|');
        if(args.Length<3||args[2].Length>80||KeyTitle(args[2]).Length<2||PublicTitle(args[2])==""){
            Notify("appstatus","Уточни короткое название вкладки без личных данных.");return;
        }
        bool draft=args[0]=="page"||args[0]=="bar",read=args[0]=="read";
        if(args.Length!=(draft?4:3)||draft&&(!Regex.IsMatch(args[3],@"^[\p{L}\d ,.!?()-]{2,170}$")||
            Regex.IsMatch(args[3],@"парол|секрет|токен|код подтверждения|password|api.?key|\d{6}",RegexOptions.IgnoreCase))){
            Notify("appstatus","Проверь текст. Ввод отменён.");return;
        }
        bool focus=args[0]=="window",full=args[0]=="full";
        string scope=args[1],query=args[2];
        navigatingDesktop=true;
        try{
            var before=GetForegroundWindow();
            var choices=new List<NamedTarget>();
            if(!focus && (scope=="all" || scope=="inside")){
                foreach(var t in tabs.Where(t=>t.CoreWebView2!=null)){
                    string name=PublicTitle(t.CoreWebView2.DocumentTitle);
                    int score=TabScore(name,query);
                    if(score>0)choices.Add(new NamedTarget{Inside=t,Title=name,Score=score});
                }
            }
            if(scope!="inside"&&testProfile==null){
                var windows=WindowsFor("").Where(w=>PublicTitle(w.Title)!="").ToList();
                if(focus){
                    foreach(var w in windows){
                        int score=Math.Max(TitleScore(w.Title,query),TitleScore(w.Name,ProcessLabel(query)));
                        if(score>0)choices.Add(new NamedTarget{Window=w,Title=w.Title,Score=score});
                    }
                }else{
                    var targets=windows.Where(w=>scope=="all"?BrowserProcess.IsMatch(w.Name):
                        w.Name.Equals(ProcessLabel(scope),StringComparison.OrdinalIgnoreCase)||TitleScore(w.Title,scope)>0).ToList();
                    var matches=await Task.WhenAll(targets.Select(w=>NamedCandidates(w,query,!BrowserProcess.IsMatch(w.Name))));
                    choices.AddRange(matches.SelectMany(x=>x));
                    if(scope=="all"&&choices.Count==0&&!full&&!read&&!draft&&args[0]!="open"){
                        var apps=windows.Where(w=>!BrowserProcess.IsMatch(w.Name)).OrderByDescending(w=>w.Handle==(before==Handle?lastOutside:before));
                        choices.AddRange((await Task.WhenAll(apps.Select(w=>NamedCandidates(w,query,true)))).SelectMany(x=>x));
                    }
                }
            }
            if(choices.Count==0){
                if(args[0]=="open"&&testProfile==null&&(scope=="all"||scope=="Opera")&&before==GetForegroundWindow()){
                    var sites=new Dictionary<string,string>{{"gemini","gemini.google.com"},{"youtube","www.youtube.com"},
                        {"шахматы","www.chess.com"},{"google maps","maps.google.com"},{"google translate","translate.google.com"},
                        {"gitlab","gitlab.com"},{"gmail","mail.google.com"},{"lichess","lichess.org"},
                        {"google","www.google.com"},{"github","github.com"},{"claude","claude.ai"},{"chatgpt","chatgpt.com"},{"chess com","www.chess.com"},
                        {"wikipedia","ru.wikipedia.org"},{"deepseek","chat.deepseek.com"},{"perplexity","www.perplexity.ai"}};
                    string host;
                    if(sites.TryGetValue(KeyTitle(query),out host)){
                        System.Diagnostics.Process.Start(OperaLink("https://"+host+"/"));
                        Notify("appstatus","Не нашла открытую вкладку. Передала адрес "+host+" в Opera.");return;
                    }
                }
                Notify("appstatus",focus?"Не нашла такое открытое окно.":"Не нашла вкладку в доступных панелях. Назови приложение и часть заголовка.");return;
            }
            if(KeyTitle(query)=="gemini"&&!focus){
                var branded=choices.Where(x=>KeyTitle(x.Title)=="google gemini"||KeyTitle(x.Title)=="gemini").ToList();
                if(branded.Count>0)choices=branded;
            }
            int best=choices.Max(x=>x.Score);
            choices=choices.Where(x=>x.Score==best).ToList();
            if(choices.Count!=1){
                Notify("appstatus","Совпадений несколько. Уточни название или приложение. "+String.Join(". ",choices.Take(3).Select(x=>(x.Window==null?"Чат":x.Window.Name)+" — "+x.Title)));return;
            }
            if(before!=GetForegroundWindow()){Notify("appstatus","Активное окно изменилось. Повтори команду.");return;}
            var target=choices[0];
            if(!focus&&target.Score<3&&(read||draft||full)){
                Notify("appstatus","Есть похожая вкладка «"+target.Title+"». Уточни точное название перед действием.");return;
            }
            if(target.Inside!=null){
                if(draft){Notify("appstatus","Для ввода в поле назови внешний браузер, например Opera.");return;}
                int index=tabs.IndexOf(target.Inside);
                if(index<0||switching||confirming||PublicTitle(target.Inside.CoreWebView2.DocumentTitle)!=target.Title){Notify("appstatus","Вкладки изменились.");return;}
                requested=true;
                if(WindowState==FormWindowState.Minimized)WindowState=FormWindowState.Normal;
                Show();Activate();
                await SelectTab(index.ToString());
                if(page==target.Inside&&page.Visible){
                    Notify("desk-focused","inside");
                    if(full){InsideScreen(true);return;}
                    if(read){ReadTab("inside one");return;}
                }
                Notify("appstatus",page==target.Inside&&page.Visible?"Открыта вкладка "+target.Title:"Не удалось показать вкладку.");return;
            }
            var item=target.Window;
            if((full||draft||read)&&!BrowserProcess.IsMatch(item.Name)){Notify("appstatus","Для этого действия нужен браузер.");return;}
            if(!item.Current()){Notify("appstatus","Окно уже изменилось.");return;}
            if(!await BringForward(item)){Notify("appstatus","Окно найдено, но Windows не передала фокус.");return;}
            lastOutside=item.Handle;
            if(BrowserProcess.IsMatch(item.Name))lastBrowser=item.Handle;
            if(focus){Notify("appstatus","Перешла в окно "+PublicTitle(item.Title));return;}
            using(var cancel=new System.Threading.CancellationTokenSource()){
                var selection=Task.Run(()=>SelectNamed(target,cancel.Token));
                if(await Task.WhenAny(selection,Task.Delay(2000))!=selection){cancel.Cancel();Notify("appstatus","Не дождалась подтверждения смены вкладки.");return;}
                bool selected=await selection;
                if(selected)Notify("desk-focused",item.Name);
                if(selected&&(full||draft||read)){
                    await Task.Delay(200);
                    var now=WindowsFor(item.Name).FirstOrDefault(w=>w.Same(item));
                    if(now==null||TitleScore(now.Title,target.Title)==0){Notify("appstatus","Вкладка переключилась, но заголовок ещё не подтверждён.");return;}
                    if(GetForegroundWindow()!=now.Handle||!now.Current()){Notify("appstatus","Фокус изменился. Остановилась.");return;}
                    if(draft){
                        Notify("appstatus",await DraftInTab(now,"current",args[3],args[0]=="page",target.Tab));return;
                    }
                    if(read){ReadTab(now.Name+" one");return;}
                    await BrowserScreen(now,true);return;
                }
                Notify("appstatus",selected?(target.Score<3?"Похоже, это вкладка ":"Выбрала вкладку ")+target.Title:"Не удалось подтвердить переключение вкладки.");
            }
        }catch(Exception){Notify("appstatus","Окно или вкладка больше недоступны.");}
        finally{navigatingDesktop=false;}
    }
    [StructLayout(LayoutKind.Sequential)] struct BrowserRect {public int L,T,R,B;}
    [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h,out BrowserRect rect);
    static bool CoversMonitor(IntPtr h){
        var b=Screen.FromHandle(h).Bounds;
        BrowserRect r;
        return GetWindowRect(h,out r)&&Math.Abs(r.L-b.Left)<=1&&Math.Abs(r.T-b.Top)<=1&&
            Math.Abs(r.R-b.Right)<=1&&Math.Abs(r.B-b.Bottom)<=1;
    }
    async Task BrowserScreen(TargetWindow item,bool full){
        if(!BrowserProcess.IsMatch(item.Name)||PublicTitle(item.Title)==""||!item.Current()||GetForegroundWindow()!=item.Handle){
            Notify("appstatus","Не удалось подтвердить активную вкладку.");return;
        }
        if(CoversMonitor(item.Handle)!=full){
            if(Control.ModifierKeys!=Keys.None||!item.Current()||GetForegroundWindow()!=item.Handle){Notify("appstatus","Фокус изменился или зажата клавиша.");return;}
            SendKeys.SendWait("{F11}");
            for(int i=0;i<10;i++){await Task.Delay(100);if(CoversMonitor(item.Handle)==full)break;}
        }
        Notify("appstatus",item.Current()&&GetForegroundWindow()==item.Handle&&CoversMonitor(item.Handle)==full?
            (full?"Вкладка на весь экран.":"Вышла из полноэкранного режима."):"Не удалось подтвердить режим браузера.");
    }
    bool insideFull,restoreBorder;
    void InsideScreen(bool full){
        if(!requested||!page.Visible){Notify("appstatus","Сначала открой вкладку в чате.");return;}
        if(insideFull!=full){
            if(full)restoreBorder=FormBorderStyle!=FormBorderStyle.None;
            insideFull=full;
            if(restoreBorder)ToggleScreen();
            LayoutPage();
            if(full){page.BringToFront();page.Focus();}
        }
        Notify("appstatus",full?"Вкладка на весь экран. Выход по Escape.":"Вернула обычный вид.");
    }
    bool training;
    async void GameCommand(string mode){
        if(testProfile!=null){Notify("appstatus","Тест игры · "+mode);return;}
        try{
            var games=WindowsFor("hl").Where(w=>Regex.IsMatch(w.Title,@"counter[- ]?strike|\bcs 1\.6\b",RegexOptions.IgnoreCase)).ToList();
            if(mode=="practice"){
                if(training||games.Count>0){Notify("appstatus",training?"Тренировка уже идёт. F8 остановит управление.":"КС уже открыта. Для тренировки с ботами закрой игру и скажи «Начни тренировку в КС». К текущему матчу не подключаюсь.");return;}
                var file=System.IO.Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"astra_practice.py");
                var info=new System.Diagnostics.ProcessStartInfo(@"C:\Python314\python.exe","-B -X utf8 \""+file+"\" --offline-bots"){
                    CreateNoWindow=true,UseShellExecute=false,WorkingDirectory=AppDomain.CurrentDomain.BaseDirectory,
                    RedirectStandardOutput=true,RedirectStandardError=true,StandardOutputEncoding=System.Text.Encoding.UTF8,StandardErrorEncoding=System.Text.Encoding.UTF8
                };
                training=true;
                try{
                    using(var child=System.Diagnostics.Process.Start(info)){
                        Notify("appstatus","Запускаю отдельную тренировку с четырьмя ботами. Закрой приветствие, нажми 2 и 1. F8 остановит управление.");
                        var output=child.StandardOutput.ReadToEndAsync();
                        var error=child.StandardError.ReadToEndAsync();
                        await Task.Run(()=>child.WaitForExit());
                        string result=await output,why=await error;
                        if(IsDisposed)return;
                        var match=Regex.Match(result,@"'frames': (\d+).*?'shots': (\d+).*?'reason': '([^']+)'");
                        if(match.Success)Notify("appstatus","Тренировка завершена. Кадров "+match.Groups[1].Value+", выстрелов "+match.Groups[2].Value+". "+match.Groups[3].Value+".");
                        else Notify("appstatus",why.Contains("памяти")?"Не хватило свободной памяти для тренировки.":"Не удалось начать отдельную тренировку. Проверь, закрыта ли игра.");
                    }
                }finally{training=false;}
                return;
            }
            if(mode!="full"&&mode!="show")return;
            if(games.Count!=1){Notify("appstatus","Не вижу одного доступного окна КС. Скажи «Открой КС».");return;}
            var game=games[0];
            if(!await BringForward(game)){Notify("appstatus","Не удалось передать фокус КС.");return;}
            if(mode=="show"){Notify("appstatus","Перешла в окно КС.");return;}
            if(training){Notify("appstatus","Для тренировки нужно окно 800 на 600. Сначала останови тренировку клавишей F8.");return;}
            ShowWindowAsync(game.Handle,3);await Task.Delay(350);
            Notify("appstatus",IsZoomed(game.Handle)?"Развернула окно КС.":"Игра не разрешила развернуть окно. Полный экран можно выбрать в настройках видео КС.");
        }catch(Exception){if(!IsDisposed)Notify("appstatus","Не смогла выполнить команду КС.");}
    }
    [DllImport("user32.dll")] static extern bool IsZoomed(IntPtr window);
    async void ReadTab(string opt){
        if(readingTab)return;
        readingTab=true;
        try{
            string scope=opt.Split(' ')[0];
            bool list=opt.EndsWith(" list");
            if(scope=="all" && list){
                var lines=new List<string>();
                var local=tabs.Where(t=>t.CoreWebView2!=null).Select(t=>PublicTitle(t.CoreWebView2.DocumentTitle)).Where(t=>t!="").ToArray();
                if(local.Length!=0)lines.Add("В чате · "+String.Join(" · ",local));
                if(testProfile==null){
                    var browsers=WindowsFor("").Where(w=>BrowserProcess.IsMatch(w.Name)&&PublicTitle(w.Title)!="");
                    lines.AddRange((await Task.WhenAll(browsers.Select(TabGroup))).Where(x=>x!=""));
                }
                Notify("activeview",lines.Count==0?"Нет доступных вкладок браузера.":String.Join("\n",lines));return;
            }
            RememberBrowser();
            bool inside=testProfile!=null || scope=="inside" || (scope=="auto" && requested && GetForegroundWindow()==Handle);
            TargetWindow target=null;
            if(!inside){
                var possible=WindowsFor(scope=="auto"?"":scope)
                    .Where(w=>BrowserProcess.IsMatch(w.Name)).ToList();
                var front=GetForegroundWindow();
                target=possible.FirstOrDefault(w=>w.Handle==front);
                if(target==null && front!=Handle){
                    int id;GetWindowThreadProcessId(front,out id);
                    try{using(var proc=System.Diagnostics.Process.GetProcessById(id)){
                        if(BrowserProcess.IsMatch(proc.ProcessName) && scope=="auto"){
                            Notify("activeview","Эта вкладка недоступна для чтения.");return;
                        }
                    }}catch{}
                }
                if(target==null)target=possible.FirstOrDefault(w=>w.Handle==lastBrowser);
                if(target==null && possible.Count==1 && (scope!="auto"||lastBrowser==IntPtr.Zero))target=possible[0];
                inside=target==null && scope=="auto" && page.CoreWebView2!=null && Allowed(page.CoreWebView2.Source);
            }
            if(inside){
                var core=page.CoreWebView2;
                if(list){
                    var names=tabs.Where(t=>t.CoreWebView2!=null).Select(t=>PublicTitle(t.CoreWebView2.DocumentTitle)).Where(t=>t!="").Take(48);
                    Notify("activeview","Вкладки чата — "+String.Join(". ",names));return;
                }
                string title=core==null?"":PublicTitle(core.DocumentTitle);
                if(core==null||title==""||!Allowed(core.Source)||Regex.IsMatch(core.Source,"login|accounts|password|payment|signin|checkout|bank|auth",RegexOptions.IgnoreCase)){
                    Notify("activeview","Нет доступной страницы для чтения.");return;
                }
                string source=core.Source;
                string result=await core.ExecuteScriptAsync(@"(()=>{if(document.querySelector('input[type=password]'))return '';
                    return [...document.querySelectorAll('h1,h2,h3,main p,article p,#video-title')].filter(e=>{
                      const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&r.top<innerHeight&&r.bottom>0
                    }).slice(0,5).map(e=>e.innerText.slice(0,100)).join('\n')})()");
                if(page.CoreWebView2!=core||core.Source!=source){Notify("activeview","Страница сменилась.");return;}
                var text=new JavaScriptSerializer().Deserialize<string>(result)??"";
                var lines=text.Split('\n').Select(PublicTitle).Where(t=>t.Length>3&&!title.Contains(t)).Distinct().Take(3);
                Notify("activeview","Вкладка чата · "+title+" · "+SafeUrl(source)+". "+String.Join(". ",lines));return;
            }
            if(target==null || PublicTitle(target.Title)==""){
                Notify("activeview","Не вижу доступной вкладки. Перейди в нужный браузер или назови его.");return;
            }
            if(IsIconic(target.Handle)){
                if(!target.Current()){Notify("activeview","Окно уже закрыто.");return;}
                ShowWindowAsync(target.Handle,9);
                await Task.Delay(400);
                if(IsDisposed || !target.Current() || IsIconic(target.Handle)){
                    Notify("activeview","Не удалось восстановить окно браузера.");return;
                }
            }
            var task=Task.Run(()=>SummarizeExternal(target,list));
            if(await Task.WhenAny(task,Task.Delay(3200))!=task){
                Notify("activeview",target.Current()?target.Name+" · "+PublicTitle(target.Title)+". Содержимое пока недоступно.":"Вкладка сменилась.");return;
            }
            Notify("activeview",await task);
        } catch {Notify("activeview","Вкладка сейчас недоступна.");}
        finally {readingTab=false;}
    }
    bool waitingForJump;
    async void JumpLogin(){
        if(waitingForJump||testProfile!=null)return;
        waitingForJump=true;
        try{
            var file=System.IO.Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"jump_astra.py");
            var info=new System.Diagnostics.ProcessStartInfo(@"C:\Python314\python.exe","-B -X utf8 \""+file+"\" login"){
                CreateNoWindow=true,UseShellExecute=false
            };
            using(var child=System.Diagnostics.Process.Start(info)){
                Notify("appstatus","Заверши вход в Jump в браузере.");
                await Task.Run(()=>child.WaitForExit());
                if(!IsDisposed)Notify("appstatus",child.ExitCode==0?"Вход выполнен. Скажи «Статус Jump».":"Вход в Jump не завершён. Можно повторить.");
            }
        }catch{if(!IsDisposed)Notify("appstatus","Не удалось открыть вход в Jump Desktop.");}
        finally{waitingForJump=false;}
    }
    HoloForm guide;
    async void MovieTab(string term){
        if(!Regex.IsMatch(term,@"^[\p{L}\d -]{3,76}$")||switching||confirming||tabs.Count>=12){
            Notify("appstatus","Сейчас не могу создать вкладку фильма.");return;
        }
        try{
            int count=tabs.Count;
            if(WindowState==FormWindowState.Minimized)WindowState=FormWindowState.Normal;
            Show();Activate();
            await SelectTab("new");
            if(tabs.Count==count+1&&tabs.Last()==page)Notify("desk-movie-ready",term);
            else Notify("appstatus","Новая вкладка не открылась.");
        }catch{Notify("appstatus","Не удалось открыть отдельную вкладку для фильма.");}
    }
    internal void AttachDesk(bool login){
        var sprite=new HoloForm();
        guide=sprite;
        sprite.ConfigPath=System.IO.Path.Combine(testProfile??System.IO.Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"AstraOS"),"config.json");
        var timer=new System.Windows.Forms.Timer{Interval=650};
        timer.Tick+=delegate{sprite.KeepAbove();if(full)RememberBrowser();};
        Resize+=delegate{sprite.KeepAbove(true);};
        Action show=delegate {
            if(WindowState==FormWindowState.Minimized)WindowState=FormWindowState.Normal;
            Show();Activate();
        };
        bool showcase=testProfile==null && Array.IndexOf(Environment.GetCommandLineArgs(),"--desktop-tour")>=0;
        bool folded=Array.IndexOf(Environment.GetCommandLineArgs(),"--minimized")>=0;
        sprite.Status=delegate(string status){SyncSprite();
            Notify("desk-render",status);if(testProfile!=null)Console.WriteLine("OVERLAY "+status);
            if(showcase && status=="ready"){
                showcase=false;
                WindowState=FormWindowState.Minimized;
                BeginInvoke(new Action(async delegate {
                    await sprite.DesktopTour(()=>WindowState==FormWindowState.Minimized && !IsDisposed);
                }));
            }
        };
        sprite.Changed=delegate(string change){Notify("desk-changed",change);};
        sprite.OpenChat=delegate{show();Notify("desk-chat","1");};
        sprite.Talk=delegate{Notify("desk-talk","1");};
        sprite.Patrol=delegate{Notify("desk-patrol-click","1");};
        DeskCommand=delegate(string cmd,string value){
            if(cmd=="ui-ready"){
                Notify("desk-version","7.23");
                if(testProfile==null && Array.IndexOf(Environment.GetCommandLineArgs(),"--quota")>=0){show();Notify("desk-models","quota");}
                Notify("desk-ready",login?"login7":"normal7");
                if(testProfile==null && Array.IndexOf(Environment.GetCommandLineArgs(),"--accounts")>=0)Notify("desk-accounts","open");
                else if(testProfile==null&&!showcase)Notify("desk-standby","ready");
                if(testProfile==null && Array.IndexOf(Environment.GetCommandLineArgs(),"--models")>=0)Notify("desk-models","open");
                if(testProfile==null && Array.IndexOf(Environment.GetCommandLineArgs(),"--paint")>=0){show();Notify("desk-models","paint");}
                if(testProfile==null && Array.IndexOf(Environment.GetCommandLineArgs(),"--bots")>=0){show();Notify("desk-models","bots");}
                if(testProfile==null || System.IO.File.Exists(System.IO.Path.Combine(testProfile,"overlay-test")))sprite.LoadPage(environment,origin);
                if(login||showcase||folded){login=folded=false;WindowState=FormWindowState.Minimized;}
            }
            if(cmd=="desk-navigate")NavigateDesktop(value);
            if(cmd=="desk-focus")FocusNamed(value);
            if(cmd=="desk-inside")InsideScreen(value=="full");
            if(cmd=="desk-game")GameCommand(value);
            if(cmd=="desk-folder")KnownFolder(value);
            if(cmd=="desk-see")SeeColor(value);
            if(cmd=="desk-button")BrowserButton(value);
            if(cmd=="desk-jump-login")JumpLogin();
            if(cmd=="desk-presence" && testProfile==null && AtDesk())Notify("desk-present","1");
            if(cmd=="view-tab")ReadTab(value);
            if(cmd=="desk-window")WindowInfo(value);
            if(cmd=="desk-bots")sprite.PassAll=value=="1";
            if(cmd=="desk-state")sprite.Push(value);
            if(cmd=="desk-mode")sprite.Mode(value);
            if(cmd=="desk-patrol"){
                if(!sprite.Visible)sprite.Show();
                sprite.Mode("patrol");
                if(WindowState!=FormWindowState.Minimized)WindowState=FormWindowState.Minimized;
            }
            if(cmd=="desk-reveal-album")show();
            if(cmd=="desk-show-album"){show();WindowState=FormWindowState.Maximized;}
            if(cmd=="desk-movie")MovieTab(value);
            if(cmd=="desk-work")sprite.Work(value);
            if(cmd=="desk-badge")sprite.Badge(value);
            if(cmd=="desk-size")sprite.ApplySize(value);
            if(cmd=="desk-pass")sprite.PassAll=value=="1";
            if(cmd=="desk-walk"){sprite.Walk=value=="1";sprite.Push("idle 0");}
            if(cmd=="desk-toggle"){if(sprite.Visible)sprite.Hide();else sprite.ReturnHome(Screen.FromControl(this).WorkingArea);}
            if(cmd=="desk-home"){
                sprite.ReturnHome(Screen.FromControl(this).WorkingArea);
                Notify("appstatus","Я здесь, внизу справа.");
            }
        };
        Shown+=delegate{if(testProfile==null)timer.Start();};
        FormClosed+=delegate{timer.Dispose();sprite.Close();sprite.Dispose();};
    }
}

internal sealed partial class HoloForm:Form {
    public Action OpenChat,Talk,Patrol;
    string mode="off";
    public void Mode(string next){
        if(next!="talk" && next!="off" && next!="patrol")return;
        if(next=="patrol" && mode!=next){goal=Point.Empty;rest=0;}
        mode=next;
        if(ready && Visible && !view.IsDisposed)try{view.CoreWebView2.PostWebMessageAsString("mode "+mode);}catch(InvalidOperationException){}
    }
    public Action<string> Status;
    public Action<string> Changed;
    public string ConfigPath;
    internal async Task Preview(string file){
        Console.WriteLine("SIZE "+Width+" x "+Height+" "+await view.CoreWebView2.ExecuteScriptAsync("JSON.stringify(window.AstraOverlay)"));
        using(var stream=System.IO.File.Create(file))
            await view.CoreWebView2.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,stream);
    }
    bool restored;
    internal static Rectangle Fit(Rectangle area,Rectangle box){
        int h=Math.Min(box.Height,Math.Min(area.Height,(int)(area.Width/.72)));
        int w=Math.Min(box.Width,(int)(h*.72));
        return new Rectangle(Math.Max(area.Left,Math.Min(area.Right-w,box.Left)),
            Math.Max(area.Top,Math.Min(area.Bottom-h,box.Top)),w,h);
    }
    static Rectangle DockAt(Rectangle area,Size size){
        return Fit(area,new Rectangle(area.Right-size.Width-6,area.Bottom-size.Height,size.Width,size.Height));
    }
    Size AvatarSize(Rectangle area){
        int h=(int)Math.Min(Math.Min(area.Height,area.Width/.72),Math.Min(490,area.Height*.47)*zoom);
        return new Size((int)(h*.72),h);
    }
    public void ReturnHome(Rectangle area){
        pressed=dragged=false;guideCheck=null;goal=Point.Empty;beforeGame=null;
        Moving(false);rest=300;
        Bounds=DockAt(area,AvatarSize(area));
        patrol=Location;
        if(!Visible)Show();
        if(jobId!=0){docked=true;Scene("sit");}else Scene("dismiss");
        Push(signal);SavePosition();KeepAbove(true);
    }
    public void ApplySize(string value){
        ResizeAvatar(value);
        if(!restored){
            restored=true;
            try{
                if(System.IO.File.Exists(ConfigPath)){
                    var state=new JavaScriptSerializer().Deserialize<Dictionary<string,int>>(System.IO.File.ReadAllText(ConfigPath));
                    var pt=new Point(state["x"],state["y"]);
                    ResizeAvatar(state["scale"].ToString());
                    var bounds=Screen.FromPoint(pt).WorkingArea;
                    Bounds=Fit(bounds,new Rectangle(pt,AvatarSize(bounds)));
                    Changed("size "+Math.Round(zoom*100));
                }
            }catch{}
        }
        SavePosition();
    }
    void SavePosition(){
        if(!restored || beforeGame.HasValue)return;
        try{
            var json=new JavaScriptSerializer().Serialize(new{x=Left,y=Top,scale=(int)Math.Round(zoom*100)});
            System.IO.File.WriteAllText(ConfigPath+".tmp",json);
            if(System.IO.File.Exists(ConfigPath))System.IO.File.Replace(ConfigPath+".tmp",ConfigPath,null);
            else System.IO.File.Move(ConfigPath+".tmp",ConfigPath);
        }catch{}
    }
    Point anchor,home;
    bool pressed,stretch,dragged,lastLeft,hover;
    bool Editable {get{return !PassAll || (ModifierKeys & Keys.Alt)!=0;}}
    void BeginDrag(bool resize){
        if(pressed||!Editable||beforeGame.HasValue)return;
        guideCheck=null;pressed=true;stretch=resize;dragged=false;
        anchor=Cursor.Position;home=Location;startHeight=Height;
        Moving(false);
    }
    string stencil;
    int startHeight;
    void Drag(Point now,bool held){
        var delta=new Size(now.X-anchor.X,now.Y-anchor.Y);
        if(Math.Abs(delta.Width)+Math.Abs(delta.Height)>5)dragged=true;
        if(dragged){
            var area=Screen.FromPoint(now).WorkingArea;
            if(stretch){
                var h=startHeight+(Math.Abs(delta.Height)>=Math.Abs(delta.Width)?delta.Height:delta.Width/.72);
                var scale=Math.Max(50,Math.Min(200,(int)(h*100/Math.Min(490,area.Height*.47))));
                zoom=scale/100.0;
                var size=AvatarSize(area);
                Bounds=Fit(area,new Rectangle(home.X+(int)(startHeight*.72-size.Width)/2,home.Y,size.Width,size.Height));
            }else{
                Bounds=Fit(area,new Rectangle(home.X+delta.Width,home.Y+delta.Height,Width,Height));
            }
        }
        if(!held){
            pressed=false;
            if(dragged){
                rest=350;Moving(false);goal=Point.Empty;
                if(jobId!=0){patrol=Location;docked=true;Scene("sit");}
                SavePosition();Changed("size "+Math.Round(zoom*100));
            }
            else if(!stretch){
                var tapped=DateTime.UtcNow;
                var pos=Cursor.Position;
                var box=SystemInformation.DoubleClickSize;
                if((tapped-lastTap).TotalMilliseconds<=SystemInformation.DoubleClickTime &&
                    Math.Abs(pos.X-tapPoint.X)<=box.Width && Math.Abs(pos.Y-tapPoint.Y)<=box.Height){
                    lastTap=DateTime.MinValue;Talk();
                }else{lastTap=tapped;tapPoint=pos;OpenChat();}
            }
        }
    }
    DateTime lastTap;
    Point tapPoint;
    public bool PassAll,Walk;
    readonly WebView2 view=new WebView2{DefaultBackgroundColor=Color.Transparent,Dock=DockStyle.Fill};
    readonly System.Windows.Forms.Timer tick=new System.Windows.Forms.Timer{Interval=30};
    [DllImport("user32.dll")] static extern int GetWindowLong(IntPtr hwnd,int index);
    [DllImport("user32.dll")] static extern int SetWindowLong(IntPtr hwnd,int index,int style);
    readonly Random random=new Random();
    int direction=-1,rest=0;
    int jobId;
    Point guideDest;
    DateTime showUntil;
    Func<bool> guideCheck;
    public void Approach(Rectangle button,Func<bool> valid){
        if(!ready||!Visible||pressed||jobId!=0||!valid())return;
        var area=Screen.FromRectangle(button).WorkingArea;
        int x=button.Right+12;
        if(x+Width>area.Right)x=button.Left-Width-12;
        int y=Math.Max(area.Top,Math.Min(area.Bottom-Height,button.Top+button.Height/2-Height/2));
        if(x<area.Left||x+Width>area.Right)return;
        guideDest=new Point(x,y);guideCheck=valid;showUntil=DateTime.UtcNow.AddSeconds(6);
        goal=Point.Empty;rest=0;
    }
    Point patrol;
    bool docked;
    DateTime minimumWork,finishWork;
    void Scene(string phase){
        if(ready&&Visible&&!view.IsDisposed)try{view.CoreWebView2.PostWebMessageAsString("office "+phase);}catch(InvalidOperationException){}
    }
    bool touring;
    [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr h,IntPtr after,int x,int y,int w,int height,uint flags);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern IntPtr GetWindow(IntPtr h,uint command);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
    [DllImport("user32.dll")] static extern bool ShowWindowAsync(IntPtr h,int command);
    [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h,out Edges rect);
    [StructLayout(LayoutKind.Sequential)] struct Edges{public int left,top,right,bottom;}
    IntPtr lastFront;
    bool Covered(){
        var above=Handle;
        for(int i=0;i<64;i++){
            above=GetWindow(above,3); // GW_HWNDPREV
            if(above==IntPtr.Zero)break;
            Edges rect;
            if(!IsWindowVisible(above)||IsIconic(above)||!GetWindowRect(above,out rect))continue;
            if(Bounds.IntersectsWith(Rectangle.FromLTRB(rect.left,rect.top,rect.right,rect.bottom)))return true;
        }
        return false;
    }
    Rectangle? beforeGame;
    void ClearPlayingArea(IntPtr front){
        if(touring)return;
        Edges e;
        bool game=false;
        if(front!=IntPtr.Zero && front!=Handle && !IsIconic(front)){
            int pid;GetWindowThreadProcessId(front,out pid);
            try{
                using(var p=System.Diagnostics.Process.GetProcessById(pid))
                    game=p.ProcessName.Equals("hl",StringComparison.OrdinalIgnoreCase);
            }catch(Exception){}
        }
        if(game && GetWindowRect(front,out e)){
            var area=Screen.FromHandle(front).WorkingArea;
            if(!beforeGame.HasValue){
                if(!Screen.FromControl(this).WorkingArea.Equals(area))return;
                beforeGame=Bounds;
                Moving(false);
            }
            int leftSpace=e.left-area.Left,rightSpace=area.Right-e.right;
            int room=Math.Max(leftSpace,rightSpace)-10;
            var original=beforeGame.Value;
            if(room>=Math.Min(165,original.Width)){
                int w=Math.Min(original.Width,room),h=original.Height*w/original.Width;
                var target=new Rectangle(rightSpace>=leftSpace?area.Right-w-5:area.Left+5,area.Bottom-h,w,h);
                if(Bounds!=target)Bounds=target;
            }else{
                // Keep a compact, click-through avatar visible even over a maximised game.
                int h=Math.Min(original.Height,(int)(area.Height*.34));
                var target=DockAt(area,new Size((int)(h*.72),h));
                if(Bounds!=target)Bounds=target;
            }
        }else if(beforeGame.HasValue){
            var restore=beforeGame.Value;
            beforeGame=null;
            Bounds=Fit(Screen.FromRectangle(restore).WorkingArea,restore);
            rest=45;
        }
    }
    internal void KeepAbove(bool force=false){
        if(IsDisposed||Disposing||!IsHandleCreated||!Visible||pressed)return;
        if(IsIconic(Handle)){ShowWindowAsync(Handle,4);return;} // SW_SHOWNOACTIVATE
        var current=GetForegroundWindow();
        ClearPlayingArea(current);
        if(!touring && !beforeGame.HasValue){
            var area=Screen.FromControl(this).WorkingArea;
            var safe=Fit(area,new Rectangle(Location,AvatarSize(area)));
            if(Bounds!=safe)Bounds=safe;
        }
        if(force||lastFront!=current||(GetWindowLong(Handle,-20)&8)==0||Covered()){
            // HWND_TOPMOST, no movement, resize, activation or reordering of the owner.
            SetWindowPos(Handle,new IntPtr(-1),0,0,0,0,0x0013|0x0200);
            lastFront=current;
        }
    }
    [DllImport("user32.dll")] static extern IntPtr WindowFromPoint(Point pt);
    [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr context);
    [DllImport("user32.dll")] static extern IntPtr MonitorFromWindow(IntPtr window,uint flags);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern bool GetMonitorInfo(IntPtr monitor,ref MonitorInfo info);
    [StructLayout(LayoutKind.Sequential)] struct MonitorInfo{public int size;public Edges monitor,work;public int flags;}
    void FullFrame(string path){
        var old=SetThreadDpiAwarenessContext(new IntPtr(-4));
        try{
            var info=new MonitorInfo{size=Marshal.SizeOf(typeof(MonitorInfo))};
            if(!GetMonitorInfo(MonitorFromWindow(Handle,2),ref info))return;
            var r=info.monitor;
            var rect=Rectangle.FromLTRB(r.left,r.top,r.right,r.bottom);
            if(!ClearDesktop(rect))return;
            using(var capture=new Bitmap(rect.Width,rect.Height)){
                using(var gfx=Graphics.FromImage(capture))
                    gfx.CopyFromScreen(rect.Location,Point.Empty,capture.Size,CopyPixelOperation.SourceCopy);
                if(ClearDesktop(rect))capture.Save(path,System.Drawing.Imaging.ImageFormat.Png);
            }
        }finally{if(old!=IntPtr.Zero)SetThreadDpiAwarenessContext(old);}
    }
    [DllImport("user32.dll")] static extern IntPtr GetAncestor(IntPtr h,int id);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetClassName(IntPtr h,System.Text.StringBuilder buf,int size);
    string cover="unknown";
    [DllImport("user32.dll")] static extern int GetWindowThreadProcessId(IntPtr handle,out int processId);
    bool ClearDesktop(Rectangle area){
        var cls=new System.Text.StringBuilder(100);
        for(int x=area.Left+4;x<area.Right;x+=50)for(int y=area.Top+4;y<area.Bottom;y+=50){
            var handle=GetAncestor(WindowFromPoint(new Point(x,y)),2);
            if(handle==Handle)continue;
            if(GetClassName(handle,cls,100)==0){cover="unavailable";return false;}
            var c=cls.ToString();
            if(c!="Progman"&&c!="WorkerW"&&c!="Shell_TrayWnd"&&c!="Shell_SecondaryTrayWnd"){
                int id;GetWindowThreadProcessId(handle,out id);
                try{using(var owner=System.Diagnostics.Process.GetProcessById(id)){
                    if(owner.ProcessName=="WindowsLiveWallpaper")continue;
                    cover=owner.ProcessName+" "+c+" at "+x+","+y;
                }}catch{cover="window changed";}
                return false;
            }
        }
        return true;
    }
    internal async Task DesktopTour(Func<bool> minimized){
        if(touring||!ready||!Visible||pressed)return;
        var old=Bounds;
        var prevZoom=zoom;
        string folder=System.IO.Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"desktop-tour-"+DateTime.Now.ToString("yyyyMMdd-HHmmss"));
        try {
            touring=true;
            System.IO.Directory.CreateDirectory(folder);
            await Task.Delay(1700);
            if(!minimized()||!Visible||pressed||IsDisposed)return;
            var core=view.CoreWebView2;
            string model=await core.ExecuteScriptAsync("window.AstraOverlay.station");
            if(!model.Contains("Free3D"))return;
            EndWork(false);Scene("dismiss");
            SetWindowLong(Handle,-20,GetWindowLong(Handle,-20)|32);
            ResizeAvatar("150");
            var bounds=Screen.FromControl(this).WorkingArea;
            bool full=Array.IndexOf(Environment.GetCommandLineArgs(),"--desktop-full")>=0;
            int travel=full?Math.Max(100,(bounds.Width-Width)*2/3):92;
            if(full){
                for(int n=0;n<15&&!ClearDesktop(Screen.FromControl(this).Bounds);n++){
                    if(n==0)System.IO.File.WriteAllText(System.IO.Path.Combine(folder,"background.txt"),cover);
                    if(IsDisposed||!minimized()||!Visible)return;
                    await Task.Delay(1000);
                }
            }
            for(int i=0;i<5;i++){
                if(!minimized()||IsDisposed||!Visible||pressed)return;
                Location=new Point(bounds.Right-Width-8-(i<2?travel:0),bounds.Bottom-Height);
                KeepAbove(true);
                string[] steps={"patrol","walk","desk","speaking","return"};
                string[] states={"idle 0 stay 1","acting 0 walk 1","thinking 0 stay 1","speaking 0.8 stay 1","idle 0 stay -1"};
                if(i==1)Scene("alert");
                if(i==2)Scene("sit");
                if(i==4)Scene("dismiss");
                core.PostWebMessageAsString(states[i]);
                if(i==1){
                    for(int step=1;step<=20;step++){
                        await Task.Delay(36);
                        if(IsDisposed||!minimized())return;
                        Left=bounds.Right-Width-8-travel+step*travel/40;
                    }
                }else await Task.Delay(i==2?3300:2500);
                if(!minimized()||IsDisposed||!Visible||pressed)return;
                // Capture only the bottom-right desktop area, never other monitors.
                System.IO.File.AppendAllText(System.IO.Path.Combine(folder,"overlay-check.txt"),
                    steps[i]+" minimized="+minimized()+" topmost="+((GetWindowLong(Handle,-20)&8)!=0)+
                    " visible="+(Visible&&!IsIconic(Handle))+" covered="+Covered()+" focused="+(GetForegroundWindow()==Handle)+
                    " position="+Left+","+Top+" size="+Width+"x"+Height+Environment.NewLine);
                var area=Screen.FromControl(this).Bounds;
                int w=Math.Min(area.Width,Width+198),h=Math.Min(area.Height,Height+122);
                using(var output=System.IO.File.Create(System.IO.Path.Combine(folder,steps[i]+"-overlay.png")))
                    await core.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,output);
                if(!minimized()||IsDisposed||!Visible||pressed)return;
                if(full){
                    string path=System.IO.Path.Combine(folder,steps[i]+".png");
                    FullFrame(path);
                    if(!System.IO.File.Exists(path))System.IO.File.WriteAllText(System.IO.Path.Combine(folder,"background.txt"),cover);
                    if(i==1)for(int step=21;step<=40;step++){
                        await Task.Delay(36);
                        if(IsDisposed||!minimized())return;
                        Left=bounds.Right-Width-8-travel+step*travel/40;
                    }
                    continue;
                }
                if(!ClearDesktop(new Rectangle(area.Right-w,area.Bottom-h,w,h))){
                    System.IO.File.WriteAllText(System.IO.Path.Combine(folder,"status.txt"),"Desktop area covered");
                    continue;
                }
                using(var bitmap=new Bitmap(w,h)){
                    using(var g=Graphics.FromImage(bitmap))g.CopyFromScreen(area.Right-w,area.Bottom-h,0,0,bitmap.Size,CopyPixelOperation.SourceCopy);
                    bitmap.Save(System.IO.Path.Combine(folder,steps[i]+".png"),System.Drawing.Imaging.ImageFormat.Png);
                }
            }
        }catch(Exception e){Console.WriteLine(e.GetType().Name);}
        finally{
            touring=false;
            if(!IsDisposed){zoom=prevZoom;Bounds=old;Scene("dismiss");Push(signal);rest=80;Status("ready");}
        }
    }
    public void Badge(string name){
        if(!Regex.IsMatch(name,@"^[a-z]{2,10}$")||!ready||!Visible||view.IsDisposed)return;
        try{view.CoreWebView2.PostWebMessageAsString("badge "+name);}catch(InvalidOperationException){}
    }
    public void Work(string raw){
        if(touring)return;
        int id;if(!Int32.TryParse(raw,out id)||id<0)return;
        if(id==0){if(jobId!=0)finishWork=DateTime.UtcNow;return;}
        if(jobId==0){patrol=Location;docked=false;}
        jobId=id;finishWork=DateTime.MaxValue;minimumWork=DateTime.UtcNow.AddSeconds(3.4);
        Scene(docked?"again":"alert");
    }
    void EndWork(bool restore){
        if(jobId==0)return;
        jobId=0;docked=false;Scene("dismiss");goal=Point.Empty;rest=60;Moving(false);
        if(restore && Screen.FromPoint(patrol).WorkingArea.Contains(new Rectangle(patrol,Size)))Location=patrol;
    }
    Point goal;
    bool moving;
    void Moving(bool yes){if(moving!=yes){moving=yes;Push(signal);}}
    double zoom=1;
    bool started,ready;
    string signal="idle 0";
    protected override bool ShowWithoutActivation {get{return true;}}
    protected override CreateParams CreateParams{
        get{var p=base.CreateParams;p.ExStyle|=0x08080080;return p;}
    }
    public HoloForm(){
        FormBorderStyle=FormBorderStyle.None;ShowInTaskbar=false;TopMost=true;
        StartPosition=FormStartPosition.Manual;
        Text="Astra OS · Голограмма";
        BackColor=TransparencyKey=Color.Black;
        Controls.Add(view);
        ResizeAvatar("100");
        tick.Tick+=delegate{
            if(touring)return;
            if(beforeGame.HasValue){
                int ex=GetWindowLong(Handle,-20);
                if((ex&32)==0)SetWindowLong(Handle,-20,ex|32);
                if(jobId!=0){
                    if(!docked){docked=true;Moving(false);Scene("sit");}
                    if(DateTime.UtcNow>=minimumWork && DateTime.UtcNow>=finishWork)EndWork(false);
                }
                return;
            }
            bool left=(Control.MouseButtons&MouseButtons.Left)!=0;
            bool down=left&&!lastLeft;lastLeft=left;
            if(pressed){Drag(Cursor.Position,left);return;}
            Point pt=PointToClient(Cursor.Position);
            double y=(double)pt.Y/Height;
            bool hit=y>.045 && y<.994 && Math.Abs(pt.X-Width*.5)<Width*(y<.2?.13:y<.55?.184:y>.92?.16:.125);
            if(stencil!=null&&ClientRectangle.Contains(pt)){
                var cellX=pt.X*32/Width;var cellY=pt.Y*48/Height;
                hit=stencil[cellY*32+cellX]=='1'||(cellY>=44&&cellX>=10&&cellX<=21)||
                    (y>.13&&y<.82&&Math.Abs(pt.X-Width*.50)<Width*.07);
            }
            bool inside=ClientRectangle.Contains(pt)&&Editable;
            if(ready && inside!=hover){
                hover=inside;
                try{view.CoreWebView2.PostWebMessageAsString(hover?"handles":"clear-handles");}catch(InvalidOperationException){}
            }
            bool handle=y>.905 && pt.X>=Width*.65 && pt.X<=Width*.81;
            // Same centre and radius as the circular control in overlay.css.
            double bx=pt.X-.86*Width,by=pt.Y-.19*Height;
            bool patrolButton=inside && bx*bx+by*by<=.07*.07*Width*Width;
            hit=inside&&(hit||handle||patrolButton);
            int style=GetWindowLong(Handle,-20);
            int next=!hit ? style|32 : style&~32;
            if(style!=next)SetWindowLong(Handle,-20,next);
            if(patrolButton&&down)return;
            if(!patrolButton&&hit&&down&&style==next){guideCheck=null;BeginDrag(y>.905);return;}
            if(guideCheck!=null){
                if(jobId!=0 || DateTime.UtcNow>=showUntil || !guideCheck()){guideCheck=null;Moving(false);rest=40;}
                else {
                    var gx=guideDest.X-Left;var gy=guideDest.Y-Top;
                    if(Math.Abs(gx)+Math.Abs(gy)>7){
                        direction=Math.Sign(gx);Moving(true);
                        Location=new Point(Left+(int)Math.Round(gx*.16),Top+(int)Math.Round(gy*.16));
                    }else{Location=guideDest;Moving(false);}
                    return;
                }
            }
            if(jobId!=0){
                var now=DateTime.UtcNow;
                var rect=Screen.FromControl(this).WorkingArea;
                var dest=docked?Location:DockAt(rect,Size).Location;
                var remain=dest.X-Left;
                if(Math.Abs(remain)+Math.Abs(dest.Y-Top)>6){
                    direction=Math.Sign(remain);Moving(true);
                    Location=new Point(Left+(int)Math.Round(remain*.16),Top+(int)Math.Round((dest.Y-Top)*.16));
                }else if(!docked){
                    Location=dest;Moving(false);docked=true;Scene("sit");
                    minimumWork=now.AddSeconds(2.6);
                }
                if(now>=minimumWork && now>=finishWork)EndWork(true);
                return;
            }
            if(!Walk||mode=="talk"||ClientRectangle.Contains(pt)||rest-->0){Moving(false);return;}
            var area=Screen.FromControl(this).WorkingArea;
            if(goal.IsEmpty || !area.Contains(new Rectangle(goal,Size))){
                goal=new Point(random.Next(area.Left,Math.Max(area.Left+1,area.Right-Width)),random.Next(area.Top,Math.Max(area.Top+1,area.Bottom-Height)));
            }
            int dx=goal.X-Left,dy=goal.Y-Top;
            double dist=Math.Sqrt(dx*dx+dy*dy);
            if(dist<8){rest=random.Next(300,1200);goal=Point.Empty;Moving(false);return;}
            direction=Math.Sign(dx);Moving(true);
            var speed=Math.Max(1.5,Height/164.0)*Math.Min(1,.38+dist/82);
            Location=new Point(Left+(int)Math.Round(speed*dx/dist),Top+(int)Math.Round(speed*dy/dist));
        };
        VisibleChanged+=delegate{tick.Enabled=Visible;KeepAbove(true);Push(signal);Mode(mode);};
        FormClosed+=delegate{SavePosition();tick.Dispose();};
    }
    public void ResizeAvatar(string value){
        int n;
        if(!Int32.TryParse(value,out n))return;
        zoom=Math.Min(3,Math.Max(.5,n/100.0));
        var bounds=IsHandleCreated?Screen.FromControl(this).WorkingArea:Screen.PrimaryScreen.WorkingArea;
        var size=AvatarSize(bounds);
        int h=size.Height,w=size.Width;
        int x=ready?Math.Min(bounds.Right-w,Math.Max(bounds.Left,Left+(Width-w)/2)):bounds.Right-w-8;
        int y=ready?Math.Min(bounds.Bottom-h,Math.Max(bounds.Top,Bottom-h)):bounds.Bottom-h;
        Bounds=Fit(bounds,new Rectangle(x,y,w,h));
        goal=Point.Empty;
    }
    public void Push(string value){
        signal=value;
        if(touring)return;
        if(ready && Visible && !view.IsDisposed)try{view.CoreWebView2.PostWebMessageAsString(signal+" "+(moving?"walk":"stay")+" "+direction);}catch(InvalidOperationException){}
    }
    public async void LoadPage(CoreWebView2Environment env,string origin){
        if(started)return;started=true;
        try{
            await view.EnsureCoreWebView2Async(env);
            var core=view.CoreWebView2;
            ChatWindow.MapSprite(core);var url="https://astra.local/astra_gideon_3d_overlay.html";
            core.Settings.AreDefaultContextMenusEnabled=false;
            core.Settings.IsZoomControlEnabled=false;
            core.Settings.IsStatusBarEnabled=false;
            core.NavigationStarting+=(s,e)=>{if(e.Uri!=url)e.Cancel=true;};
            core.NewWindowRequested+=(s,e)=>{e.Handled=true;};
            core.WebMessageReceived+=(s,e)=>{
                if(e.Source!=url)return;
                string msg=e.TryGetWebMessageAsString();
                if(msg.StartsWith("mask ")&&msg.Length==1541){stencil=msg.Substring(5);return;}
                if(Editable && (msg=="drag"||msg=="stretch") && (Control.MouseButtons&MouseButtons.Left)!=0){
                    lastLeft=true;BeginDrag(msg=="stretch");
                }
                if(Editable && (msg=="grow"||msg=="shrink")){
                    int n=Math.Max(50,Math.Min(200,(int)Math.Round(zoom*100)+(msg=="grow"?10:-10)));
                    ResizeAvatar(n.ToString());SavePosition();Changed("size "+n);
                }
                if(msg=="chat"&&!PassAll)OpenChat();
                if(msg=="talk"&&!PassAll)Talk();
                if(msg=="patrol"&&Editable&&Patrol!=null)Patrol();
                if(msg=="ready"||msg=="fallback"||msg=="procedural"){ready=true;Push(signal);Mode(mode);Status(msg);if(jobId!=0)Scene(docked?"sit":"alert");}
            };
            core.Navigate(url);
        }catch(Exception){if(!IsDisposed){Hide();Status("error");}}
    }
}

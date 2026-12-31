using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;
using System.Runtime.InteropServices;
using System.Windows.Automation;

// One explicit command, one UIA Button.Invoke. This route never selects a
// previous window, sends keys, moves the pointer, captures pixels or retries.
internal static class ButtonPolicy125 {
    internal sealed class Refusal:Exception {
        internal readonly string State;
        internal Refusal(string state,string why):base(why){State=state;}
    }
    internal static Refusal Manual(){
        return new Refusal("PERMISSION_REQUIRED","Для этого окна или действия нужно ручное управление.");
    }
    internal static Refusal Changed(){
        return new Refusal("FAILED","Окно или кнопка изменились. Нажатие отменено.");
    }
    static string Key(string value){
        if(String.IsNullOrWhiteSpace(value)||value.Length>120||Regex.IsMatch(value,@"[\p{C}]"))return "";
        return Regex.Replace(value.Trim(),@"\s+"," ").ToLowerInvariant().Replace('ё','е');
    }
    // Positive list: an arbitrary button caption is not authority to commit
    // changes. In particular OK, Yes, Continue, Run and Confirm are excluded.
    static readonly HashSet<string> Simple=new HashSet<string>(new[]{
        "пауза","воспроизвести","воспроизведение","стоп","пуск","предыдущий трек","следующий трек",
        "назад","вперед","поиск","найти","найти далее","показать еще","подробнее","справка",
        "увеличить масштаб","уменьшить масштаб","во весь экран","полный экран",
        "відтворити","відтворення","зупинити","попередній трек","наступний трек","вперед",
        "пошук","знайти","знайти далі","показати ще","докладніше","довідка","на весь екран",
        "play","pause","stop","next track","previous track","back","forward","search","find",
        "find next","show more","details","help","zoom in","zoom out","full screen","fullscreen"
    },StringComparer.Ordinal);
    internal static string Command(string text,string label){
        string key=Key(label),command=Key(text);
        if(!Simple.Contains(key))throw Manual();
        if(command!="нажми кнопку "+key && command!="натисни кнопку "+key && command!="click button "+key)
            throw new Refusal("NEEDS_CLARIFICATION","Назови кнопку в активном окне явной командой.");
        return key;
    }
    internal static bool Trusted(string source){
        const string page="https://astra.local/index.html";
        return source==page||source!=null&&source.StartsWith(page+"#",StringComparison.Ordinal);
    }
    static readonly Regex Sensitive=new Regex(
        @"парол|секрет|приватн.{0,8}ключ|вход\b|войти|войти в|вхід|увійти|авторизац|регистрац|реєстрац|учетн|обліков|аккаунт|код подтверж|підтвердж|подтвер|безопасност|безпек|капч|платеж|платіж|оплат|сплат|кошелек|гаманець|банк|покупк|купить|придбати|оформить заказ|перевод средств|номер карт|подписк|підписк|доступ к|администратор|адміністратор|установка программ|установщик|удаление|видалення|форматирование|завершение работы|"+
        @"sign[\s_-]?in|log[\s_-]?in|password|passkey|credential|captcha|account|verification|authenticat|authoriz|oauth|security|privacy|payment|checkout|invoice|wallet|purchase|banking|billing|credit card|card number|pay now|subscribe|administra|elevat|install(er|ation)|uninstall|deletion|format disk|shutdown|api[ _-]?key|\b(?:pin|otp|mfa|2fa|cvv|cvc|uac)\b",
        RegexOptions.IgnoreCase|RegexOptions.CultureInvariant);
    internal static bool SafeHost(string app,string title,string cls){
        if(String.IsNullOrWhiteSpace(app)||String.IsNullOrWhiteSpace(title)||String.IsNullOrWhiteSpace(cls)
           ||title.Length>=1023||Sensitive.IsMatch(app+" "+title))return false;
        return !Regex.IsMatch(app,@"^(?:AstraOS|explorer|ShellExperienceHost|StartMenuExperienceHost|ApplicationFrameHost|SystemSettings|SearchHost|TextInputHost|LockApp|Taskmgr|Consent|LogonUI|Winlogon|CredentialUIBroker|SecurityHealthSystray|SecHealthUI|mmc|regedit|cmd|powershell|pwsh|conhost|WindowsTerminal|rundll32|mshta|msiexec|chrome|chromium|firefox|opera|opera_gx|brave|vivaldi|msedge(?:webview2)?|iexplore|browser|yandex|TorBrowser|KeePass\w*|Bitwarden|1Password|LastPass|mstsc|AnyDesk|TeamViewer)$",RegexOptions.IgnoreCase)
            &&!Regex.IsMatch(cls,@"^(?:#\d+|Progman|WorkerW|Shell_TrayWnd|Shell_SecondaryTrayWnd|CabinetWClass|Chrome_WidgetWin.*|MozillaWindowClass|IEFrame|ConsoleWindowClass|Windows\.UI\.Core\.CoreWindow)$",RegexOptions.IgnoreCase);
    }
    internal sealed class Row {
        internal string Name,Id;
        internal bool Button,Enabled,Password,Foreign;
        internal AutomationElement Element;
    }
    internal static Row Choose(IEnumerable<Row> visible,string key){
        Row selected=null;
        int matches=0;
        foreach(var row in visible){
            if(row.Password||Sensitive.IsMatch(row.Name??""))throw Manual();
            if(!row.Button||Key(row.Name)!=key)continue;
            matches++;selected=row;
        }
        if(matches>1)throw new Refusal("NEEDS_CLARIFICATION","Вижу несколько кнопок с таким названием. Оставь одну видимой.");
        if(matches==0)throw new Refusal("FAILED","В активном окне нет видимой кнопки с таким названием.");
        if(selected.Foreign||String.IsNullOrEmpty(selected.Id))throw Manual();
        if(!selected.Enabled)throw new Refusal("FAILED","Кнопка сейчас недоступна.");
        return selected;
    }
    // The test seam uses the same two independent snapshots and authorization
    // checks as the live provider. No point coordinates are accepted.
    internal static void Execute(string key,Func<bool> current,Func<IEnumerable<Row>> scan,
                                 Func<Row,Row,Action> prepare,Func<bool> commit){
        if(!Simple.Contains(key))throw Manual();
        if(!current())throw Changed();
        var a=Choose(scan(),key);
        if(!current())throw Changed();
        var b=Choose(scan(),key);
        if(a.Id!=b.Id||a.Name!=b.Name||!current())throw Changed();
        var invoke=prepare(a,b);
        if(invoke==null)throw new Refusal("FAILED","Кнопка не поддерживает стандартное нажатие Windows.");
        if(!current()||!commit())throw Changed();
        invoke();
    }
}

internal sealed partial class ChatWindow {
    [DllImport("user32.dll",EntryPoint="GetWindow")]
    static extern IntPtr OwnerWindow125(IntPtr window,uint command);

    bool PermitButton125(){
        return !IsDisposed&&!Disposing&&entered&&full&&pc118&&accepted118&&!paused118&&
            !confirming&&!userControl&&parent113==null&&(child113==null||!child113.userControl)&&
            chat!=null&&chat.CoreWebView2!=null&&ButtonPolicy125.Trusted(chat.CoreWebView2.Source);
    }
    static TargetWindow ButtonWindow125(IntPtr hwnd){
        int pid;GetWindowThreadProcessId(hwnd,out pid);
        if(hwnd==IntPtr.Zero||pid<=0||pid==Process.GetCurrentProcess().Id)
            throw new ButtonPolicy125.Refusal("NEEDS_CLARIFICATION","Переключись в нужное приложение и повтори команду голосом.");
        using(var p=Process.GetProcessById(pid)){
            string title=TitleOf(hwnd),name=p.ProcessName;
            var cls=new StringBuilder(256);
            if(GetClassName(hwnd,cls,cls.Capacity)==0||OwnerWindow125(hwnd,4)!=IntPtr.Zero||
               !Eligible(name,title)||!ButtonPolicy125.SafeHost(name,title,cls.ToString()))throw ButtonPolicy125.Manual();
            return new TargetWindow{Handle=hwnd,Id=pid,Name=name,Title=title,Birth=p.StartTime.Ticks};
        }
    }
    static IEnumerable<ButtonPolicy125.Row> Buttons125(TargetWindow w){
        var root=AutomationElement.FromHandle(w.Handle);
        if(root==null||root.Current.ProcessId!=w.Id||root.Current.IsPassword)throw ButtonPolicy125.Manual();
        var cond=new AndCondition(new PropertyCondition(AutomationElement.IsOffscreenProperty,false),
            new OrCondition(new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.Button),
                new PropertyCondition(AutomationElement.IsPasswordProperty,true),
                new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.Text),
                new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.Hyperlink),
                new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.Window)));
        var cache=new CacheRequest();
        foreach(var prop in new[]{AutomationElement.ControlTypeProperty,AutomationElement.IsPasswordProperty,
                AutomationElement.IsEnabledProperty,AutomationElement.NameProperty,AutomationElement.ProcessIdProperty})
            cache.Add(prop);
        AutomationElementCollection items;
        using(cache.Activate())items=root.FindAll(TreeScope.Descendants,cond);
        if(items.Count>512)throw new ButtonPolicy125.Refusal("FAILED","Слишком много элементов в окне. Открой нужную панель отдельно.");
        foreach(AutomationElement e in items){
            var info=e.Cached;
            if(info.ControlType==ControlType.Window)throw ButtonPolicy125.Manual();
            if(info.IsPassword){
                yield return new ButtonPolicy125.Row{Password=info.IsPassword};
                yield break;
            }
            bool button=info.ControlType==ControlType.Button;
            yield return new ButtonPolicy125.Row{Name=info.Name,Button=button,Enabled=info.IsEnabled,
                Foreign=info.ProcessId!=w.Id,Id=button?String.Join(".",e.GetRuntimeId()):null,Element=e};
        }
    }
    static Action PrepareButton125(ButtonPolicy125.Row first,ButtonPolicy125.Row last){
        var el=last.Element;
        if(!Automation.Compare(first.Element,el)||el.Current.IsOffscreen||el.Current.IsPassword||
           !el.Current.IsEnabled||el.Current.Name!=last.Name||el.Current.ControlType!=ControlType.Button||
           el.Current.BoundingRectangle.IsEmpty)throw ButtonPolicy125.Changed();
        object pattern;
        if(!el.TryGetCurrentPattern(InvokePattern.Pattern,out pattern))return null;
        return ((InvokePattern)pattern).Invoke;
    }
    async void NativeButton125(Dictionary<string,object> req){
        object id,raw,label;
        if(!req.TryGetValue("i",out id)||!(id is int)&&!(id is long))return;
        Action<string,string> reply=(state,message)=>{
            if(!IsDisposed&&!Disposing)Notify("reply",wire.Serialize(new {i=id,state,message}));
        };
        bool release=false;
        int ticket=0; // 0 searching, 1 UI invocation started, 2 search expired.
        try{
            if(!PermitButton125()||!req.TryGetValue("text",out raw)||!req.TryGetValue("label",out label))
                throw ButtonPolicy125.Manual();
            var key=ButtonPolicy125.Command(raw as string,label as string);
            if(invoking)throw new ButtonPolicy125.Refusal("FAILED","Дождись завершения предыдущего нажатия.");
            invoking=release=true;
            var handle=GetForegroundWindow();
            var clock=Stopwatch.StartNew();
            var task=Task.Run(delegate{
                var win=ButtonWindow125(handle);
                Func<bool> current=()=>clock.ElapsedMilliseconds<3000&&GetForegroundWindow()==handle&&
                    !IsIconic(handle)&&Enabled118(handle)&&win.Current()&&OwnerWindow125(handle,4)==IntPtr.Zero;
                ButtonPolicy125.Execute(key,current,()=>Buttons125(win),PrepareButton125,delegate{
                    // WebView2 state must be read on its own UI thread.
                    return (bool)Invoke(new Func<bool>(PermitButton125)) && current() &&
                           Interlocked.CompareExchange(ref ticket,1,0)==0;
                });
            });
            if(await Task.WhenAny(task,Task.Delay(3200))!=task){
                bool sent=Interlocked.CompareExchange(ref ticket,2,0)==1;
                reply("FAILED",sent?"Окно не подтвердило нажатие. Проверь результат вручную.":"Окно не ответило вовремя. Нажатие отменено.");
                // A slow provider must not receive another call while this one
                // is still live. The expired ticket cannot invoke anything.
                try{await task;}catch{}
                return;
            }
            await task;
            reply("INVOKED","Передала нажатие кнопки активному окну. Результат в приложении не проверен.");
        }catch(ButtonPolicy125.Refusal e){reply(e.State,e.Message);}
        catch(Exception){reply("FAILED",ticket==1?"Нажатие не подтверждено. Проверь результат вручную.":"Не удалось проверить кнопку в активном окне.");}
        finally{if(release)invoking=false;}
    }
}

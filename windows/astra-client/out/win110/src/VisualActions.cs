using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Windows.Automation;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;

internal sealed partial class ChatWindow
{
    // Restrict browser actions to rendered controls in the foreground document.
    // Never use coordinates returned by a neural model as click targets.
    [System.Runtime.InteropServices.DllImport("user32.dll",EntryPoint="PrintWindow")]
    static extern bool RenderWindow(IntPtr window,IntPtr dc,uint flags);
    static Bitmap BrowserPixels(TargetWindow win,Rectangle bounds){
        if(bounds.Width<=0||bounds.Height<=0||(long)bounds.Width*bounds.Height>18000000)
            throw new Exception("Окно слишком большое или свёрнуто.");
        var image=new Bitmap(bounds.Width,bounds.Height);
        try{
            using(var g=Graphics.FromImage(image)){
                var dc=g.GetHdc();
                try{if(!RenderWindow(win.Handle,dc,2))throw new Exception("Не удалось получить изображение окна.");}
                finally{g.ReleaseHdc(dc);}
            }
            return image;
        }catch{image.Dispose();throw;}
    }
    static AutomationElement VisibleButton(TargetWindow win,string mode,string key){
        var previous=SetThreadDpiAwarenessContext(new IntPtr(-4));
        try{return VisibleButtonPhysical(win,mode,key);}
        finally{if(previous!=IntPtr.Zero)SetThreadDpiAwarenessContext(previous);}
    }
    static AutomationElement VisibleButtonPhysical(TargetWindow win,string mode,string key){
        if(!win.Current()||GetForegroundWindow()!=win.Handle)throw new Exception("Окно сменилось.");
        var root=AutomationElement.FromHandle(win.Handle);
        var docs=root.FindAll(TreeScope.Descendants,new AndCondition(
            new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.Document),
            new PropertyCondition(AutomationElement.IsOffscreenProperty,false)));
        // Opera also exposes its sidebar and start panel as web documents.
        AutomationElement doc=null;
        double largest=0;
        foreach(AutomationElement candidate in docs){
            var box=candidate.Current.BoundingRectangle;
            if(box.IsEmpty||box.Width<100||box.Height<70)continue;
            double area=box.Width*box.Height;
            if(area>largest){doc=candidate;largest=area;}
        }
        if(doc==null)throw new Exception("Браузер пока не показывает содержимое вкладки.");
        var cond=new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.Button);
        var cache=new CacheRequest();
        cache.Add(AutomationElement.NameProperty);cache.Add(AutomationElement.BoundingRectangleProperty);
        cache.Add(AutomationElement.IsPasswordProperty);
        AutomationElementCollection buttons;
        using(cache.Activate())buttons=doc.FindAll(TreeScope.Descendants,cond);
        if(buttons.Count>350)throw new Exception("Слишком много кнопок. Уточни страницу.");
        var bounds=root.Current.BoundingRectangle;
        var origin=new Rectangle((int)bounds.X,(int)bounds.Y,(int)bounds.Width,(int)bounds.Height);
        var pageBounds=doc.Current.BoundingRectangle;
        AutomationElement found=null;
        using(var bmp=mode=="color"?BrowserPixels(win,origin):null){
            foreach(AutomationElement el in buttons){
                var name=el.Cached.Name.Trim();
                if(el.Cached.IsPassword||name.Length==0)continue;
                var r=el.Cached.BoundingRectangle;
                if(r.IsEmpty||r.Width<6||r.Height<6)continue;
                if(!pageBounds.Contains(r.X+r.Width/2,r.Y+r.Height/2))continue;
                if(mode=="label"?!String.Equals(name.ToLowerInvariant().Replace('ё','е'),key,StringComparison.Ordinal):
                    !HasColor(bmp,new Rectangle((int)r.X-origin.X,(int)r.Y-origin.Y,(int)r.Width,(int)r.Height),key))continue;
                if(el.Current.IsOffscreen||!el.Current.IsEnabled)continue;
                // InvokePattern targets the actual browser control, even under a
                // floating window. Never send a mouse click to the desktop.
                if(found!=null)throw new Exception("Вижу несколько кнопок. Уточни надпись.");
                found=el;
            }
        }
        if(found==null)throw new Exception("Не вижу такую кнопку в текущей вкладке.");
        return found;
    }
    async void BrowserButton(string value){
        if(invoking||confirming)return;
        var m=Regex.Match(value,@"\A(Opera|Chrome|Edge|Firefox|Current) (see|press) (color|label) ([\p{L}\d +().,!?-]{1,60})\z");
        if(!m.Success){Notify("appstatus","Уточни надпись кнопки.");return;}
        var app=m.Groups[1].Value;var mode=m.Groups[3].Value;var key=m.Groups[4].Value;
        invoking=true;
        try{
            if(app=="Current"){
                RememberBrowser();
                if(m.Groups[2].Value!="see")throw new Exception("Уточни браузер.");
                foreach(string target in new[]{"Opera","Chrome","Edge","Firefox"}){
                    if(lastBrowser!=IntPtr.Zero && WindowsFor(target).Exists(w=>w.Handle==lastBrowser && w.Current())){app=target;break;}
                }
                if(app=="Current")throw new Exception("Не вижу активного браузера. Назови его.");
            }
            if(!await FocusForShot(app))throw new Exception("Не удалось выбрать активное окно "+app+".");
            var handle=GetForegroundWindow();
            var win=WindowsFor(app).Find(w=>w.Handle==handle);
            if(win==null||!win.Current()||PublicTitle(win.Title)=="")throw new Exception("Нет доступной вкладки.");
            var task=Task.Run(()=>VisibleButton(win,mode,key));
            if(await Task.WhenAny(task,Task.Delay(3200))!=task)throw new Exception("Браузер не ответил вовремя. Ничего не нажала.");
            var button=await task;
            var name=button.Cached.Name.Trim();
            if(!SafeLabel(name))throw new Exception("Эту кнопку нужно проверить вручную.");
            if(m.Groups[2].Value=="see"){
                var location=button.Cached.BoundingRectangle;
                if(!win.Current() || GetForegroundWindow()!=handle || button.Current.IsOffscreen ||
                    location!=button.Current.BoundingRectangle)throw new Exception("Окно или кнопка изменились.");
                if(guide!=null)guide.Approach(new Rectangle((int)location.Left,(int)location.Top,(int)location.Width,(int)location.Height),
                    ()=>GetForegroundWindow()==handle && win.Current());
                Notify("activeview","Вижу кнопку «"+name+"» в "+app+".");return;
            }
            if(!Regex.IsMatch(name,@"\A(показать|подробнее|показать ещё|показать еще|далее|назад|вперед|вперёд|поиск|найти|воспроизвести|пауза|следующая|предыдущая|увеличить|уменьшить|play|pause|search|show more|next|previous|back|more)\z",RegexOptions.IgnoreCase)){
                if(MessageBox.Show(this,"Нажать «"+name+"» в "+app+"?","Проверить действие",MessageBoxButtons.YesNo,
                        MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)!=DialogResult.Yes)throw new Exception("Нажатие отменено.");
                if(!await FocusForShot(app))throw new Exception("Окно сменилось.");
            }
            // Name-based invocation can validate the original UIA element directly.
            // For a colour match, recapture to guard against a paint/layout change.
            var check=Task.Run(()=>mode=="label"?button:VisibleButton(win,mode,key));
            if(await Task.WhenAny(check,Task.Delay(2200))!=check)throw new Exception("Кнопка не ответила.");
            var verified=await check;
            object pattern;
            if(!Automation.Compare(button,verified)||verified.Current.Name.Trim()!=name||
               verified.Current.IsOffscreen||!verified.Current.IsEnabled||verified.Current.IsPassword||
               verified.Current.BoundingRectangle!=button.Cached.BoundingRectangle||
               !verified.TryGetCurrentPattern(InvokePattern.Pattern,out pattern)||!win.Current()||GetForegroundWindow()!=handle)
                throw new Exception("Кнопка или окно изменились. Ничего не нажала.");
            ((InvokePattern)pattern).Invoke();
            Notify("appstatus","Нажала «"+name+"» в "+app+".");
        }catch(Exception e){Notify("appstatus",e.GetType()==typeof(Exception)?e.Message:"Проверь, видна ли кнопка в браузере.");}
        finally{invoking=false;}
    }
    static bool HasColor(Bitmap frame,Rectangle r,string hue)
    {
        if(r.Width<12 || r.Height<10 || !new Rectangle(0,0,frame.Width,frame.Height).Contains(r))return false;
        int hits=0;
        for(int x=1;x<10;x++)
        for(int y=1;y<6;y++){
            var c=frame.GetPixel(r.X+x*r.Width/10,r.Y+y*r.Height/6);
            float h=c.GetHue();
            if(c.GetSaturation()<.32 || c.GetBrightness()<.12 || c.GetBrightness()>.86)continue;
            if((hue=="green" && h>=82 && h<=162) || (hue=="red" && (h<=15 || h>=345)) ||
                (hue=="blue" && h>=195 && h<=252) || (hue=="yellow" && h>=41 && h<=68))hits++;
        }
        return hits>=23;
    }
    const string ColorBoxes=@"(()=>{
        if(document.querySelector('input[type=password],input[autocomplete=one-time-code]'))return [];
        const boxes=[];
        for(const el of document.querySelectorAll('button,[role=button],input[type=button],input[type=submit]')){
          if(el.matches(':disabled,[aria-disabled=true]')||el.closest('[inert]'))continue;
          const r=el.getBoundingClientRect();
          if(r.width<12||r.height<10||r.left<0||r.top<0||r.right>innerWidth||r.bottom>innerHeight||
             !el.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2)))continue;
          const label=(el.getAttribute('aria-label')||el.innerText||el.value||el.title||'').trim().replace(/\s+/g,' ');
          boxes.push({label:label.slice(0,81),x:r.left/innerWidth,y:r.top/innerHeight,w:r.width/innerWidth,h:r.height/innerHeight});
          if(boxes.length>100)return [];
        }return boxes;
    })()";
    public sealed class Box {public string label {get;set;} public double x{get;set;} public double y{get;set;} public double w{get;set;} public double h{get;set;} }
    async Task<string> PageColor(CoreWebView2 web,string hue)
    {
        string url=web.Source;
        if(!requested || busy || !Allowed(url) || !page.Visible || WindowState==FormWindowState.Minimized ||
            Regex.IsMatch(url,@"login|sign.?in|accounts\.|password|checkout|payment|oauth|banking",RegexOptions.IgnoreCase))return "";
        string raw=await web.ExecuteScriptAsync(ColorBoxes);
        var boxes=new System.Web.Script.Serialization.JavaScriptSerializer().Deserialize<Box[]>(raw);
        if(boxes==null || boxes.Length==0)return "";
        using(var stream=new MemoryStream()){
            await web.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,stream);
            if(web!=page.CoreWebView2 || url!=web.Source || busy || raw!=await web.ExecuteScriptAsync(ColorBoxes))return "";
            stream.Position=0;
            using(var bitmap=new Bitmap(stream)){
                string result=null;
                foreach(var b in boxes){
                    var rect=new Rectangle((int)(b.x*bitmap.Width),(int)(b.y*bitmap.Height),(int)(b.w*bitmap.Width),(int)(b.h*bitmap.Height));
                    if(!HasColor(bitmap,rect,hue))continue;
                    if(result!=null)return "";
                    result=b.label;
                }
                return result??"";
            }
        }
    }
    static AutomationElement WindowColor(TargetWindow window,string hue)
    {
        if(!window.Current() || IsIconic(window.Handle))throw new Exception("Покажите выбранное окно.");
        var root=AutomationElement.FromHandle(window.Handle);
        var buttons=root.FindAll(TreeScope.Descendants,new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.Button));
        if(buttons.Count>250)throw new Exception("Слишком много кнопок. Назовите надпись.");
        AutomationElement found=null;
        using(var bmp=VisibleDesktop()){
            var origin=SystemInformation.VirtualScreen;
            foreach(AutomationElement el in buttons){
                if(el.Current.ProcessId!=window.Id || el.Current.IsOffscreen || el.Current.IsPassword || !el.Current.IsEnabled)continue;
                var r=el.Current.BoundingRectangle;
                if(r.IsEmpty || !HasColor(bmp,new Rectangle((int)r.X-origin.X,(int)r.Y-origin.Y,(int)r.Width,(int)r.Height),hue))continue;
                var top=AutomationElement.FromPoint(new System.Windows.Point(r.X+r.Width/2,r.Y+r.Height/2));
                if(!Automation.Compare(el,top))continue;
                if(found!=null)throw new Exception("Вижу несколько кнопок такого цвета. Назовите надпись.");
                found=el;
            }
        }
        if(found==null)throw new Exception("Цвет не удалось сопоставить с кнопкой. Назовите надпись.");
        return found;
    }
    async Task ColorAction(string value)
    {
        if(invoking || confirming || !Regex.IsMatch(value,@"\A(page|window) (green|blue|red|yellow)\z"))return;
        string hue=value.Split(' ')[1];
        if(value.StartsWith("window ")&&selected==null){
            var current=WindowsFor("").Find(w=>w.Handle==GetForegroundWindow());
            if(current!=null&&BrowserProcess.IsMatch(current.Name)){
                var name=current.Name.ToLowerInvariant();
                var app=name=="opera"?"Opera":name=="chrome"?"Chrome":name=="msedge"?"Edge":name=="firefox"?"Firefox":"";
                if(app!=""){BrowserButton(app+" press color "+hue);return;}
            }
        }
        if(value.StartsWith("window ")){await PressControl("цвет","",false,hue);return;}
        var web=page.CoreWebView2;
        if(web==null)return;
        var label=await PageColor(web,hue);
        if(web!=page.CoreWebView2 || !SafeLabel(label) || label.Length>60){
            Notify("appstatus","Не вижу одной доступной кнопки этого цвета. Скажите её название.");return;
        }
        await PressButton(web,label,hue);
    }
    static bool SafeLabel(string name)
    {
        return !String.IsNullOrWhiteSpace(name) && Regex.IsMatch(name,@"\A[\p{L}\d +().,!?-]{1,80}\z") &&
            !Regex.IsMatch(name,@"войти|парол|вход|защит|конфиденц|разреш|безопасност|настройк|sign in|log in|password|accept|allow|security|privacy|оплат|подтвер|авториз|удал|купить|оформить|delete|purchase|payment|submit|send|отправ|install|установ|подпис|approve|соглас|опублик",RegexOptions.IgnoreCase);
    }
    static AutomationElement EmptyEditor(TargetWindow window,string expected)
    {
        if(!window.Current())throw new Exception("Окно изменилось.");
        var root=AutomationElement.FromHandle(window.Handle);
        var edits=root.FindAll(TreeScope.Descendants,new OrCondition(
            new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.Edit),
            new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.Document)));
        AutomationElement found=null;
        foreach(AutomationElement el in edits){
            if(el.Current.IsOffscreen || !el.Current.IsEnabled || el.Current.ProcessId!=window.Id)continue;
            if(el.Current.IsPassword)throw new Exception("Здесь есть поле пароля. Ввод отменён.");
            object pattern;
            if(!el.TryGetCurrentPattern(ValuePattern.Pattern,out pattern))continue;
            var input=(ValuePattern)pattern;
            if(input.Current.IsReadOnly || input.Current.Value!=expected ||
              Regex.IsMatch(el.Current.Name,"адрес|address|поиск|search|парол|password|login|телефон|код|номер|банк|card",RegexOptions.IgnoreCase))continue;
            if(found!=null)throw new Exception("Несколько полей ввода. Оставьте одно доступное поле.");
            found=el;
        }
        if(found==null)throw new Exception("Не нашла подходящего пустого поля. Проверьте окно.");
        return found;
    }
    async Task Compose(string text,bool send)
    {
        if(invoking || confirming || text.Length==0 || text.Length>500 || Regex.IsMatch(text,@"[\p{C}]|парол|код подтверждения|секрет|токен|password|api.?key",RegexOptions.IgnoreCase))return;
        invoking=true;
        try{
            var window=Resolve("");
            if(window==null)return;
            selected=window;
            var first=await Task.Run(()=>EmptyEditor(window,""));
            if(MessageBox.Show(this,"Вставить текст в пустое поле?\n"+window+"\n\n"+text,"Проверить окно и текст",MessageBoxButtons.YesNo,
                MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)!=DialogResult.Yes)return;
            await Task.Run(delegate {
                var field=EmptyEditor(window,"");
                if(!Automation.Compare(first,field) || selected!=window || !window.Current())throw new Exception("Поле изменилось.");
                ((ValuePattern)field.GetCurrentPattern(ValuePattern.Pattern)).SetValue(text);
            });
            if(!send){Notify("appstatus","Текст вставлен. Отправки не было.");return;}
            if(MessageBox.Show(this,"Проверьте адресата в окне. Отправить это сообщение?\n"+window+"\n\n"+text,"Подтвердите отправку",MessageBoxButtons.YesNo,
                MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)!=DialogResult.Yes){Notify("appstatus","Текст оставлен в поле.");return;}
            await Task.Run(delegate {
                var button=MatchControl(window,"отправить",false);
                if(!Automation.Compare(first,EmptyEditor(window,text)) || selected!=window || !window.Current())throw new Exception("Проверьте окно.");
                ((InvokePattern)button.GetCurrentPattern(InvokePattern.Pattern)).Invoke();
            });
            Notify("appstatus","Нажала «Отправить». Доставку проверьте в приложении.");
        }catch(Exception){Notify("appstatus","Не удалось завершить ввод. Проверьте текст и адресата в выбранном окне.");}
        finally{invoking=false;}
    }
}

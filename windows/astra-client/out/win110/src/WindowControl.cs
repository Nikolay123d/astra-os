using System;
using System.Diagnostics;
using System.Text.RegularExpressions;
using System.Windows.Forms;
using System.Windows.Automation;
using System.Threading.Tasks;
using System.Runtime.InteropServices;
using System.Collections.Generic;
using System.Linq;
using System.Text;

// Grants are local, in memory and bound to a specific top-level window and process.
internal sealed partial class ChatWindow
{
    delegate bool WindowVisitor(IntPtr h,IntPtr data);
    [DllImport("user32.dll")] static extern bool EnumWindows(WindowVisitor visitor,IntPtr data);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
    [DllImport("user32.dll")] static extern bool ShowWindowAsync(IntPtr h,int cmd);
    [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h,out int pid);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetWindowText(IntPtr h,StringBuilder text,int size);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetClassName(IntPtr h,StringBuilder text,int size);
    static string TitleOf(IntPtr h){
        var s=new StringBuilder(1024);
        GetWindowText(h,s,s.Capacity);
        return s.ToString();
    }
    static string ProcessLabel(string name){return name.ToLowerInvariant()=="edge"?"msedge":name.ToLowerInvariant();}
    readonly Dictionary<IntPtr,TargetWindow> allowedWindows=new Dictionary<IntPtr,TargetWindow>();
    sealed class TargetWindow
    {
        public IntPtr Handle;
        public int Id;
        public string Name, Title;
        public long Birth;
        public bool Same(TargetWindow other){return other!=null && other.Id==Id && other.Handle==Handle && other.Birth==Birth && other.Name==Name;}
        public override string ToString(){return Name+"   ·   "+Title;}
        public bool Current()
        {
            int pid; GetWindowThreadProcessId(Handle,out pid);
            if(pid!=Id || !IsWindowVisible(Handle))return false;
            using(var p=Process.GetProcessById(Id)){
                return p.StartTime.Ticks==Birth && p.ProcessName==Name && TitleOf(Handle)==Title && Eligible(Name,Title);
            }
        }
    }
    TargetWindow selected;
    bool invoking;
    static bool Eligible(string name,string title)
    {
        return !String.IsNullOrWhiteSpace(title) && !Regex.IsMatch(name+" "+title,
            @"cmd\.exe|^(cmd|pwsh|regedit|mmc|mshta|rundll32|credentialui|conhost|wt|wscript|cscript|SystemSettings)\s|powershell|terminal|codex|chatgpt|agentchat|password|keeper|lastpass|bitwarden|keepass|authenticat|security|sign.in|log.in|defender|антивирус|безопасност|конфиденциальност|вход в|парол|настройки|параметры",
            RegexOptions.IgnoreCase);
    }
    static List<TargetWindow> WindowsFor(string app)
    {
        var result=new List<TargetWindow>();
        int self=Process.GetCurrentProcess().Id;
        EnumWindows(delegate(IntPtr h,IntPtr unused){
            try{
                if(!IsWindowVisible(h))return true;
                int pid;GetWindowThreadProcessId(h,out pid);
                if(pid==self)return true;
                string title=TitleOf(h);
                if(String.IsNullOrWhiteSpace(title))return true;
                using(var p=Process.GetProcessById(pid)){
                    string name=p.ProcessName;
                    if(!Eligible(name,title))return true;
                    if(app!="" && ProcessLabel(app)!=name.ToLowerInvariant())return true;
                    var cls=new StringBuilder(128);GetClassName(h,cls,cls.Capacity);
                    if(cls.ToString()=="#32770" || (name.Equals("explorer",StringComparison.OrdinalIgnoreCase) && cls.ToString()!="CabinetWClass"))return true;
                    result.Add(new TargetWindow {Handle=h,Id=pid,Name=name,Title=title,Birth=p.StartTime.Ticks});
                }
            }catch(Exception){}
            return true;
        },IntPtr.Zero);
        return result;
    }
    async Task<bool> FocusForShot(string name){
        if(!Regex.IsMatch(name,@"\A(?:Opera|Chrome|Edge|Firefox|notepad|explorer|telegram|hl|cs2)\z"))return false;
        var windows=WindowsFor(name);
        var active=windows.FirstOrDefault(w=>w.Handle==GetForegroundWindow());
        var target=active ?? (windows.Count==1 ? windows[0] : null);
        if(target==null || !target.Current())return false;
        if(active==null){
            if(IsIconic(target.Handle))ShowWindowAsync(target.Handle,9);
            SetForegroundWindow(target.Handle);
            await Task.Delay(320);
        }
        return !IsIconic(target.Handle) && GetForegroundWindow()==target.Handle && target.Current();
    }

    bool ShowBrowser(string name){
        return SwitchTo(WindowsFor(name),name);
    }
    void FindWindow(string query){
        if(!SafeName(query) || query.Trim().Length<2)return;
        if(testProfile!=null){Notify("appstatus","Тест окна · "+query);return;}
        var all=WindowsFor("");
        var list=all.Where(w=>w.Name.Equals(ProcessLabel(query),StringComparison.OrdinalIgnoreCase) ||
            w.Title.Equals(query,StringComparison.CurrentCultureIgnoreCase)).ToList();
        if(list.Count==0)list=all.Where(w=>w.Title.IndexOf(query,StringComparison.CurrentCultureIgnoreCase)>=0).ToList();
        if(!SwitchTo(list,query))Notify("appstatus","Окно не найдено. Назовите другую часть заголовка.");
    }
    bool SwitchTo(List<TargetWindow> candidates,string name){
        if(candidates.Count==0)return false;
        var w=candidates.FirstOrDefault(x=>x.Handle==GetForegroundWindow()) ??
            candidates.FirstOrDefault(x=>x.Handle==lastOutside) ?? candidates[0];
        if(w==null || !w.Current()){Notify("appstatus","Выбор отменён.");return true;}
        if(IsIconic(w.Handle))ShowWindowAsync(w.Handle,9);
        Notify("appstatus",SetForegroundWindow(w.Handle)?"Открыто окно "+name:"Окно уже открыто. Windows не переключила фокус.");
        return true;
    }
    TargetWindow Pick(List<TargetWindow> windows,bool grant,bool one)
    {
        if(!windows.Any()){Notify("appstatus","Подходящих открытых окон нет. Сначала откройте приложение.");return null;}
        if(WindowState==FormWindowState.Minimized)WindowState=FormWindowState.Normal;
        Activate();
        using(var pick=new Form {Text=grant?"Доступ к окнам":"Какое окно открыть?",Width=700,Height=410,StartPosition=FormStartPosition.CenterParent}){
            var list=new CheckedListBox {Dock=DockStyle.Fill,CheckOnClick=true,HorizontalScrollbar=true};
            foreach(var w in windows){
                TargetWindow old;
                list.Items.Add(w,!one && allowedWindows.TryGetValue(w.Handle,out old) && w.Same(old));
            }
            if(one)list.ItemCheck+=delegate(object s,ItemCheckEventArgs e){
                if(e.NewValue==CheckState.Checked)for(int i=0;i<list.Items.Count;i++)if(i!=e.Index && list.GetItemChecked(i))list.SetItemChecked(i,false);
            };
            if(one && windows.Count==1)list.SetItemChecked(0,true);
            var button=new Button {Text=grant?"Разрешить управление до закрытия чата":"Переключиться",Dock=DockStyle.Bottom,Height=40,DialogResult=DialogResult.OK};
            var cancel=new Button {Text="Отмена",Dock=DockStyle.Bottom,Height=32,DialogResult=DialogResult.Cancel};
            var label=new Label {Text=grant?(one?"Выберите одно окно для этой команды.":"Отметьте окна, которыми можно управлять.")+" Перед нажатием кнопки приложение покажет её название. Доступ можно отозвать.":"Открыто несколько окон. Выберите нужное.",Height=54,Dock=DockStyle.Top};
            pick.Controls.Add(list);pick.Controls.Add(label);pick.Controls.Add(button);pick.Controls.Add(cancel);
            pick.CancelButton=cancel;
            if(pick.ShowDialog(this)!=DialogResult.OK)return null;
            var chosen=list.CheckedItems.Cast<TargetWindow>().ToList();
            if(one && chosen.Count!=1)return null;
            if(grant){
                if(!one)allowedWindows.Clear();
                foreach(var w in chosen)allowedWindows[w.Handle]=w;
                selected=chosen.FirstOrDefault();
                Notify("windowname",selected==null?"":selected.Name+" · окон "+allowedWindows.Count);
            }
            return chosen.FirstOrDefault();
        }
    }
    void ChooseWindow(){if(!invoking && !confirming)Pick(WindowsFor(""),true,false);}
    TargetWindow Resolve(string app){
        var windows=WindowsFor(app);
        if(app=="" && selected!=null && allowedWindows.ContainsKey(selected.Handle)){
            var same=windows.FirstOrDefault(w=>w.Same(selected));
            if(same!=null)return same;
            Notify("appstatus","Выбранное окно закрыто или недоступно.");return null;
        }
        var active=GetForegroundWindow();
        var target=windows.FirstOrDefault(w=>w.Handle==active);
        if(target!=null)return target;
        if(active==Handle || app!=""){
            target=windows.FirstOrDefault(w=>w.Handle==lastOutside);
            if(target==null && app!="")target=windows.FirstOrDefault(w=>w.Handle==lastBrowser);
            if(target!=null)return target;
        }
        var granted=windows.Where(w=>allowedWindows.ContainsKey(w.Handle) && w.Same(allowedWindows[w.Handle])).ToList();
        if(granted.Count==1)return granted[0];
        if(app!="" && windows.Count==1)return windows[0];
        Notify("appstatus",windows.Count>1?"Уточни приложение или название вкладки.":"Не вижу подходящего активного окна.");
        return null;
    }
    static AutomationElement MatchControl(TargetWindow window,string label,bool tab)
    {
        if(!window.Current()) throw new Exception("Окно изменилось. Выберите его заново.");
        var root=AutomationElement.FromHandle(window.Handle);
        var cond=new AndCondition(
            new PropertyCondition(AutomationElement.IsOffscreenProperty,false),
            new PropertyCondition(AutomationElement.IsEnabledProperty,true),
            new OrCondition(new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.Button),
                new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.TabItem),
                new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.Hyperlink),
                new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.MenuItem)));
        AutomationElement match=null;
        foreach(AutomationElement el in root.FindAll(TreeScope.Descendants,cond)) {
            var name=el.Current.Name.Trim().ToLowerInvariant().Replace('ё','е');
            if(el.Current.IsPassword || el.Current.ProcessId!=window.Id)continue;
            if(tab ? el.Current.ControlType!=ControlType.TabItem || !name.Contains(label) : name!=label)continue;
            if(match!=null)throw new Exception("Есть несколько совпадений. Уточните окно.");
            match=el;
        }
        if(match==null)throw new Exception("В этом окне нет доступной кнопки с таким названием.");
        return match;
    }
    async Task PressControl(string value,string app="",bool tab=false,string hue="")
    {
        if(invoking || confirming) return;
        string label=value.Trim().ToLowerInvariant().Replace('ё','е');
        if(!Regex.IsMatch(label,@"^[\p{L}\d +().,!?-]{1,80}$") ||
           Regex.IsMatch(label,@"войти|парол|вход|защит|конфиденц|разрешить|безопасност|настройк|sign in|log in|password|accept|allow|security|privacy|оплат|подтвер|авториз|удал|купить|оформить|delete|purchase|payment")){
            Notify("appstatus","Выполните это действие вручную.");return;
        }
        invoking=true;
        try{
            var window=Resolve(app);
            if(window==null)return;
            selected=window;
            if(allowedWindows.ContainsKey(window.Handle))Notify("windowname",window.Name+" · окон "+allowedWindows.Count);
            if(IsIconic(window.Handle)){ShowWindowAsync(window.Handle,9);await Task.Delay(350);}
            var lookup=Task.Run(()=>hue==""?MatchControl(window,label,tab):WindowColor(window,hue));
            if(await Task.WhenAny(lookup,Task.Delay(4000))!=lookup){Notify("appstatus","Окно не ответило.");return;}
            var first=await lookup;
            if(hue!="" && !SafeLabel(first.Current.Name)){Notify("appstatus","Назовите действие явно или выполните его вручную.");return;}
            if(selected!=window || !window.Current())return;
            bool simple=SafeLabel(first.Current.Name) && (tab || Regex.IsMatch(label,@"\A(назад|вперед|далее|поиск|найти|пауза|подробнее|показать еще|воспроизвести|play|pause|search|next|previous|back)\z"));
            if(!simple && MessageBox.Show(this,"Нажать «"+first.Current.Name+"»?\n"+window.ToString(),"Управление окном",MessageBoxButtons.YesNo,
                MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)!=DialogResult.Yes){
                Notify("appstatus","Нажатие отменено.");return;
            }
            await Task.Run(delegate{
                var control=hue==""?MatchControl(window,label,tab):WindowColor(window,hue);
                if(selected!=window || !Automation.Compare(control,first) || !window.Current())
                    throw new Exception("Кнопка изменилась. Нажатие отменено.");
                object pattern;
                if(control.TryGetCurrentPattern(InvokePattern.Pattern,out pattern)) ((InvokePattern)pattern).Invoke();
                else if(control.TryGetCurrentPattern(SelectionItemPattern.Pattern,out pattern)) ((SelectionItemPattern)pattern).Select();
                else throw new Exception("Элемент не поддерживает нажатие.");
            });
            if(tab)SetForegroundWindow(window.Handle);
            Notify("appstatus","Нажатие передано в выбранное окно.");
        }catch(Exception e){
            if(e.Message.StartsWith("В этом окне нет") || e.Message.StartsWith("Элемент не поддерживает"))Notify("miss",value);
            Notify("appstatus",e.GetType()==typeof(Exception)?e.Message:"Проверьте выбранное окно. Не удалось нажать кнопку.");
        }
        finally{invoking=false;}
    }
}

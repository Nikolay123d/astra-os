using System;
using System.IO;
using System.Diagnostics;
using System.Drawing;
using System.Threading;
using System.Windows.Forms;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using System.Speech.Synthesis;
using System.Speech.Recognition;
using System.Runtime.InteropServices;
using Microsoft.Web.WebView2.Core;

[assembly:System.Reflection.AssemblyVersion("1.1.1.0")]
[assembly:System.Reflection.AssemblyFileVersion("1.1.1.127")]
[assembly:System.Reflection.AssemblyInformationalVersion("1.1.1-rc12.7")]
[assembly:System.Reflection.AssemblyProduct("Astra OS")]
[assembly:System.Reflection.AssemblyTitle("Astra OS")]

// The desktop presentation is independent of audio capture and permissions.
// The existing scheduler can still dock the character for active jobs.
internal sealed partial class HoloForm {
    internal void Stance127(string stance,bool changed){
        Walk=stance=="hunt";
        Mode(Walk?"patrol":stance);
        if(changed){
            goal=Point.Empty;
            if(Walk)rest=0;
            else if(stance=="patrol"&&Visible)ReturnHome(Screen.FromControl(this).WorkingArea);
            else if(jobId==0)Moving(false);
        }
        if(ready&&Visible&&!view.IsDisposed)try{
            view.CoreWebView2.PostWebMessageAsString("stance "+stance);
        }catch(InvalidOperationException){}
    }
}

internal sealed partial class ChatWindow {
    internal static readonly string Root=AppDomain.CurrentDomain.BaseDirectory;
    internal static readonly string Profile=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"AstraOS","Profile");
    static bool debug=Array.IndexOf(Environment.GetCommandLineArgs(),"--dev")>=0;
    [DllImport("user32.dll")] static extern bool SetProcessDpiAwarenessContext(IntPtr context);
    Process service;
    SpeechSynthesizer speech;
    SpeechRecognitionEngine mic;
    bool entered, full;
    bool accepted118, pc118, paused118, microphone118;
    void Apply118(){
        bool next=entered && accepted118 && pc118 && !paused118;
        if(full==next)return;
        full=next;
        if(!full){StopOpera();RevokeBrowsers();allowedWindows.Clear();selected=null;requested=false;page.Visible=false;InvalidatePlan();}
        SyncWindow113();Notify("access",full?"on":"off");
    }
    void StopDictation118(){
        dictating113=false;
        if(mic!=null){try{mic.RecognizeAsyncCancel();mic.Dispose();}catch{}mic=null;}
    }
    static readonly string[] sites={"https://console.groq.com/keys","https://aistudio.google.com/apikey","https://openrouter.ai/settings/keys","https://build.nvidia.com/","https://z.ai/manage-apikey/apikey-list","https://cloud.cerebras.ai/","https://dashboard.cohere.com/api-keys"};
    void StopOpera(){
        if(service!=null&&!service.HasExited)service.StandardInput.WriteLine("{\"op\":\"opera-match\",\"mode\":\"stop\",\"i\":-1}");
    }
    [STAThread] static void Main(){
        try{
            try{SetProcessDpiAwarenessContext(new IntPtr(-4));}catch(EntryPointNotFoundException){}
            bool first;
            using(var mutex=new Mutex(true,@"Local\AstraOS.Client",out first)){
                if(!first){MessageBox.Show("Астра уже запущена.","Astra OS");return;}
                Directory.CreateDirectory(Profile);
                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                var app=new ChatWindow("https://astra.local/index.html",false);
                app.AttachDesk(false);
                app.StartService();
                Application.Run(app);
            }
        }catch(Exception e){MessageBox.Show(debug?e.Message:"Проверь установку Astra OS и WebView2.","Astra OS");}
    }
    static void Map(CoreWebView2 core){
        core.SetVirtualHostNameToFolderMapping("astra.local",Path.Combine(Root,"web"),CoreWebView2HostResourceAccessKind.Deny);
        core.Settings.AreDevToolsEnabled=debug;
        core.Settings.AreDefaultContextMenusEnabled=false;
        core.Settings.IsPasswordAutosaveEnabled=false;
        core.Settings.IsGeneralAutofillEnabled=false;
    }
    void StartService(){
        // A microphone permission dialog must never open underneath a folded chat.
        guide.Patrol=delegate{
            if(!entered)return;
            if(!microphone118 && WindowState==FormWindowState.Minimized){
                WindowState=FormWindowState.Normal;Show();Activate();
            }
            Notify("desk-patrol-click","1");
        };
        var info=new ProcessStartInfo(Path.Combine(Root,"runtime","python.exe"),"-B -X utf8 client.py"){
            WorkingDirectory=Root,UseShellExecute=false,CreateNoWindow=true,RedirectStandardInput=true,
            RedirectStandardOutput=true,RedirectStandardError=true};
        service=new Process{StartInfo=info};
        service.OutputDataReceived+=(s,a)=>{
            if(IsDisposed||!IsHandleCreated)return;
            try{BeginInvoke((Action)delegate{
                if(a.Data==null){entered=full=false;SyncWindow113();Notify("fatal","Локальный модуль остановлен. Перезапусти приложение.");return;}
                var msg=wire.Deserialize<Dictionary<string,object>>(a.Data);
                if(msg.ContainsKey("picked")){Notify("model-picked",(bool)msg["picked"]?"1":"0");return;}
                var rights118=msg.ContainsKey("access118")?msg["access118"] as Dictionary<string,object>:null;
                if(rights118!=null){
                    accepted118=rights118.ContainsKey("accepted") && true.Equals(rights118["accepted"]);
                    pc118=accepted118 && rights118.ContainsKey("pc") && true.Equals(rights118["pc"]);
                }
                var wake118=msg.ContainsKey("wake")?msg["wake"] as Dictionary<string,object>:null;
                if(wake118!=null){
                    bool grant=wake118.ContainsKey("consent")?true.Equals(wake118["consent"]):wake118.ContainsKey("auto")&&true.Equals(wake118["auto"]);
                    microphone118=accepted118&&grant;
                    if(!microphone118){StopDictation118();if(child113!=null&&!child113.IsDisposed)child113.StopDictation118();}
                }
                if(msg.ContainsKey("entered")){
                    entered=(bool)msg["entered"];
                    if(!entered){Apply118();SyncSprite();SyncWindow113();}
                }
                if(rights118!=null||msg.ContainsKey("entered"))Apply118();
                Notify("reply",a.Data);
            });}catch(InvalidOperationException){}
        };
        service.Start();service.BeginOutputReadLine();service.BeginErrorReadLine();
        Resize+=delegate{SyncSprite();};
        var pulse=new System.Windows.Forms.Timer{Interval=350};
        pulse.Tick+=delegate{if(entered&&WindowState==FormWindowState.Minimized)Notify("listen-tick","1");};
        pulse.Start();
        FormClosed+=delegate{
            pulse.Dispose();
            if(speech!=null){speech.SpeakAsyncCancelAll();speech.Dispose();}
            if(mic!=null)mic.Dispose();
            try{service.StandardInput.Close();if(!service.WaitForExit(5000))service.Kill();}catch{}
            service.Dispose();
        };
    }
    string stance127="off";
    void SyncSprite(){
        bool visible=WindowState==FormWindowState.Minimized && entered;
        if(!visible){guide.Hide();return;}
        bool first=!guide.Visible;
        if(first)guide.ReturnHome(Screen.FromControl(this).WorkingArea);
        guide.Stance127(stance127,first);
    }
    readonly System.Web.Script.Serialization.JavaScriptSerializer wire=new System.Web.Script.Serialization.JavaScriptSerializer{MaxJsonLength=24000000};
    void Speak(string line){
        try{
            if(line.Length==0 && speech==null)return;
            if(speech==null){
                speech=new SpeechSynthesizer();
                bool selectedRussian=false;
                foreach(var v in speech.GetInstalledVoices())if(v.Enabled&&v.VoiceInfo.Culture.TwoLetterISOLanguageName=="ru"){speech.SelectVoice(v.VoiceInfo.Name);selectedRussian=true;break;}
                if(!selectedRussian){speech.Dispose();speech=null;Notify("appstatus","Установи русский голос Windows или выбери Silero.");return;}
                speech.Rate=-1;
                speech.SpeakStarted+=delegate{Notify("talking","1");};
                speech.SpeakCompleted+=delegate{Notify("talking","0");};
            }
            speech.SpeakAsyncCancelAll();
            if(line.Length!=0)speech.SpeakAsync(line.Substring(0,Math.Min(2500,line.Length)));
        }catch{Notify("appstatus","Проверь голосовой пакет Windows.");}
    }
    bool dictating113;
    void Listen(){
        try{
            if(mic==null){
                mic=new SpeechRecognitionEngine(new System.Globalization.CultureInfo("ru-RU"));
                mic.SetInputToDefaultAudioDevice();
                mic.LoadGrammar(new DictationGrammar());
                mic.RecognizeCompleted+=(s,e)=>{
                    if(s!=mic || !(parent113??this).microphone118)return;
                    string tag=dictating113?"dictated113":"dictated";
                    dictating113=false;
                    Notify(tag,e.Error==null&&!e.Cancelled&&e.Result!=null?e.Result.Text:"");
                };
            }
            mic.RecognizeAsync(RecognizeMode.Single);
        }catch{dictating113=false;Notify("appstatus","Русская диктовка недоступна. Можно использовать Win + H в поле сообщения.");}
    }
    bool ClientCommand(string cmd,string value){
        if(cmd=="window112"){Window112(value);return true;}
        if(cmd=="remote113"){if(parent113==null)Remote113(value);return true;}
        if(cmd=="window113"){Window113(value);return true;}
        // The separate browser shell never receives the account, model, app,
        // settings or desktop-command bridges of the main client.
        if(parent113!=null&&!Regex.IsMatch(cmd,@"^(manual112|hide|viewport112|bounds|handoff|resume-control)$"))return true;
        if(cmd=="save117"){
            if(!entered||userControl||parent113!=null||(child113!=null&&child113.userControl))return true;
            try{
                var match=Regex.Match(value,@"\A([a-f0-9]{64}) ([\w -]{1,60}-[0-9a-f]{16}\.(docx|txt|md|png))\z");
                if(!match.Success)throw new IOException();
                string folder=Path.Combine(Profile,"Documents117"),file=match.Groups[2].Value;
                string source=Path.Combine(folder,file),ext=match.Groups[3].Value;
                if(ext=="png"&&!Regex.IsMatch(file,@"\AAstra-[a-f0-9]{16}\.png\z"))return true;
                foreach(string p in new[]{Profile,folder,source})
                    if((File.GetAttributes(p)&FileAttributes.ReparsePoint)!=0)throw new IOException();
                using(var input=File.OpenRead(source))
                using(var hash=System.Security.Cryptography.SHA256.Create()){
                    if(input.Length<1||input.Length>16000000||
                        BitConverter.ToString(hash.ComputeHash(input)).Replace("-","").ToLowerInvariant()!=match.Groups[1].Value)
                        throw new IOException();
                    using(var dialog=new SaveFileDialog{Title=ext=="png"?"Сохранить изображение":"Сохранить документ Астры",FileName=Regex.Replace(file,@"-[0-9a-f]{16}(?=\.(docx|md|txt|png)$)",""),
                        AddExtension=true,DefaultExt=ext,Filter=ext.ToUpperInvariant()+"|*."+ext,
                        RestoreDirectory=true,OverwritePrompt=true,CheckPathExists=true}){
                        if(dialog.ShowDialog(this)!=DialogResult.OK)return true;
                        if(!Path.GetExtension(dialog.FileName).Equals("."+ext,StringComparison.OrdinalIgnoreCase))throw new IOException();
                        // Prepare the full copy before replacing any existing, explicitly chosen file.
                        string tmp=Path.Combine(Path.GetDirectoryName(dialog.FileName),".astra-"+Guid.NewGuid().ToString("N")+".tmp");
                        try{
                            input.Position=0;
                            using(var output=File.Open(tmp,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
                                input.CopyTo(output);output.Flush(true);
                            }
                            if(File.Exists(dialog.FileName))File.Replace(tmp,dialog.FileName,null);
                            else File.Move(tmp,dialog.FileName);
                        }finally{if(File.Exists(tmp))File.Delete(tmp);}
                        Notify("appstatus",ext=="png"?"Изображение сохранено.":"Документ сохранён.");
                    }
                }
            }catch{Notify("appstatus","Не удалось сохранить файл. Проверь папку и расширение документа.");}
            return true;
        }
        if(cmd=="pick-model"){
            string path=null;
            if(value=="file"){
                using(var dialog=new OpenFileDialog{Title="Модель на этом ПК",Filter="Модель GGUF|*.gguf",CheckFileExists=true,RestoreDirectory=true}){
                    if(dialog.ShowDialog(this)==DialogResult.OK)path=dialog.FileName;
                }
            }else if(value=="folder"){
                using(var dialog=new FolderBrowserDialog{Description="Выбери папку с локальными моделями",ShowNewFolderButton=false}){
                    if(dialog.ShowDialog(this)==DialogResult.OK)path=dialog.SelectedPath;
                }
            }
            if(path!=null)service.StandardInput.WriteLine(wire.Serialize(new {op="native-add",i=-2,path=path}));
            else Notify("model-picked","0");
            return true;
        }
        if(cmd=="rpc"){
            if(value.Length>16000000)return true;
            var req=wire.Deserialize<Dictionary<string,object>>(value);
            string op=(string)req["op"];
            if(op=="native-button125"){NativeButton125(req);return true;}
            if(op=="browser111-revoke")return true;
            if(op=="browser111"){
                if(!full||!entered||userControl||(child113!=null&&child113.userControl)){
                    Notify("reply",wire.Serialize(new {i=req["i"],state="PERMISSION_REQUIRED",message="Нужен полный доступ и управление Астры."}));
                    return true;
                }
                if(Convert.ToString(req["browser"])=="webview"){
                    if(Detached113){
                        child113.Notify("live113","1");
                        child113.Browser111(req);
                    }else Browser111(req);
                    return true;
                }
            }
            if(op=="native-add")return true;
            bool chess=op=="opera-match" && (!req.ContainsKey("mode")||Convert.ToString(req["mode"])!="stop");
            if((op.StartsWith("state-")||op=="vision"||chess)&&(!full||!entered||userControl)){
                if(chess)StopOpera();
                Notify("reply",wire.Serialize(new {i=req["i"],error="Нужен полный доступ и управление Астры."}));
                return true;
            }
            if(chess && req.ContainsKey("active") && true.Equals(req["active"]) && GetForegroundWindow()==Handle){
                string app=req.ContainsKey("browser")?Convert.ToString(req["browser"]):"";
                foreach(var w in WindowsFor("")){
                    if(!BrowserProcess.IsMatch(w.Name)||IsIconic(w.Handle)||(app!=""&&!app.Equals(w.Name,StringComparison.OrdinalIgnoreCase)))continue;
                    if(w.Current()&&GetForegroundWindow()==Handle)SetForegroundWindow(w.Handle);
                    break;
                }
            }
            service.StandardInput.WriteLine(value);
            return true;
        }
        if(cmd=="provider"){
            int n;if(int.TryParse(value,out n)&&n>=0&&n<sites.Length)Process.Start(new ProcessStartInfo(sites[n]){UseShellExecute=true});
            return true;
        }
        if(cmd=="ui-ready")return false;
        if(cmd=="desk-mode"){
            if(value!="off"&&value!="talk"&&value!="patrol"&&value!="hunt")return true;
            bool changed=stance127!=value;
            stance127=value;
            if(guide!=null)guide.Stance127(value,changed);
            return true;
        }
        if(cmd=="desk-work"||cmd=="desk-badge"||cmd=="desk-state"||cmd=="desk-size"){
            DeskCommand(cmd,value);return true;
        }
        if(!entered)return true;
        if(cmd=="access"){
            // The UI can suspend access while editing keys but never grant
            // desktop rights via a raw access message.
            if(value=="pause"||value=="off")paused118=true;
            else if(value=="resume")paused118=false;
            Apply118();return true;
        }
        if(cmd=="speak"){Speak(value);return true;}
        if(cmd=="mic"){if(microphone118)Listen();return true;}
        if(cmd=="minimize"){WindowState=FormWindowState.Minimized;return true;}
        if(cmd=="viewport112"){Viewport112(value);return true;}
        if(cmd=="manual112"){ManualBrowser112(value);return true;}
        if(cmd=="handoff"&&!full){Handoff();return true;}
        if(cmd=="hide"||cmd=="bounds")return false;
        if(!full){Notify("appstatus","Для этого действия включи полный доступ.");return true;}
        if(cmd=="resume-control"){
            if(lock113&&child113!=null&&child113.userControl){
                if(!Detached113)Window113("open");
                child113.Resume112();
            }else Resume112();
            return true;
        }
        if(cmd=="close118"||cmd=="program"||cmd=="catalog112"||cmd=="refresh112"){
            if(!entered||userControl||(child113!=null&&child113.userControl)){Notify("appstatus","Верни управление Астре.");return true;}
            if(cmd=="close118"){CloseApp118(value);return true;}
            if(cmd=="program")Launch112(value);
            else if(cmd=="refresh112"&&!scanning){scanned=DateTime.MinValue;SendCatalog();}
            else PublishCatalog();
            return true;
        }
        if(cmd=="show"&&WindowState==FormWindowState.Minimized){WindowState=FormWindowState.Normal;Activate();}
        if(cmd=="handoff"){StopOpera();RevokeBrowsers();}
        if(cmd=="browser-cancel"){RevokeBrowsers();return true;}
        if((cmd=="color"||cmd=="desk-see"||cmd=="desk-button"||cmd=="look")&&!Directory.Exists(Path.Combine(Root,"vision"))){Notify("appstatus","Установи модуль зрения.");return true;}
        return false;
    }
    internal static void MapSprite(CoreWebView2 core){Map(core);}

    ChatWindow child113,parent113;
    bool lock113,ready113;
    bool Detached113{get{return child113!=null&&!child113.IsDisposed&&child113.Visible&&child113.ready113;}}
    void SyncWindow113(){
        if(child113==null||child113.IsDisposed)return;
        if(!entered){child113.Close();return;}
        child113.full=full;
        if(!full)child113.RevokeBrowsers();
        child113.Notify("access",full?"on":"off");
    }
    void Window113(string command){
        if(!entered)return;
        if(command=="dictate"){
            var owner=parent113??this;
            if(owner.microphone118){dictating113=true;Listen();}
            else owner.Notify("dictate118",parent113==null?"main":"child");
            return;
        }
        if(parent113==null && (command=="dictate-main"||command=="dictate-child")){
            var target=command=="dictate-child"?child113:this;
            if(target==null||target.IsDisposed||!target.entered)return;
            if(!microphone118){target.Notify("dictated113","");return;}
            target.dictating113=true;target.Listen();return;
        }
        if(parent113!=null){
            var main=parent113;
            if(main.IsDisposed||!main.entered)return;
            if(command=="ready"){
                ready113=true;
                Text="Astra · Браузер";
                main.SyncWindow113();main.Notify("window113","opened");return;
            }
            if(command=="lock"&&userControl&&!main.userControl){
                main.lock113=true;main.userControl=true;
                main.StopOpera();main.RevokeBrowsers();main.InvalidatePlan();
                main.Notify("control","HANDOFF_TO_USER");return;
            }
            if(command=="chat"||command=="adapters"){
                if(insideFull)InsideScreen(false);
                if(page.CoreWebView2!=null)page.CoreWebView2.IsMuted=true;
                RevokeBrowsers();Hide();
                main.Notify("window113",command);
                if(main.WindowState==FormWindowState.Minimized)main.WindowState=FormWindowState.Normal;
                main.Activate();return;
            }
            if(command.StartsWith("ask ",StringComparison.Ordinal)&&command.Length<=4200)
                main.Notify("ask113",command.Substring(4));
            return;
        }
        if(command=="chat"&&child113!=null){child113.Window113("chat");return;}
        if(command!="open"&&command!="focus")return;
        if(child113==null||child113.IsDisposed){
            if(command=="focus")return;
            var child=new ChatWindow("https://astra.local/browser113.html",false);
            child113=child;child.parent113=this;child.testProfile=testProfile;
            child.entered=true;child.full=full;
            child.ShowInTaskbar=true;
            FormClosedEventHandler cleanup=delegate{if(!child.IsDisposed)child.Close();};
            FormClosed+=cleanup;
            child.FormClosed+=delegate{
                FormClosed-=cleanup;
                child.RevokeBrowsers();
                if(child.mic!=null)child.mic.Dispose();
                child113=null;lock113=false;
                if(!IsDisposed)Notify("window113","closed");
            };
        }
        child113.Show();
        if(child113.WindowState==FormWindowState.Minimized)child113.WindowState=FormWindowState.Normal;
        if(child113.page.CoreWebView2!=null)child113.page.CoreWebView2.IsMuted=testProfile!=null;
        child113.Activate();
        if(child113.ready113){SyncWindow113();Notify("window113","opened");}
    }

    // The local UI emits this channel only for trusted clicks or key presses.
    // An external page has neither a host object nor web-message privileges.
    async void ManualBrowser112(string command){
        if(!entered||command.Length>4101)return;
        try{
            if(command=="show"||command.StartsWith("show ",StringComparison.Ordinal)){
                string url=command.Length>5?command.Substring(5).Trim():"";
                if(url.Length>0&&!Allowed(url)){Notify("error","Нужен внешний адрес HTTP или HTTPS.");return;}
                if(!full)Handoff();
                requested=true;
                LayoutPage();
                if(loading==null)loading=CreatePage();
                await loading;
                if(IsDisposed||!entered||!requested)return;
                page.Visible=true;page.BringToFront();Fit112(page);
                var core=page.CoreWebView2;
                core.IsMuted=testProfile!=null;
                if(url.Length>0)core.Navigate(url);
                else if(!Allowed(core.Source))core.Navigate("https://www.google.com/");
                State();return;
            }
            if(!requested||page.CoreWebView2==null||!page.Visible)return;
            if(!full)Handoff();
            if(Regex.IsMatch(command,@"^tab (new|close|[0-9]{1,2}|next|prev)$")){
                await SelectTab(command.Substring(4));
                if(IsDisposed||!requested||!entered)return;
                Fit112(page);
                if(userControl&&command=="tab new"&&!Allowed(page.CoreWebView2.Source))page.CoreWebView2.Navigate("https://www.google.com/");
                return;
            }
            var tab=page.CoreWebView2;
            if(command=="back"&&tab.CanGoBack)tab.GoBack();
            if(command=="forward"&&tab.CanGoForward)tab.GoForward();
            if(command=="reload"){if(busy)tab.Stop();else tab.Reload();}
        }catch(Exception){
            if(loading!=null&&loading.IsFaulted)loading=null;
            if(!IsDisposed)Notify("error","Не удалось открыть страницу. Проверь адрес и подключение.");
        }
    }
    async void Resume112(){
        // Never grant control while a sign-in or challenge is still visible.
        var core=page.CoreWebView2;
        int epoch=browserGeneration;
        try{
            if(parent113!=null&&parent113.userControl&&!parent113.lock113){
                Notify("appstatus","Сначала верни управление в основном окне.");return;
            }
            if(core!=null&&Allowed(core.Source)){
                var url=core.Source;
                if(busy||LoginSite(url)||await core.ExecuteScriptAsync(@"!!document.querySelector('input[type=password],input[autocomplete=one-time-code],input[name*=otp i],input[autocomplete^=""cc-""],iframe[src*=captcha],iframe[src*=challenges],.g-recaptcha,#challenge-form')")!="false"){
                    Handoff();Notify("appstatus","Заверши вход или перейди на обычную страницу, затем верни управление.");return;
                }
                if(core!=page.CoreWebView2||url!=core.Source||busy)return;
            }
            if(!entered||!full||IsDisposed||epoch!=browserGeneration)return;
            userControl=false;Notify("control","AGENT_CONTROL");State();
            if(parent113!=null&&parent113.lock113){
                parent113.lock113=false;
                parent113.Resume112();
            }
        }catch(Exception){if(!IsDisposed)Notify("appstatus","Не удалось проверить страницу. Управление остаётся у тебя.");}
    }

    // Keep the native sizing style and the system menu. The HTML caption is
    // opt-in so that a damaged or old UI can still be closed and moved.
    bool frame112;
    [DllImport("user32.dll",EntryPoint="SetWindowPos")]
    static extern bool SetFrame112(IntPtr window,IntPtr after,int x,int y,int width,int height,uint flags);
    [DllImport("user32.dll",EntryPoint="ReleaseCapture")] static extern bool Release112();
    [DllImport("user32.dll",EntryPoint="SendMessageW")] static extern IntPtr Send112(IntPtr window,int msg,IntPtr wp,IntPtr lp);
    [DllImport("user32.dll",EntryPoint="IsZoomed")] static extern bool Zoom112(IntPtr h);
    int Rim112(){
        if(!frame112||!IsHandleCreated||FormBorderStyle==FormBorderStyle.None||Zoom112(Handle))return 0;
        try{return Math.Max(4,(int)(ShotDpi(Handle)*5/96));}catch(EntryPointNotFoundException){return 5;}
    }
    void RefreshFrame112(){
        if(!frame112||!IsHandleCreated||IsDisposed||WindowState==FormWindowState.Minimized)return;
        Padding=new Padding(Rim112());
        Fit112(page);
        Notify("window-state",Zoom112(Handle)?"maximized":"normal");
    }
    protected override void WndProc(ref Message m){
        if(frame112&&FormBorderStyle!=FormBorderStyle.None){
            if(m.Msg==0x83&&m.LParam!=IntPtr.Zero){
                if(Zoom112(m.HWnd)){
                    var area=Screen.FromHandle(m.HWnd).WorkingArea;
                    Marshal.WriteInt32(m.LParam,0,area.Left);
                    Marshal.WriteInt32(m.LParam,4,area.Top);
                    Marshal.WriteInt32(m.LParam,8,area.Right);
                    Marshal.WriteInt32(m.LParam,12,area.Bottom);
                }
                m.Result=IntPtr.Zero;return;
            }
            if(m.Msg==0x84&&Rim112()>0){
                long pos=m.LParam.ToInt64();
                var p=PointToClient(new Point((short)pos,(short)(pos>>16)));
                int rim=Rim112();
                bool l=p.X<rim,r=p.X>=ClientSize.Width-rim,u=p.Y<rim,d=p.Y>=ClientSize.Height-rim;
                m.Result=(IntPtr)(u?(l?13:r?14:12):d?(l?16:r?17:15):l?10:r?11:1);
                return;
            }
        }
        base.WndProc(ref m);
        if(frame112&&m.Msg==0x2E0)RefreshFrame112();
    }
    void Window112(string command){
        if(command=="ready"){
            if(!frame112){
                frame112=true;
                Resize+=delegate{RefreshFrame112();};
                SetFrame112(Handle,IntPtr.Zero,0,0,0,0,0x37);
            }
            RefreshFrame112();return;
        }
        if(command=="close"){BeginInvoke((Action)Close);return;}
        if(command=="minimize"){WindowState=FormWindowState.Minimized;return;}
        if(command=="maximize"){
            WindowState=WindowState==FormWindowState.Maximized?FormWindowState.Normal:FormWindowState.Maximized;return;
        }
        if(command=="drag"&&(Control.MouseButtons&MouseButtons.Left)!=0){
            var p=Cursor.Position;
            Release112();
            Send112(Handle,0xA1,(IntPtr)2,(IntPtr)((p.X&65535)|(p.Y<<16)));
        }
        if(command=="menu")Send112(Handle,0x112,(IntPtr)0xF100,(IntPtr)32);
    }

    // Child WebViews have their own HWND. Restrict each tab to the viewport
    // before navigation and on resize so it cannot cover the UI sidebars.
    double[] viewport112;
    void Fit112(Control tab){
        if(viewport112==null||tab==null||tab.IsDisposed)return;
        if(insideFull){tab.MaximumSize=Size.Empty;return;}
        var r=chat.Bounds;
        var box=new Rectangle(r.X+(int)Math.Round(r.Width*left),r.Y+(int)Math.Round(r.Height*top),
            Math.Max(1,(int)Math.Floor(r.Width*viewport112[2])),Math.Max(1,(int)Math.Floor(r.Height*viewport112[3])));
        tab.MaximumSize=box.Size;
        tab.Bounds=box;
    }
    void Viewport112(string value){
        double[] xy;
        try{xy=wire.Deserialize<double[]>(value);}catch{return;}
        if(xy==null||xy.Length!=4||xy.Any(x=>double.IsNaN(x)||x<0||x>1)||
           xy[2]<=0||xy[3]<=0||xy[0]+xy[2]>1.001||xy[1]+xy[3]>1.001)return;
        if(viewport112==null){
            ControlAdded+=(s,e)=>{if(e.Control is Microsoft.Web.WebView2.WinForms.WebView2&&e.Control!=chat)Fit112(e.Control);};
            chat.SizeChanged+=delegate{Fit112(page);};
        }
        viewport112=xy;left=xy[0];top=xy[1];
        foreach(var tab in tabs)Fit112(tab);
    }

    static bool AllowedApp112(string name){
        return SafeName(name)&&!Regex.IsMatch(name,@"[\\/:*?""&]|\.\.|^[-.]|\.exe$|\b(?:cmd|pwsh|python(?:w|\d+)?|node|wsl|wscript|cscript|mshta|bash|mmc|powershell|regsvr32|rundll32|ubuntu|debian|terminal|uninstaller)\b",RegexOptions.IgnoreCase);
    }
    string lastApp118;
    TargetWindow lastWindow118;
    int launchTick118;
    bool closing118;
    static bool AppWindow118(TargetWindow w,string path){
        try{
            using(var p=Process.GetProcessById(w.Id)){
                return w.Current() && p.Id!=Process.GetCurrentProcess().Id &&
                    String.Equals(p.MainModule.FileName,path,StringComparison.OrdinalIgnoreCase);
            }
        }catch{return false;}
    }
    // Request a normal window close only. No process killing or automatic confirmation of save dialogs.
    [DllImport("user32.dll",EntryPoint="IsWindowEnabled")] static extern bool Enabled118(IntPtr handle);
    [DllImport("user32.dll",EntryPoint="PostMessageW")] static extern bool Post118(IntPtr handle,uint msg,IntPtr wp,IntPtr lp);
    static bool RequestClose118(TargetWindow w,string path){
        if(!AppWindow118(w,path))return false;
        // MainWindowHandle may point to a system input overlay owned by this process.
        var matches=WindowsFor(Path.GetFileNameWithoutExtension(path)).Where(x=>AppWindow118(x,path)).ToList();
        return matches.Count==1 && w.Same(matches[0]) && Enabled118(w.Handle) && AppWindow118(w,path) &&
            Post118(w.Handle,0x0010 /* WM_CLOSE */,IntPtr.Zero,IntPtr.Zero);
    }
    async void CloseApp118(string name){
        if(closing118){Notify("appstatus","Уже жду закрытия окна.");return;}
        bool implicitName=name=="@last";
        if(implicitName)name=lastApp118;
        if(String.IsNullOrEmpty(name)){Notify("appstatus","Какое приложение закрыть? Назови его.");return;}
        Action entry;string path;
        if(!full||!entered||userControl||!AllowedApp112(name)||!apps.TryGetValue(name,out entry)){
            Notify("appstatus","Не нашла приложение в каталоге. Уточни название или обнови список.");return;
        }
        if(!appPaths118.TryGetValue(entry,out path)||!AppFile(path)){
            Notify("appstatus","Не удалось однозначно связать приложение с окном. Закрой его вручную.");return;
        }
        closing118=true;
        try{
            var matches=WindowsFor(Path.GetFileNameWithoutExtension(path)).Where(w=>AppWindow118(w,path)).ToList();
            if(matches.Count!=1){
                Notify("appstatus",matches.Count==0?"Не нашла открытое окно · "+name:"Открыто несколько окон. Выбери нужное окно вручную.");return;
            }
            var target=matches[0];
            if(implicitName&&!target.Same(lastWindow118)){Notify("appstatus","Активное окно изменилось. Назови приложение, которое закрыть.");return;}
            if(!RequestClose118(target,path)){Notify("appstatus","Окно изменилось или ждёт подтверждения. Проверь приложение.");return;}
            for(int i=0;i<28;i++){
                await System.Threading.Tasks.Task.Delay(100);
                if(IsDisposed||!entered||!full||userControl)return;
                int pid;GetWindowThreadProcessId(target.Handle,out pid);
                if(pid!=target.Id||!IsWindowVisible(target.Handle)){
                    if(lastApp118==name)lastApp118=null;
                    Notify("appstatus","Окно закрыто · "+name);return;
                }
            }
            Notify("appstatus","Окно ещё открыто. Проверь, нужно ли сохранить работу или подтвердить выход.");
        }catch{if(!IsDisposed)Notify("appstatus","Windows не подтвердила закрытие. Проверь окно приложения.");}
        finally{closing118=false;}
    }
    async void Launch112(string name){
        // Never reinterpret text as a command, file path, URI or arguments.
        // Recheck the live allow-list at invocation, including voice requests.
        if(!entered||!full||userControl||!AllowedApp112(name)||!apps.ContainsKey(name)){
            Notify("appstatus","Приложение не найдено в каталоге. Проверь название или обнови список.");return;
        }
        int tick=++launchTick118;
        lastApp118=null;lastWindow118=null;
        string path;
        bool bound=appPaths118.TryGetValue(apps[name],out path)&&AppFile(path);
        RunProgram(name);
        if(!bound)return;
        // A later generic "close it" must never target a replacement process.
        try{
            for(int i=0;i<16;i++){
                await System.Threading.Tasks.Task.Delay(500);
                if(IsDisposed||tick!=launchTick118||!entered||!full||userControl)return;
                var hits=WindowsFor(Path.GetFileNameWithoutExtension(path)).Where(w=>AppWindow118(w,path)).ToList();
                if(hits.Count>1)return;
                if(hits.Count==1&&hits[0].Handle==GetForegroundWindow()){
                    lastApp118=name;lastWindow118=hits[0];return;
                }
            }
        }catch(Exception){/* Require the name when the window cannot be verified. */}
    }
}

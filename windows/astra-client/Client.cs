using System;
using System.IO;
using System.Diagnostics;
using System.Drawing;
using System.Threading;
using System.Windows.Forms;
using System.Collections.Generic;
using System.Speech.Synthesis;
using System.Speech.Recognition;
using System.Runtime.InteropServices;
using Microsoft.Web.WebView2.Core;

internal sealed partial class ChatWindow {
    internal static readonly string Root=AppDomain.CurrentDomain.BaseDirectory;
    internal static readonly string Profile=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"AstraOS","Profile");
    static bool debug=Array.IndexOf(Environment.GetCommandLineArgs(),"--dev")>=0;
    [DllImport("user32.dll")] static extern bool SetProcessDpiAwarenessContext(IntPtr context);
    Process service;
    SpeechSynthesizer speech;
    SpeechRecognitionEngine mic;
    bool entered, full;
    static readonly string[] sites={"https://console.groq.com/keys","https://aistudio.google.com/apikey","https://openrouter.ai/settings/keys","https://build.nvidia.com/"};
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
        var info=new ProcessStartInfo(Path.Combine(Root,"runtime","python.exe"),"-B -X utf8 client.py"){
            WorkingDirectory=Root,UseShellExecute=false,CreateNoWindow=true,RedirectStandardInput=true,
            RedirectStandardOutput=true,RedirectStandardError=true};
        service=new Process{StartInfo=info};
        service.OutputDataReceived+=(s,a)=>{
            if(IsDisposed||!IsHandleCreated)return;
            try{BeginInvoke((Action)delegate{
                if(a.Data==null){entered=full=false;Notify("fatal","Локальный модуль остановлен. Перезапусти приложение.");return;}
                var msg=wire.Deserialize<Dictionary<string,object>>(a.Data);
                if(msg.ContainsKey("picked")){Notify("model-picked",(bool)msg["picked"]?"1":"0");return;}
                if(msg.ContainsKey("entered")){
                    entered=(bool)msg["entered"];
                    if(!entered){if(full){StopOpera();RevokeBrowsers();}full=false;SyncSprite();}
                }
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
    void SyncSprite(){
        bool visible=WindowState==FormWindowState.Minimized && entered;
        if(!visible){guide.Hide();return;}
        if(!guide.Visible)guide.ReturnHome(Screen.FromControl(this).WorkingArea);
        guide.Walk=true;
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
    void Listen(){
        try{
            if(mic==null){
                mic=new SpeechRecognitionEngine(new System.Globalization.CultureInfo("ru-RU"));
                mic.SetInputToDefaultAudioDevice();
                mic.LoadGrammar(new DictationGrammar());
                mic.RecognizeCompleted+=(s,e)=>{Notify("dictated",e.Error==null&&!e.Cancelled&&e.Result!=null?e.Result.Text:"");};
            }
            mic.RecognizeAsync(RecognizeMode.Single);
        }catch{Notify("appstatus","Русская диктовка недоступна. Можно использовать Win + H в поле сообщения.");}
    }
    bool ClientCommand(string cmd,string value){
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
            if(op=="browser111-revoke")return true;
            if(op=="browser111"){
                if(!full||!entered||userControl){
                    Notify("reply",wire.Serialize(new {i=req["i"],state="PERMISSION_REQUIRED",message="Нужен полный доступ и управление Астры."}));
                    return true;
                }
                if(Convert.ToString(req["browser"])=="webview"){Browser111(req);return true;}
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
        if(cmd=="desk-work"||cmd=="desk-badge"||cmd=="desk-state"||cmd=="desk-mode"||cmd=="desk-size"){
            DeskCommand(cmd,value);return true;
        }
        if(!entered)return true;
        if(cmd=="access"){
            full=value=="on" && MessageBox.Show(this,"Разрешить Астре по твоим командам управлять браузером, окнами и программами, видеть экран и нажимать кнопки до отключения или выхода из приложения?","Полный доступ · Astra OS",MessageBoxButtons.YesNo,MessageBoxIcon.Warning,MessageBoxDefaultButton.Button2)==DialogResult.Yes;
            if(!full){StopOpera();RevokeBrowsers();allowedWindows.Clear();selected=null;requested=false;page.Visible=false;InvalidatePlan();}
            Notify("access",full?"on":"off");return true;
        }
        if(cmd=="speak"){Speak(value);return true;}
        if(cmd=="mic"){Listen();return true;}
        if(cmd=="minimize"){WindowState=FormWindowState.Minimized;return true;}
        if(!full){Notify("appstatus","Для этого действия включи полный доступ.");return true;}
        if(cmd=="show"&&WindowState==FormWindowState.Minimized){WindowState=FormWindowState.Normal;Activate();}
        if(cmd=="handoff"){StopOpera();RevokeBrowsers();}
        if(cmd=="browser-cancel"){RevokeBrowsers();return true;}
        if((cmd=="color"||cmd=="desk-see"||cmd=="desk-button"||cmd=="look")&&!Directory.Exists(Path.Combine(Root,"vision"))){Notify("appstatus","Установи модуль зрения.");return true;}
        return false;
    }
    internal static void MapSprite(CoreWebView2 core){Map(core);}
}

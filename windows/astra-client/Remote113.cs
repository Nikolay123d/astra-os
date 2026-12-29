// Optional managed remote browser. No client RPC, desktop bridge, page capture
// or model integration. Never map the trusted local shell into this WebView.
using System;
using System.IO;
using System.Drawing;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;
using Microsoft.Win32;

internal sealed partial class ChatWindow {
    RemoteSurface113 remote113;
    internal static string RemoteOrigin113(string input){
        Uri u;
        if(String.IsNullOrEmpty(input)||input.Length>260||!Uri.TryCreate(input,UriKind.Absolute,out u)||
           !String.Equals(input,"https://"+u.IdnHost,StringComparison.OrdinalIgnoreCase)&&
           !String.Equals(input,"https://"+u.IdnHost+"/",StringComparison.OrdinalIgnoreCase)||
           u.HostNameType!=UriHostNameType.Dns||u.IsLoopback||u.Host.IndexOf('.')<1||
           u.Host.EndsWith(".")||u.Host.EndsWith(".local")||u.Host.EndsWith(".localhost")||
           u.Host.Contains("_"))return "";
        return "https://"+u.IdnHost;
    }
    static string AdminEndpoint113(){
        try{
            using(var baseKey=RegistryKey.OpenBaseKey(RegistryHive.LocalMachine,RegistryView.Registry64))
            using(var key=baseKey.OpenSubKey(@"SOFTWARE\AstraOS\RemoteBrowser",false)){
                if(key==null)return "";
                return RemoteOrigin113(key.GetValue("Endpoint","",RegistryValueOptions.DoNotExpandEnvironmentNames) as string);
            }
        }catch{return "";}
    }
    void Remote113(string action){
        if(action!="open"&&action!="status")return;
        if(remote113!=null&&!remote113.IsDisposed){
            if(action=="open"&&entered){remote113.WindowState=FormWindowState.Normal;remote113.Activate();}
            remote113.Publish();return;
        }
        var endpoint=AdminEndpoint113();
        Notify("remote113",endpoint.Length==0?"OFF":"CONFIGURED "+endpoint);
        if(action!="open"||endpoint.Length==0||!entered)return;
        if(MessageBox.Show(this,"Открыть отдельную сессию на "+endpoint+"? Поставщик сервиса обрабатывает действия в удалённом браузере. Вход выполняешь ты. Доступ к чату и управлению ПК не предоставляется.",
            "Облачный браузер",MessageBoxButtons.YesNo,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)!=DialogResult.Yes)return;
        var panel=new RemoteSurface113(this,endpoint);
        remote113=panel;
        panel.FormClosed+=delegate{
            if(remote113==panel)remote113=null;
            if(!IsDisposed&&IsHandleCreated)Notify("remote113",panel.ClosedConfirmed?"CLOSED":"UNCONFIRMED");
        };
        bool wasManual=userControl;
        StopOpera();RevokeBrowsers();Handoff();
        try{panel.ShowDialog(this);}
        finally{
            panel.Dispose();
            if(!wasManual&&!IsDisposed){
                if(!full){userControl=false;Notify("control","AGENT_CONTROL");}
                else Notify("appstatus","Удалённое окно закрыто. Верни управление Астре кнопкой в браузере.");
            }
        }
    }

    sealed class RemoteSurface113:Form{
        readonly ChatWindow client;
        readonly string endpoint;
        readonly WebView2 viewer=new WebView2{Dock=DockStyle.Fill,Visible=false};
        readonly Label label=new Label{Dock=DockStyle.Fill,TextAlign=ContentAlignment.MiddleLeft,Padding=new Padding(12,0,0,0)};
        readonly Button manual=new Button{Text="Ручной вход",Width=136,Dock=DockStyle.Right};
        readonly Button resume=new Button{Text="Вернуть управление",Width=185,Dock=DockStyle.Right};
        readonly Button finish=new Button{Text="Завершить",Width=125,Dock=DockStyle.Right};
        CoreWebView2Environment env;
        CoreWebView2 web;
        string state="CONNECTING",pending="";
        bool closing,disposed;
        string proof="";
        TaskCompletionSource<bool> response;
        public bool ClosedConfirmed;
        public RemoteSurface113(ChatWindow c,string origin){
            client=c;endpoint=origin;
            Text="Облачный браузер · "+new Uri(origin).Host;
            MinimumSize=new Size(880,580);Size=new Size(1150,760);
            StartPosition=FormStartPosition.CenterParent;
            BackColor=Color.FromArgb(9,24,39);ForeColor=Color.White;
            var top=new Panel{Height=57,Dock=DockStyle.Top};
            foreach(var b in new[]{manual,resume,finish}){b.FlatStyle=FlatStyle.Flat;b.BackColor=Color.FromArgb(18,65,81);b.Enabled=false;}
            top.Controls.AddRange(new Control[]{label,manual,resume,finish});
            Controls.Add(viewer);Controls.Add(top);
            label.Text="Проверяю подключение…";
            Shown+=async (s,e)=>await Connect();
            manual.Click+=async (s,e)=>{if(state=="ACTIVE")await Send("manual","MANUAL");};
            resume.Click+=async(s,e)=>{
                if(state!="MANUAL")return;
                if(MessageBox.Show(this,"Вход завершён? Разрешить удалённому сервису продолжить работу в этой сессии?","Возврат управления",MessageBoxButtons.YesNo,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)==DialogResult.Yes)
                    await Send("resume","ACTIVE");
            };
            finish.Click+=delegate{Close();};
            FormClosing+=async (s,e)=>{
                if(disposed)return;
                e.Cancel=true;
                if(closing)return;
                closing=true;viewer.Visible=false;finish.Enabled=false;
                if(response!=null)response.TrySetResult(false);
                try{
                    if(web!=null){
                        web.Stop();
                        await Send("close","CLOSED");
                        try{await Task.WhenAny(web.Profile.ClearBrowsingDataAsync(),Task.Delay(1800));}catch{}
                    }
                }catch{}
                disposed=true;
                if(!IsDisposed)BeginInvoke((Action)Close);
            };
        }
        internal void Publish(){
            if(!client.IsDisposed&&client.IsHandleCreated)client.Notify("remote113",state);
        }
        void Fail(){
            if(IsDisposed||closing)return;
            state="FAILED";Publish();viewer.Visible=false;
            manual.Enabled=resume.Enabled=false;finish.Enabled=true;
            label.Text="Сессия не подтверждена. Закрой окно.";
        }
        async Task Connect(){
            try{
                Publish();
                env=await CoreWebView2Environment.CreateAsync(RuntimeFolder(),Path.Combine(Profile,"RemoteWebView2"));
                if(closing||IsDisposed)return;
                var opts=env.CreateCoreWebView2ControllerOptions();
                opts.IsInPrivateModeEnabled=true;
                await viewer.EnsureCoreWebView2Async(env,opts);
                if(closing||IsDisposed)return;
                web=viewer.CoreWebView2;
                if(!web.Profile.IsInPrivateModeEnabled){Fail();return;}
                web.Settings.AreHostObjectsAllowed=false;
                web.Settings.IsWebMessageEnabled=false;
                web.Settings.AreDevToolsEnabled=false;
                web.Settings.AreDefaultContextMenusEnabled=false;
                web.Settings.IsPasswordAutosaveEnabled=false;
                web.Settings.IsGeneralAutofillEnabled=false;
                web.Settings.AreDefaultScriptDialogsEnabled=false;
                web.PermissionRequested+=(s,e)=>e.State=CoreWebView2PermissionState.Deny;
                web.NewWindowRequested+=(s,e)=>e.Handled=true;
                web.DownloadStarting+=(s,e)=>e.Cancel=true;
                web.LaunchingExternalUriScheme+=(s,e)=>e.Cancel=true;
                web.BasicAuthenticationRequested+=(s,e)=>e.Cancel=true;
                web.ClientCertificateRequested+=(s,e)=>{e.Handled=true;e.Cancel=true;};
                web.NavigationStarting+=(s,e)=>{
                    if(response==null||e.Uri!=pending||e.IsRedirected||e.IsUserInitiated)e.Cancel=true;
                };
                web.AddWebResourceRequestedFilter("*",CoreWebView2WebResourceContext.All);
                web.WebResourceRequested+=(s,e)=>{
                    var uri=e.Request.Uri;
                    if(!uri.StartsWith(endpoint+"/",StringComparison.OrdinalIgnoreCase)||
                       (uri.StartsWith(endpoint+"/astra/v1/session/",StringComparison.OrdinalIgnoreCase)&&
                        (uri!=pending||e.Request.Method!="POST"||e.ResourceContext!=CoreWebView2WebResourceContext.Document)))
                        e.Response=env.CreateWebResourceResponse(null,403,"Forbidden","");
                };
                web.WebResourceResponseReceived+=(s,e)=>{
                    if(response!=null&&e.Request.Uri==pending&&e.Request.Method=="POST"&&e.Response.StatusCode==200){
                        try{proof=e.Response.Headers.GetHeader("X-Astra-Session-State");}catch{proof="";}
                    }
                };
                web.NavigationCompleted+=(s,e)=>{
                    if(response!=null&&web.Source==pending)response.TrySetResult(e.IsSuccess&&e.HttpStatusCode==200);
                };
                web.ProcessFailed+=(s,e)=>Fail();
                await Send("open","MANUAL");
            }catch{Fail();}
        }
        async Task Send(string op,string required){
            bool ending=op=="close";
            if(disposed||IsDisposed||(!ending&&(closing||response!=null)))return;
            var task=new TaskCompletionSource<bool>(TaskCreationOptions.RunContinuationsAsynchronously);
            response=task;pending=endpoint+"/astra/v1/session/"+op;proof="";
            viewer.Visible=false;manual.Enabled=resume.Enabled=false;
            label.Text=ending?"Завершаю сессию…":"Жду подтверждения сервера…";
            try{
                var bytes=Encoding.UTF8.GetBytes("{}");
                var request=env.CreateWebResourceRequest(pending,"POST",new MemoryStream(bytes),"Content-Type: application/json\r\nX-Astra-Client: 1\r\nCache-Control: no-store\r\n");
                web.NavigateWithWebResourceRequest(request);
                await Task.WhenAny(task.Task,Task.Delay(ending?2800:12000));
                if(task!=response||disposed||IsDisposed)return;
                if(!task.Task.IsCompleted||!task.Task.Result||proof!=required||pending!=web.Source){web.Stop();Fail();return;}
                state=required;Publish();
                if(ending){ClosedConfirmed=true;return;}
                label.Text=state=="MANUAL"?"Управляешь ты · сессия на паузе":"Управляет удалённый сервис";
                manual.Enabled=state=="ACTIVE";resume.Enabled=state=="MANUAL";finish.Enabled=true;
                viewer.Visible=true;
            }catch{Fail();}
            finally{if(response==task){response=null;pending="";}}
        }
    }
}

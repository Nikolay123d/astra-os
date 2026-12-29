using System;
using System.IO;
using System.IO.Compression;
using System.Diagnostics;
using System.Security.Cryptography;
using System.Windows.Forms;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Media;
using System.Threading;
using System.Threading.Tasks;
using System.Net;
using System.Linq;
using System.Collections.Generic;
using Microsoft.Win32;

[assembly:System.Reflection.AssemblyVersion("1.1.1.0")]
[assembly:System.Reflection.AssemblyFileVersion("1.1.1.0")]
[assembly:System.Reflection.AssemblyInformationalVersion("1.1.1-rc2")]
[assembly:System.Reflection.AssemblyProduct("Astra OS")]
[assembly:System.Reflection.AssemblyTitle("Astra OS • Установка и обновление")]

partial class Setup:Form {
    const string VersionName="1.1.1-rc2",Asset="AstraOS-1.1.0-Chess.zip";
    static readonly string[] Sources={
        "https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/downloads/"+Asset,
        "https://github.com/Nikolay123d/nikolaj-dev-landing/releases/download/v1.1.0-windows-beta/"+Asset};
    class Blob {
        public string Name,Hash;
        public long Size;
        public Blob(string name,long size,string hash){Name=name;Size=size;Hash=hash.ToUpperInvariant();}
    }
    class Entry {
        public string Part,Hash,Name;
        public long Size;
        public bool Reuse;
    }
    readonly string root;
    readonly bool test;
    readonly string app,previous;
    readonly Button go=new Button(),cancel=new Button(),sound=new Button();
    readonly Label state=new Label(),detail=new Label(),info=new Label(),heading=new Label();
    readonly CheckBox chess=new CheckBox();
    readonly ProgressBar bar=new ProgressBar();
    readonly System.Windows.Forms.Timer slides=new System.Windows.Forms.Timer{Interval=80};
    readonly Stopwatch animation=Stopwatch.StartNew();
    readonly SoundPlayer music=new SoundPlayer();
    readonly Color aqua=Color.FromArgb(106,240,223),soft=Color.FromArgb(175,202,214);
    readonly string[] captions={"Беседа голосом","На рабочем столе","Окно браузера","Время за работу","Шахматы","Локальный ИИ","Память Астры"};
    readonly string[] descriptions={
        "Включи микрофон и начни разговор с Астрой.",
        "Сверни чат. Астра останется поверх открытых окон.",
        "Попроси Астру открыть браузер или найти нужную страницу.",
        "Когда появляется задача, Астра садится за свой компьютер.",
        "Разбирай позиции и тренируйся со Stockfish.",
        "Загрузи модель один раз и общайся без интернета.",
        "Астра учитывает твои предпочтения. Память можно очистить."};
    Image portrait;
    bool working,done,muted,locked;
    volatile bool stopping;
    int phase;
    long lastPaint;
    volatile HttpWebRequest activeRequest;
    static Stream Resource(string name){return typeof(Setup).Assembly.GetManifestResourceStream(name);}
    static string DefaultRoot(){return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"AstraOS");}
    Setup(string folder,bool testing){
        root=folder;test=testing;app=Path.Combine(root,"App");previous=Path.Combine(root,"Previous");
        bool update=File.Exists(Path.Combine(app,"AstraOS.exe"));
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        Text="Astra OS  ·  "+(update?"Обновление":"Установка");
        StartPosition=FormStartPosition.CenterScreen;AutoScaleMode=AutoScaleMode.Dpi;AutoScaleDimensions=new SizeF(96,96);
        ClientSize=new Size(780,490);FormBorderStyle=FormBorderStyle.FixedSingle;MaximizeBox=false;
        BackColor=Color.FromArgb(6,16,28);ForeColor=Color.White;DoubleBuffered=true;
        Font=new Font("Segoe UI",10);
        LabelAt(new Label(),30,24,280,29,"A S T R A   /   O S",12,aqua,true);
        LabelAt(new Label(),30,56,315,24,"WINDOWS x64     /     "+VersionName,9,soft,false);
        LabelAt(heading,30,108,435,51,update?"Обновить Астру":"Установить Астру",22,ForeColor,true);
        LabelAt(info,32,169,405,85,update?
            "Закрой приложение перед обновлением. История, настройки, ключи и модели сохранятся в профиле.":
            "Голос, 3D-персонаж и локальный движок входят в комплект. Модель можно скачать после установки. Ключ необязателен.",11,soft,false);
        chess.SetBounds(33,263,415,36);chess.Text="Шахматы  ·  Stockfish и распознавание доски";
        chess.Checked=!update||File.Exists(Path.Combine(app,"OperaBoard.exe"));chess.ForeColor=aqua;
        Controls.Add(chess);
        LabelAt(state,32,305,416,46,"Установка для текущего пользователя",10,ForeColor,true);
        LabelAt(detail,32,353,420,48,@"%LOCALAPPDATA%\AstraOS",9,soft,false);
        bar.SetBounds(34,334,398,8);bar.Visible=false;bar.MarqueeAnimationSpeed=28;Controls.Add(bar);
        ButtonAt(go,32,416,235,48,update?"Обновить":"Установить",true);go.Click+=Start;
        ButtonAt(cancel,280,416,150,48,"Отмена",false);cancel.Click+=(s,e)=>Close();
        ButtonAt(sound,596,20,155,35,"",false);
        var audio=Resource("music.wav");
        muted=File.Exists(Path.Combine(root,"setup.muted"));sound.Visible=audio!=null;
        if(audio!=null)music.Stream=audio;
        sound.Text=muted?"Включить звук":"Выключить звук";
        sound.Click+=(s,e)=>{
            muted=!muted;
            try{
                Directory.CreateDirectory(root);SafeFolder(root);
                var p=Path.Combine(root,"setup.muted");
                if(muted){if(!File.Exists(p))using(File.Open(p,FileMode.CreateNew)){}}
                else if(File.Exists(p))File.Delete(p);
            }catch{sound.AccessibleDescription="Не удалось сохранить выбор звука.";}
            Play();
        };
        var image=Resource("hero.png");
        if(image!=null)using(image)using(var raw=Image.FromStream(image))portrait=new Bitmap(raw,new Size(260,260));
        if(portrait==null)portrait=Icon.ToBitmap();
        slides.Tick+=(s,e)=>{if(WindowState!=FormWindowState.Minimized)Invalidate(new Rectangle(ClientSize.Width*3/5,60,ClientSize.Width*2/5,ClientSize.Height-60));};
        Shown+=(s,e)=>{if(!test){slides.Start();if(audio!=null)Play();}};
        FormClosing+=(s,e)=>{
            if(!working)return;e.Cancel=true;
            if(locked)return;
            stopping=true;cancel.Enabled=false;cancel.Text="Отменяю…";
            var req=activeRequest;if(req!=null)req.Abort();
        };
        FormClosed+=(s,e)=>{slides.Dispose();if(!test)music.Stop();music.Dispose();portrait.Dispose();};
        AcceptButton=go;CancelButton=cancel;
    }
    void LabelAt(Label l,int x,int y,int w,int h,string text,float size,Color color,bool bold){
        l.SetBounds(x,y,w,h);l.Text=text;l.Font=new Font("Segoe UI",size,bold?FontStyle.Bold:FontStyle.Regular);
        l.ForeColor=color;Controls.Add(l);
    }
    void ButtonAt(Button b,int x,int y,int w,int h,string text,bool primary){
        b.SetBounds(x,y,w,h);b.Text=text;b.FlatStyle=FlatStyle.Flat;b.Cursor=Cursors.Hand;
        b.FlatAppearance.BorderColor=Color.FromArgb(35,69,87);b.FlatAppearance.BorderSize=primary?0:1;
        b.BackColor=primary?aqua:Color.FromArgb(13,34,50);b.ForeColor=primary?BackColor:Color.White;
        Controls.Add(b);
    }
    void Play(){
        try{
            if(muted)music.Stop();else music.PlayLooping();
            sound.Text=muted?"Включить звук":"Выключить звук";
        }catch{sound.Enabled=false;sound.Text="Звук недоступен";}
    }
    protected override void OnPaint(PaintEventArgs e){
        base.OnPaint(e);if(portrait==null)return;
        var g=e.Graphics;g.ScaleTransform(ClientSize.Width/780f,ClientSize.Height/490f);
        g.SmoothingMode=SmoothingMode.AntiAlias;
        using(var path=new GraphicsPath()){
            path.AddEllipse(408,18,408,381);
            using(var glow=new PathGradientBrush(path)){
                glow.CenterColor=Color.FromArgb(24,104,121);glow.SurroundColors=new[]{BackColor};g.FillPath(glow,path);
            }
        }
        double t=animation.Elapsed.TotalSeconds;
        int k=(int)(t/5)%captions.Length;
        int alpha=(int)(255*Math.Min(1,Math.Min(5-t%5,t%5)*3));
        if(t<1||test)alpha=255;
        using(var pen=new Pen(Color.FromArgb(100,82,210,210))){
            g.DrawEllipse(pen,493,91,240,240);g.DrawEllipse(pen,485,83,256,256);
            g.DrawArc(pen,478,76,270,270,(float)(t*18),95);}
        int dy=(int)(Math.Sin(t*1.6)*5);g.DrawImage(portrait,510,106+dy,206,206);
        using(var b=new SolidBrush(Color.FromArgb(alpha,Color.White)))
        using(var h=new Font("Segoe UI",19,FontStyle.Bold,GraphicsUnit.Pixel))
        using(var p=new Font("Segoe UI",15,GraphicsUnit.Pixel))
        using(var f=new StringFormat{Alignment=StringAlignment.Center}){
            g.DrawString(captions[k],h,b,new RectangleF(464,352,298,35),f);
            b.Color=Color.FromArgb(alpha,soft);
            g.DrawString(descriptions[k],p,b,new RectangleF(478,388,270,63),f);
            for(int i=0;i<captions.Length;i++){
                b.Color=i==k?aqua:Color.FromArgb(38,72,89);g.FillEllipse(b,553+19*i,458,7,7);
            }
        }
    }
    async void Start(object s,EventArgs e){
        if(working)return;
        if(done){
            try{Process.Start(Path.Combine(app,"AstraOS.exe"));Close();}
            catch{state.Text="Не получилось запустить Астру. Попробуй ещё раз.";}
            return;
        }
        bool selection=chess.Checked;
        working=true;stopping=locked=false;cancel.Enabled=true;go.Enabled=chess.Enabled=false;
        bar.Visible=true;go.Text="Подожди…";heading.Text=Directory.Exists(app)?"Обновляем Астру":"Устанавливаем Астру";
        try{
            await Task.Run(()=>Install(selection));
            done=true;heading.Text="Астра готова";go.Text="Запустить Астру";cancel.Text="Закрыть";
            info.Text="Ярлык Astra OS создан на рабочем столе. Открой приложение, чтобы выбрать модель.";
            detail.Text=skipped?"Шахматы пропущены. Их можно добавить повторной установкой.":"Версия "+VersionName+" установлена.";
            state.Text="Установка завершена";
        }catch(Exception ex){
            heading.Text=stopping?"Установка отменена":"Не удалось установить";
            go.Text="Повторить";chess.Enabled=true;cancel.Text="Закрыть";
            info.Text=UserMessage(ex);detail.Text="Чаты, модели и настройки остаются в профиле.";
            state.Text="Шаг "+phase+" из 9";if(skipped)chess.Checked=false;
        }finally{bar.Visible=false;working=false;go.Enabled=cancel.Enabled=true;}
    }
    class Problem:Exception{public Problem(string message):base(message){}}
    string UserMessage(Exception ex){
        if(stopping||ex is OperationCanceledException)return "Изменения отменены.";
        if(ex is Problem)return ex.Message;
        if(ex is UnauthorizedAccessException)return "Нет доступа к папке установки. Проверь разрешения текущего пользователя.";
        if(ex is IOException)return "Не удалось записать файлы. Проверь место на диске и закрой Астру.";
        return "Не удалось проверить компоненты. Повтори установку.";
    }
    static readonly string[] stages={"","Проверка установленной версии","Проверка свободного места","Резервное копирование","Проверка компонентов","Загрузка нужных файлов","Распаковка и перенос","Обновление приложения","Проверка целостности","Завершение"};
    void Check(){if(stopping)throw new OperationCanceledException();}
    void Step(int n,string label){phase=n;lastPaint=0;Report(label,0,0,null);}
    void Report(string label,long count,long total,Stopwatch watch,long resume=0){
        Check();int number=phase;
        long ms=watch==null?0:watch.ElapsedMilliseconds;
        if(watch!=null&&ms-lastPaint<110&&count!=total&&lastPaint>0)return;
        lastPaint=watch==null?0:Math.Max(1L,ms);
        if(test)return;
        var line="";
        int pct=total>0?(int)Math.Min(100,100d*count/total):0;
        if(total>0){
            line=String.Format("{0:0.0} МБ из {1:0.0} МБ   ·   {2}%",count/1e6,total/1e6,pct);
            if(ms>=1000&&count>resume&&count<total){
                double rate=(count-resume)*1000d/ms;
                line+=String.Format("   ·   {0:0.0} МБ/с\nОсталось примерно {1:0} с",rate/1e6,Math.Ceiling((total-count)/rate));
            }
        }else line="Выполняется…";
        BeginInvoke((Action)delegate{
            info.Text="Шаг "+number+" из 9\n"+stages[number];
            state.Text=label;detail.Text=line;
            bar.Style=total>0?ProgressBarStyle.Continuous:ProgressBarStyle.Marquee;
            bar.Value=pct;
        });
    }
    static bool HasWebView(){
        foreach(var hive in new[]{Registry.CurrentUser,Registry.LocalMachine})
        foreach(var key in new[]{@"SOFTWARE\Microsoft\EdgeUpdate\Clients",@"SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients"}){
            using(var clients=hive.OpenSubKey(key)){
                if(clients==null)continue;
                foreach(var k in clients.GetSubKeyNames())using(var item=clients.OpenSubKey(k)){
                    Version v;
                    if(item!=null&&Convert.ToString(item.GetValue("name")).IndexOf("WebView2",StringComparison.OrdinalIgnoreCase)>=0 &&
                       Version.TryParse(Convert.ToString(item.GetValue("pv")),out v)&&v.Major>=109)return true;
                }
            }
        }
        return false;
    }
    static void SafeFolder(string dir){
        var d=new DirectoryInfo(dir);
        if(d.Exists&&(d.Attributes&FileAttributes.ReparsePoint)!=0)throw new Problem("Папка установки является ссылкой. Проверь расположение.");
    }
    static void RemoveTree(string dir){
        if(!Directory.Exists(dir))return;
        SafeFolder(dir);
        foreach(var sub in Directory.GetDirectories(dir))RemoveTree(sub);
        foreach(var file in Directory.GetFiles(dir))File.Delete(file);
        Directory.Delete(dir);
    }
    static string Target(string folder,string name){
        var p=Path.GetFullPath(Path.Combine(folder,name.Replace('/','\\')));
        if(name.Contains(":")||Path.IsPathRooted(name)||name.Split('/','\\').Contains("..")||!p.StartsWith(folder+"\\",StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException();
        return p;
    }
    List<Entry> Manifest(){
        var entries=new List<Entry>();
        using(var r=new StreamReader(Resource("manifest.tsv"))){
            string s;
            while((s=r.ReadLine())!=null){
                if(String.IsNullOrWhiteSpace(s))continue;
                var a=s.Split('\t');
                if(a.Length!=4||a[1].Length!=64||(a[0]!="core"&&a[0]!="chess"))throw new InvalidDataException();
                var f=new Entry{Part=a[0],Hash=a[1].ToUpperInvariant(),Size=long.Parse(a[2]),Name=a[3]};
                Target(app,f.Name);entries.Add(f);
            }
        }
        if(!entries.Any(x=>x.Name=="AstraOS.exe")||!entries.Any(x=>x.Name=="OperaBoard.exe"))throw new InvalidDataException();
        return entries;
    }
    readonly byte[] buffer=new byte[512*1024];
    static string Digest(byte[] hash){return BitConverter.ToString(hash).Replace("-","");}
    string Sum(string path){
        using(var sha=SHA256.Create())using(var fs=File.OpenRead(path)){
            int n;while((n=fs.Read(buffer,0,buffer.Length))>0){Check();sha.TransformBlock(buffer,0,n,null,0);}
            sha.TransformFinalBlock(buffer,0,0);return Digest(sha.Hash);
        }
    }
    bool Valid(string dir,Entry e){
        string path=Target(dir,e.Name);
        var file=new FileInfo(path);
        if(!file.Exists||file.Length!=e.Size||(file.Attributes&FileAttributes.ReparsePoint)!=0)return false;
        for(var d=file.Directory;d!=null&&d.FullName!=dir;d=d.Parent)SafeFolder(d.FullName);
        return Sum(path)==e.Hash;
    }
    long Copy(Stream from,Stream to,long required,string label,long offset=0){
        long n=0;var sw=Stopwatch.StartNew();lastPaint=0;
        long total=required>=0?offset+required:required;
        Report(label,offset,total,null);
        while(required<0||n<required){
            Check();
            int len=from.Read(buffer,0,required<0?buffer.Length:(int)Math.Min(buffer.Length,required-n));
            if(len==0){if(required>=0&&n<required)throw new EndOfStreamException();break;}
            if(required<0&&offset+n+len>100000000)throw new InvalidDataException();
            to.Write(buffer,0,len);n+=len;Report(label,offset+n,total,sw,offset);
        }
        return n;
    }
    bool skipped;
    int networkCalls,reused;
    long spaceOverride=-1;
    bool fault;
    string adjacent,origin;
    Func<int,DialogResult> resolve;
    DialogResult Choice(Exception ex,int attempt){
        Check();
        if(resolve!=null)return resolve(attempt);
        if(test)throw new Problem("Нет проверенного комплекта шахмат рядом с установщиком.");
        return (DialogResult)Invoke((Func<DialogResult>)(()=>{
            using(var prompt=new Form{Text="Шахматы · необязательный компонент",ClientSize=new Size(520,176),
                StartPosition=FormStartPosition.CenterParent,BackColor=BackColor,ForeColor=ForeColor,Font=Font,FormBorderStyle=FormBorderStyle.FixedDialog,MaximizeBox=false,MinimizeBox=false}){
                prompt.Controls.Add(new Label{Bounds=new Rectangle(20,18,480,83),Text=(ex is InvalidDataException?
                    "Файл шахмат не прошёл проверку SHA-256.":"Не удалось получить шахматный модуль.")+
                    "\nМожно повторить загрузку, пропустить шахматы или отменить установку."});
                var labels=new[]{"Повторить","Пропустить","Отменить"};
                var results=new[]{DialogResult.Retry,DialogResult.Ignore,DialogResult.Cancel};
                for(int i=0;i<3;i++)prompt.Controls.Add(new Button{Bounds=new Rectangle(18+i*166,112,151,42),Text=labels[i],
                    DialogResult=results[i],BackColor=Color.FromArgb(17,52,67),ForeColor=Color.White,FlatStyle=FlatStyle.Flat});
                return prompt.ShowDialog(this);
            }
        }));
    }
    void Download(string uri,string partial){
        long start=File.Exists(partial)?new FileInfo(partial).Length:0;
        var request=(HttpWebRequest)WebRequest.Create(uri);
        request.Timeout=13000;request.ReadWriteTimeout=20000;request.UserAgent="AstraOS-Setup/"+VersionName;
        request.AutomaticDecompression=DecompressionMethods.None;
        if(start>0)request.AddRange(start);
        activeRequest=request;networkCalls++;
        try{
            using(var response=(HttpWebResponse)request.GetResponse()){
                bool append=response.StatusCode==HttpStatusCode.PartialContent;
                if(!test&&response.ResponseUri.Scheme!="https")throw new InvalidDataException();
                long length=response.ContentLength;
                if(append){
                    string range=response.Headers["Content-Range"]??"";
                    if(length<=0||range!="bytes "+start+"-"+(start+length-1)+"/"+(start+length))throw new InvalidDataException();
                }else if(response.StatusCode!=HttpStatusCode.OK)throw new InvalidDataException();
                if(length>100000000||start>100000000)throw new InvalidDataException();
                using(var output=File.Open(partial,append?FileMode.Append:FileMode.Create,FileAccess.Write,FileShare.None))
                using(var input=response.GetResponseStream())Copy(input,output,length,append?"Докачиваю шахматы и Stockfish":"Загружаю шахматы и Stockfish",append?start:0);
            }
        }catch(WebException e){
            var response=e.Response as HttpWebResponse;
            if(response!=null){if((int)response.StatusCode==416)File.Delete(partial);response.Close();}
            throw;
        }finally{activeRequest=null;}
    }
    string Chess(Blob p){
        string file=Path.Combine(adjacent??AppDomain.CurrentDomain.BaseDirectory,Asset);
        var cache=Path.Combine(root,"Downloads");SafeFolder(cache);Directory.CreateDirectory(cache);
        var zip=Path.Combine(cache,p.Hash+".zip");var partial=zip+".part";
        foreach(string path in new[]{zip,partial})if(File.Exists(path)&&(File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0)throw new IOException();
        if(File.Exists(zip)){if(Sum(zip)==p.Hash)return zip;File.Delete(zip);}
        for(int attempt=0;;attempt++){
            Check();
            try{
                if(attempt==0&&File.Exists(file)){
                    if(Sum(file)==p.Hash)return file;
                    throw new InvalidDataException();
                }
                if(test&&origin==null)throw new IOException();
                if(!File.Exists(partial)||Sum(partial)!=p.Hash){
                    ServicePointManager.SecurityProtocol=SecurityProtocolType.Tls12;
                    foreach(var uri in origin!=null?new[]{origin}:Sources){
                        try{Download(uri,partial);break;}
                        catch(Exception){Check();if(uri==Sources.Last()||origin!=null)throw;}
                    }
                }
                if(Sum(partial)!=p.Hash){File.Delete(partial);throw new InvalidDataException();}
                File.Move(partial,zip);return zip;
            }catch(Exception ex){
                Check();
                var decision=Choice(ex,attempt);
                if(decision==DialogResult.Retry)continue;
                if(decision==DialogResult.Ignore){skipped=true;return null;}
                stopping=true;Check();
            }
        }
    }
    static void Shortcut(string dest){
        var folder=Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
        string link=Path.Combine(folder,"Astra OS.lnk"),fresh=Path.Combine(folder,".astra-"+Guid.NewGuid().ToString("N")+".lnk");
        try{
            dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
            dynamic sc=shell.CreateShortcut(fresh);sc.TargetPath=Path.Combine(dest,"AstraOS.exe");sc.WorkingDirectory=dest;
            sc.IconLocation=Path.Combine(dest,"Astra.ico")+",0";sc.Description="Astra OS";sc.Save();
            if(File.Exists(link))File.Replace(fresh,link,null);else File.Move(fresh,link);
        }finally{try{File.Delete(fresh);}catch{}}
    }
    void Commit(string stage,string work){
        Check();
        if(!test)Invoke((Action)delegate{locked=true;cancel.Enabled=false;cancel.Text="Завершаю…";});
        Check();
        string older=Path.Combine(work,"Previous");
        bool update=Directory.Exists(app);
        if(update&&Directory.Exists(previous)){
            SafeFolder(previous);
            if(!File.Exists(Path.Combine(previous,"AstraOS.exe")))throw new Problem("Проверь папку Previous в каталоге AstraOS.");
            Directory.Move(previous,older);
        }
        try{
            if(update)Directory.Move(app,previous);
            try{
                Directory.Move(stage,app);
                if(fault)throw new Problem("Контрольная проверка отката.");
                if(!test)Shortcut(app);
            }catch{
                if(Directory.Exists(app)&&!Directory.Exists(stage))Directory.Move(app,stage);
                if(update)Directory.Move(previous,app);
                throw;
            }
        }catch{
            if(Directory.Exists(older)&&!Directory.Exists(previous))Directory.Move(older,previous);
            throw;
        }
    }
    void Smoke(string stage,string temp,bool withChess){
        string imports="client,ssl,PIL.Image,listener,local_engine,preferences,tools.tools"+(withChess?",chess_tools,chess_vision,opera_match":"");
        var pi=new ProcessStartInfo(Path.Combine(stage,"runtime","python.exe"),"-B -X utf8 -c \"import "+imports+"\""){
            WorkingDirectory=stage,UseShellExecute=false,CreateNoWindow=true};
        pi.EnvironmentVariables["LOCALAPPDATA"]=temp;pi.EnvironmentVariables.Remove("PYTHONPATH");pi.EnvironmentVariables.Remove("PYTHONHOME");
        using(var proc=Process.Start(pi)){
            var watch=Stopwatch.StartNew();
            while(!proc.WaitForExit(200))if(stopping||watch.Elapsed.TotalSeconds>100){
                try{proc.Kill();proc.WaitForExit(2000);}catch{}
                Check();throw new Problem("Проверка среды заняла слишком много времени.");
            }
            if(proc.ExitCode!=0)throw new Problem("Не удалось запустить среду Астры. Прежняя версия сохранена.");
        }
    }
    static string Component(string name){
        if(name.StartsWith("web/"))return "Интерфейс и 3D-персонаж";
        if(name.StartsWith("engine/"))return "Локальный ИИ";
        if(name.Contains("vosk")||name.Contains("speech")||name.Contains("voice")||name.Contains("silero"))return "Голос и микрофон";
        if(name.Contains("chess")||name.Contains("onnx"))return "Шахматы и распознавание доски";
        return "Файлы приложения";
    }
    static string FileVersion(string app){
        var stamp=Path.Combine(app,"installed.version");
        if(File.Exists(stamp)&&new FileInfo(stamp).Length<80){
            string v=File.ReadAllText(stamp).Trim();
            if(System.Text.RegularExpressions.Regex.IsMatch(v,"^[0-9]+[.][0-9]+[.][0-9]+(?:-[a-zA-Z0-9]+)?$"))return v;
        }
        var exe=Path.Combine(app,"AstraOS.exe");
        return File.Exists(exe)?(FileVersionInfo.GetVersionInfo(exe).FileVersion??"ранняя сборка"):"";
    }
    static void RequireSpace(long free,long wanted){
        if(free<wanted)throw new Problem(String.Format("Недостаточно места. Требуется {0:0} МБ, свободно {1:0} МБ.",Math.Ceiling(wanted/1e6),Math.Floor(free/1e6)));
    }
    void Install(bool withChess){
        skipped=false;reused=0;networkCalls=0;
        if(!Environment.Is64BitOperatingSystem)throw new Problem("Нужна Windows x64.");
        Step(1,"Проверяю папку установки");
        Directory.CreateDirectory(root);SafeFolder(root);SafeFolder(app);SafeFolder(previous);
        using(var lease=File.Open(Path.Combine(root,"installer.lock"),FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None)){
            if(!test&&Process.GetProcessesByName("AstraOS").Any())throw new Problem("Закрой Астру перед обновлением.");
            if(!Directory.Exists(app)&&File.Exists(Path.Combine(previous,"AstraOS.exe")))Directory.Move(previous,app);
            string version=FileVersion(app);
            Step(1,version==""?"Новая установка":version==VersionName?"Повторная установка":version+"  →  "+VersionName);
            Step(2,"Рассчитываю объём новой версии");
            var list=Manifest().Where(f=>withChess||f.Part!="chess").ToList();
            bool web=!HasWebView();
            string profile=Path.Combine(root,"Profile");SafeFolder(profile);
            var saved=Directory.Exists(profile)?Directory.GetFiles(profile).Where(path=>
                new[]{".dpapi",".sqlite3",".enc"}.Contains(Path.GetExtension(path).ToLowerInvariant())||
                path.EndsWith(".sqlite3-wal")).ToList():new List<string>();
            var legacy=new List<Entry>();
            foreach(string parent in new[]{"local-ai","models"}){
                string models=Path.Combine(app,parent);SafeFolder(models);
                if(parent=="local-ai"){models=Path.Combine(models,"models");SafeFolder(models);}
                if(!Directory.Exists(models))continue;
                foreach(string file in Directory.GetFiles(models,"*.gguf")){
                    string rel=file.Substring(app.Length+1);
                    legacy.Add(new Entry{Part="user",Name=rel,Size=new FileInfo(file).Length});
                }
            }
            long needed=list.Sum(x=>x.Size)+legacy.Sum(x=>x.Size)+saved.Sum(x=>new FileInfo(x).Length)+parts.Sum(x=>x.Size)+
                (withChess?70000000:0)+(web?650000000:100000000);
            RequireSpace(spaceOverride>=0?spaceOverride:new DriveInfo(Path.GetPathRoot(root)).AvailableFreeSpace,needed);
            string work=Path.Combine(root,"s-"+Guid.NewGuid().ToString("N").Substring(0,12));
            if(Directory.Exists(work))throw new IOException();
            string stage=Path.Combine(work,"App");Directory.CreateDirectory(stage);
            try{
                Step(3,saved.Count>0?"Сохраняю настройки и базу памяти":"Профиль не требует копирования");
                var backup=Path.Combine(work,"Backup");
                if(saved.Count>0){
                    Directory.CreateDirectory(backup);
                    foreach(var path in saved){
                        Check();if((File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0)throw new IOException();
                        string copy=Path.Combine(backup,Path.GetFileName(path));File.Copy(path,copy);
                        if(Sum(path)!=Sum(copy))throw new Problem("Не удалось проверить резервную копию профиля.");
                    }
                }
                Step(4,"Сверяю версии и контрольные суммы");
                foreach(var f in legacy){
                    string path=Target(app,f.Name);if((File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0)throw new IOException();
                    f.Hash=Sum(path);f.Reuse=true;
                }
                var sw=Stopwatch.StartNew();
                long size=list.Sum(f=>f.Size),doneBytes=0;
                foreach(var f in list){
                    Check();f.Reuse=Valid(app,f);doneBytes+=f.Size;
                    if(f.Reuse)reused++;
                    Report(Component(f.Name),doneBytes,size,sw);
                }
                Step(5,"Подбираю необходимые компоненты");
                var packages=new Dictionary<string,string>();
                using(var fs=File.OpenRead(Application.ExecutablePath)){
                    fs.Position=fs.Length-parts.Sum(x=>x.Size);
                    foreach(var p in parts){
                        Check();
                        if(p.Name=="webview"?!web&&!test:!list.Any(f=>f.Part==p.Name&&!f.Reuse)){
                            fs.Position+=p.Size;continue;
                        }
                        if(p.Name=="chess"&&p.Size==0){
                            string path=Chess(p);
                            if(path==null){withChess=false;list.RemoveAll(f=>f.Part=="chess");}
                            else packages.Add(p.Name,path);
                            continue;
                        }
                        string file=Path.Combine(work,p.Name+(p.Name=="webview"?".exe":".zip"));
                        using(var output=File.Create(file))Copy(fs,output,p.Size,p.Name=="webview"?"Microsoft WebView2":"Читаю установочный пакет");
                        if(Sum(file)!=p.Hash.ToUpperInvariant())throw new Problem("Не совпала контрольная сумма. Скачай установщик заново.");
                        packages.Add(p.Name,file);
                    }
                }
                Step(6,"Подготавливаю приложение");
                list.AddRange(legacy);size=list.Sum(f=>f.Size);doneBytes=0;
                sw.Restart();
                foreach(var group in list.GroupBy(f=>f.Part)){
                    using(var z=packages.ContainsKey(group.Key)?ZipFile.OpenRead(packages[group.Key]):null){
                        foreach(var f in group){
                            Check();
                            string target=Target(stage,f.Name);Directory.CreateDirectory(Path.GetDirectoryName(target));
                            if(f.Reuse)File.Copy(Target(app,f.Name),target);
                            else{
                                var member=z.GetEntry(f.Name);
                                if(member==null||member.Length!=f.Size)throw new InvalidDataException();
                                using(var input=member.Open())using(var stream=File.Open(target,FileMode.CreateNew,FileAccess.Write)){
                                    long left=f.Size;
                                    while(left>0){
                                        int n=input.Read(buffer,0,(int)Math.Min(buffer.Length,left));if(n==0)throw new EndOfStreamException();
                                        stream.Write(buffer,0,n);left-=n;
                                        Report(Component(f.Name),doneBytes+f.Size-left,size,sw);
                                    }
                                }
                            }
                            doneBytes+=f.Size;Report(Component(f.Name),doneBytes,size,sw);
                        }
                    }
                }
                Step(7,"Подключаю компоненты приложения");
                File.WriteAllText(Path.Combine(stage,"installed.version"),VersionName);
                if(web&&!test){
                    Step(7,"Устанавливаю Microsoft WebView2");
                    using(var p=Process.Start(new ProcessStartInfo(packages["webview"],"/silent /install"){UseShellExecute=false,CreateNoWindow=true})){
                        if(!p.WaitForExit(270000)||!HasWebView())throw new Problem("Не удалось установить WebView2. Проверь подключение и повтори установку.");
                    }
                }
                Step(8,"Проверяю собранное приложение");doneBytes=0;sw.Restart();
                foreach(var f in list){
                    if(!Valid(stage,f))throw new Problem("Проверка файлов не пройдена. Повтори установку.");
                    doneBytes+=f.Size;Report(Component(f.Name),doneBytes,size,sw);
                }
                Step(8,"Проверяю запуск локальной среды");
                Smoke(stage,work,withChess);
                Step(9,"Сохраняю рабочую версию");
                if(!test&&Process.GetProcessesByName("AstraOS").Any())throw new Problem("Закрой Астру и повтори установку.");
                if(Directory.Exists(backup)){
                    string last=Path.Combine(root,"ProfileBackup");SafeFolder(last);
                    string old=Path.Combine(work,"OldBackup");if(Directory.Exists(last))Directory.Move(last,old);
                    try{Directory.Move(backup,last);}
                    catch{if(Directory.Exists(old))Directory.Move(old,last);throw;}
                }
                Commit(stage,work);
            }finally{try{RemoveTree(work);}catch{}}
        }
    }
    static void Assert(bool condition,string label){
        if(!condition)throw new Problem("Тест не пройден · "+label);
    }
    void Verify(){
        Install(true);
        Assert(File.Exists(Path.Combine(app,"AstraOS.exe")),"install");
        Assert(File.Exists(Path.Combine(app,"OperaBoard.exe")),"chess");
    }
#if SETUP_QA
    void QA(){
        string output=AppDomain.CurrentDomain.BaseDirectory;
        string log=Path.Combine(output,"qa.txt");
        File.WriteAllText(log,"Isolated setup QA\n");
        Action<string> note=x=>File.AppendAllText(log,"PASS "+x+"\n");
        CreateControl();
        using(var b=new Bitmap(ClientSize.Width,ClientSize.Height)){
            using(var g=Graphics.FromImage(b)){g.Clear(BackColor);OnPaint(new PaintEventArgs(g,ClientRectangle));}
            foreach(Control c in Controls){
                if(c!=bar&&(c!=sound||music.Stream!=null))c.DrawToBitmap(b,c.Bounds);
            }
            b.Save(Path.Combine(output,"installer.png"),System.Drawing.Imaging.ImageFormat.Png);
        }
        note("UI render");
        spaceOverride=0;
        try{Install(false);throw new Exception();}catch(Problem ex){Assert(ex.Message.Contains("Недостаточно"),"space");}
        spaceOverride=-1;note("insufficient space");
        stopping=true;
        try{Install(true);throw new Exception();}catch(OperationCanceledException){}
        stopping=false;note("cancel");
        if(Environment.GetEnvironmentVariable("SETUP_QA_NET_ONLY")=="1"){
            Directory.CreateDirectory(root);
            Directory.CreateDirectory(Path.Combine(root,"Downloads"));
            adjacent=root;
            RangeQA(note,output);
            return;
        }
        Verify();note("fresh install and Python imports");
        string profile=Path.Combine(root,"Profile");Directory.CreateDirectory(profile);
        string[] names={"profile.dpapi","memory.sqlite3","model.gguf","voice.settings","preferences.enc"};
        foreach(string name in names)File.WriteAllText(Path.Combine(profile,name),"fixture "+name);
        File.WriteAllText(Path.Combine(app,"installed.version"),"1.1.0");
        var marker=Path.Combine(app,"qa.marker");File.WriteAllText(marker,"old");
        adjacent=root;
        fault=true;
        try{Install(true);throw new Exception();}catch(Problem ex){Assert(ex.Message.Contains("отката"),"fault");}
        fault=false;
        Assert(File.ReadAllText(marker)=="old","rollback");
        note("injected post-swap fault and recovery");
        Install(true);
        Assert(FileVersion(app)==VersionName&&File.Exists(Path.Combine(previous,"qa.marker")),"upgrade");
        Assert(networkCalls==0&&reused==Manifest().Count,"all files reused");
        note("upgrade offline, no network, reused "+reused+" entries");
        foreach(string name in names)Assert(File.ReadAllText(Path.Combine(profile,name))=="fixture "+name,"profile");
        Assert(File.ReadAllText(Path.Combine(root,"ProfileBackup","profile.dpapi"))=="fixture profile.dpapi","profile backup");
        note("profile preserved and backup verified");
        string board=Path.Combine(app,"OperaBoard.exe");File.WriteAllText(board,"broken");
        File.WriteAllText(Path.Combine(root,Asset),"bad archive");
        resolve=i=>DialogResult.Cancel;
        try{Install(true);throw new Exception();}catch(OperationCanceledException){}
        stopping=false;Assert(File.ReadAllText(board)=="broken","non-destructive cancellation");
        note("corrupt component detected, cancel without replacement");
        adjacent=output;Install(true);
        Assert(File.ReadAllBytes(board).Length>1000&&networkCalls==0,"repair");
        note("reinstall repairs damaged chess from adjacent package");
        File.WriteAllText(board,"broken");
        adjacent=root;resolve=i=>DialogResult.Ignore;
        Install(true);Assert(skipped&&!File.Exists(board),"skip");
        note("optional failure skipped and base validated");
        RangeQA(note,output);
    }
    void RangeQA(Action<string> note,string output){
        origin=Environment.GetEnvironmentVariable("SETUP_QA_URL");
        Assert(origin!=null&&origin.StartsWith("http://127.0.0.1:"),"loopback");
        File.Delete(Path.Combine(root,Asset));
        var module=parts.First(x=>x.Name=="chess");
        var partial=Path.Combine(root,"Downloads",module.Hash+".zip.part");
        using(var input=File.OpenRead(Path.Combine(output,Asset)))
        using(var fixture=File.Create(partial))Copy(input,fixture,1048576,"fixture");
        resolve=i=>i==0?DialogResult.Retry:DialogResult.Cancel;
        networkCalls=0;
        var file=Chess(module);
        Assert(networkCalls==2&&Sum(file)==module.Hash,"retry and resume");
        note("503, retry, 206 with Range and SHA-256 verified");
    }
#endif
    [STAThread] static int Main(string[] args){
        Application.EnableVisualStyles();
        bool check=args.Contains("--verify");
#if SETUP_QA
        check=check||args.Contains("--qa");
#endif
        if(check){
            var temp=Path.Combine(Path.GetTempPath(),"a-"+Guid.NewGuid().ToString("N").Substring(0,12));
            if(Directory.Exists(temp))return 2;
            try{
                using(var form=new Setup(temp,true)){
#if SETUP_QA
                    if(args.Contains("--qa"))form.QA();else
#endif
                    form.Verify();
                }
                return 0;
            }catch(Exception e){
#if SETUP_QA
                File.WriteAllText(Application.ExecutablePath+".trace.txt",e.ToString());
#endif
                try{File.WriteAllText(Application.ExecutablePath+".failure.txt",e.GetType().Name+" · "+(e is Problem?e.Message:"Ошибка проверки"));}catch{}
                return 2;
            }finally{try{RemoveTree(temp);}catch{}}
        }
        Application.Run(new Setup(DefaultRoot(),false));return 0;
    }
}

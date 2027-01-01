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
[assembly:System.Reflection.AssemblyFileVersion("1.1.1.127")]
[assembly:System.Reflection.AssemblyInformationalVersion("1.1.1-rc12.7")]
[assembly:System.Reflection.AssemblyProduct("Astra OS")]
[assembly:System.Reflection.AssemblyTitle("Astra OS • Установка и обновление")]

partial class Setup:Form {
    const string VersionName="1.1.1-rc12.7",Asset="AstraOS-1.1.0-Chess.zip";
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
    // Keep the validated EXE open from hashing through extraction. The ZIP reader
    // must see offset zero at the ZIP header and EOF before the WebView installer.
    sealed class Slice:Stream {
        readonly Stream file;
        readonly long start,length;
        public Slice(Stream file,long start,long size){
            if(start<0||size<=0||size>file.Length||start>file.Length-size)throw new InvalidDataException();
            this.file=file;this.start=start;length=size;Position=0;
        }
        public override bool CanRead{get{return true;}}
        public override bool CanSeek{get{return true;}}
        public override bool CanWrite{get{return false;}}
        public override long Length{get{return length;}}
        public override long Position{
            get{return file.Position-start;}
            set{
                if(value<0||value>length)throw new IOException("Outside package.");
                file.Position=start+value;
            }
        }
        public override long Seek(long offset,SeekOrigin origin){
            long basis;
            if(origin==SeekOrigin.Begin)basis=0;
            else if(origin==SeekOrigin.Current)basis=Position;
            else if(origin==SeekOrigin.End)basis=length;
            else throw new ArgumentOutOfRangeException("origin");
            Position=checked(basis+offset);return Position;
        }
        public override int Read(byte[] data,int offset,int count){
            long pos=Position;
            if(pos<0||pos>length)throw new IOException("Outside package.");
            return file.Read(data,offset,(int)Math.Min(count,length-pos));
        }
        public override void Flush(){}
        public override void SetLength(long value){throw new NotSupportedException();}
        public override void Write(byte[] data,int offset,int count){throw new NotSupportedException();}
    }
    readonly string root;
    readonly bool test;
    readonly string app,previous;
    // The setup runs without the client runtime. All artwork is embedded or drawn by GDI+.
    const int CanvasWidth=860,CanvasHeight=534;
    static readonly Color night=Color.FromArgb(6,17,43),aqua=Color.FromArgb(100,255,231),soft=Color.FromArgb(192,212,237);
    readonly Button go=new ActionButton(),cancel=new ActionButton(),sound=new ActionButton();
    readonly Label state=new Label(),detail=new Label(),info=new Label(),heading=new Label();
    readonly CheckBox chess=new CheckBox(),giga=new CheckBox();
    readonly TransferBar bar=new TransferBar();
    readonly System.Windows.Forms.Timer slides=new System.Windows.Forms.Timer{Interval=80};
    readonly Stopwatch animation=Stopwatch.StartNew();
    readonly SoundPlayer music=new SoundPlayer();
    readonly string[] captions={"Разговор с Астрой","Браузер","Управление ПК","Планировщик","Память Астры","Локальные модели","Шахматы","На рабочем столе"};
    readonly string[] descriptions={
        "Включи голосовой режим и скажи\n«Привет, Астра».",
        "Открывай вкладки и находи\nстраницы голосом.",
        "Выбирай, какими инструментами\nможет пользоваться Астра.",
        "Планируй неделю и добавляй\nнапоминания в чате.",
        "Сохраняй предпочтения и меняй\nзаписи в любое время.",
        "Загрузи модель один раз и общайся\nбез интернета.",
        "Добавь Stockfish для разбора\nпозиций и тренировок.",
        "Отправь 3D-персонажа на рабочий\nстол и сверни чат."};
    Image portrait,sky,orbit;
    bool working,done,muted,locked,voiceActive,wantVoice;
    string voiceNote="";
    volatile bool stopping,skipVoice;
    int phase;
    long lastPaint;
    volatile HttpWebRequest activeRequest;
    static Stream Resource(string name){return typeof(Setup).Assembly.GetManifestResourceStream(name);}
    static Image Art(string name,int w,int h){
        using(var s=Resource(name)){
            if(s==null)return null;
            using(var raw=Image.FromStream(s))return new Bitmap(raw,w,h);
        }
    }
    static string DefaultRoot(){return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"AstraOS");}
    Setup(string folder,bool testing){
        root=folder;test=testing;app=Path.Combine(root,"App");previous=Path.Combine(root,"Previous");
        bool update=File.Exists(Path.Combine(app,"AstraOS.exe"))||File.Exists(Path.Combine(previous,"AstraOS.exe"));
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        Text="Astra OS  ·  "+(update?"Обновление":"Установка");
        StartPosition=FormStartPosition.CenterScreen;AutoScaleMode=AutoScaleMode.Dpi;AutoScaleDimensions=new SizeF(96,96);
        ClientSize=new Size(CanvasWidth,CanvasHeight);FormBorderStyle=FormBorderStyle.FixedSingle;MaximizeBox=false;
        BackColor=night;ForeColor=Color.White;DoubleBuffered=true;
        Font=new Font("Segoe UI",10);
        LabelAt(new Label(),85,47,190,29,"ASTRA OS",14,ForeColor,true);
        var version=new Label{TextAlign=ContentAlignment.MiddleRight};
        LabelAt(version,268,46,167,30,"Windows x64   /   "+VersionName,9,soft,false);
        LabelAt(heading,50,106,392,49,update?"Обновить Астру":"Установить Астру",21,ForeColor,true);
        LabelAt(info,52,161,382,72,update?
            "Закрой Астру. Чаты, модели и ключи сохранятся. Выбранные ранее Whisper или Vosk останутся активными.":
            "Для старта ключи не нужны. Распознавание речи работает на ПК. Микрофон включается только в приложении.",10,soft,false);
        giga.SetBounds(55,234,385,30);giga.Text="  Скачать GigaAM v3  ·  русский  ·  до 247 МБ";
        giga.Checked=true;giga.ForeColor=aqua;giga.BackColor=night;giga.UseVisualStyleBackColor=false;giga.Cursor=Cursors.Hand;Controls.Add(giga);
        chess.SetBounds(55,267,380,30);chess.Text="  Шахматы со Stockfish  ·  дополнительно";
        chess.Checked=!update||File.Exists(Path.Combine(app,"OperaBoard.exe"))||(!Directory.Exists(app)&&File.Exists(Path.Combine(previous,"OperaBoard.exe")));
        chess.ForeColor=aqua;chess.BackColor=night;chess.UseVisualStyleBackColor=false;chess.Cursor=Cursors.Hand;Controls.Add(chess);
        LabelAt(state,52,309,386,28,"Установка для текущего пользователя",10,ForeColor,true);
        string destination=@"%LOCALAPPDATA%\AstraOS";
        if(update)try{
            string current=FileVersion(Directory.Exists(app)?app:previous);
            if(current.Length>0&&current.Length<24)destination=current+"   →   "+VersionName+"\n"+destination;
        }catch(IOException){}catch(UnauthorizedAccessException){}
        LabelAt(detail,52,345,386,63,destination,10,soft,false);
        bar.SetBounds(55,246,375,16);bar.BackColor=night;bar.Visible=false;Controls.Add(bar);
        ButtonAt(go,53,425,232,51,update?"Обновить":"Установить",true);go.Click+=Start;
        ButtonAt(cancel,298,425,136,51,"Отмена",false);cancel.Click+=(s,e)=>Close();
        ButtonAt(sound,668,31,161,35,"",false);
        var audio=Resource("music.wav");
        muted=File.Exists(Path.Combine(root,"setup.muted"));sound.Visible=audio!=null;
        if(audio!=null)music.Stream=audio;
        sound.Text=muted?"Включить звук":"Выключить звук";
        sound.Click+=(s,e)=>ToggleAudio();
        sky=Art("hero.png",CanvasWidth,CanvasHeight);
        portrait=Art("portrait.png",240,240)??Icon.ToBitmap();
        orbit=Art("orbit.png",344,219);
        slides.Tick+=(s,e)=>{
            if(WindowState==FormWindowState.Minimized)return;
            Invalidate(new Rectangle(ClientSize.Width*55/100,ClientSize.Height*14/100,ClientSize.Width*45/100,ClientSize.Height*86/100));
            if(bar.Visible&&working)bar.Animate();
        };
        Shown+=(s,e)=>{if(!test){slides.Start();if(audio!=null)Play();}};
        FormClosing+=(s,e)=>{
            if(!working)return;e.Cancel=true;
            if(voiceActive){
                skipVoice=true;cancel.Enabled=false;cancel.Text="Останавливаю";
                state.Text="Останавливаю загрузку голоса…";
                return;
            }
            if(locked)return;
            stopping=true;cancel.Enabled=false;cancel.Text="Отменяю…";
            var req=activeRequest;if(req!=null)req.Abort();
        };
        FormClosed+=(s,e)=>{slides.Dispose();if(!test)music.Stop();music.Dispose();portrait.Dispose();if(sky!=null)sky.Dispose();if(orbit!=null)orbit.Dispose();};
        AcceptButton=go;CancelButton=cancel;
    }
    void LabelAt(Label l,int x,int y,int w,int h,string text,float size,Color color,bool bold){
        l.SetBounds(x,y,w,h);l.Text=text;l.Font=new Font("Segoe UI",size,bold?FontStyle.Bold:FontStyle.Regular);
        l.UseMnemonic=false;l.BackColor=night;l.ForeColor=color;Controls.Add(l);
    }
    void ButtonAt(Button b,int x,int y,int w,int h,string text,bool primary){
        b.SetBounds(x,y,w,h);b.Text=text;b.FlatStyle=FlatStyle.Flat;b.Cursor=Cursors.Hand;
        b.FlatAppearance.BorderSize=0;
        ((ActionButton)b).Primary=primary;
        b.Font=new Font("Segoe UI",primary?12:h<40?9:11,primary?FontStyle.Bold:FontStyle.Regular);
        b.UseVisualStyleBackColor=false;b.BackColor=night;b.ForeColor=primary?night:Color.White;
        Controls.Add(b);
    }
    void ToggleAudio(){
        muted=!muted;
        try{
            Directory.CreateDirectory(root);SafeFolder(root);
            var p=Path.Combine(root,"setup.muted");
            if(muted){if(!File.Exists(p))using(File.Open(p,FileMode.CreateNew)){}}
            else if(File.Exists(p))File.Delete(p);
        }catch{sound.AccessibleDescription="Не удалось сохранить выбор звука.";}
        Play();
    }
    void Play(){
        try{
            if(!test){if(muted)music.Stop();else music.PlayLooping();}
            sound.Text=muted?"Включить звук":"Выключить звук";
        }catch{sound.Enabled=false;sound.Text="Звук недоступен";}
    }
    static GraphicsPath Box(int x,int y,int w,int h,int radius){
        int d=radius*2;
        var path=new GraphicsPath();
        path.AddArc(x,y,d,d,180,90);path.AddArc(x+w-d,y,d,d,270,90);
        path.AddArc(x+w-d,y+h-d,d,d,0,90);path.AddArc(x,y+h-d,d,d,90,90);path.CloseFigure();
        return path;
    }
    class ActionButton:Button{
        public bool Primary;
        bool over;
        protected override void OnMouseEnter(EventArgs e){over=true;base.OnMouseEnter(e);Invalidate();}
        protected override void OnMouseLeave(EventArgs e){over=false;base.OnMouseLeave(e);Invalidate();}
        protected override void OnPaint(PaintEventArgs e){
            var g=e.Graphics;g.SmoothingMode=SmoothingMode.AntiAlias;
            bool high=over&&Enabled;
            var fill=Primary&&Enabled?aqua:Color.FromArgb(13,34,69);
            var end=Primary&&Enabled?Color.FromArgb(49,219,232):Color.FromArgb(19,32,63);
            using(var box=Box(1,1,Width-3,Height-3,Height/4))
            using(var bg=new LinearGradientBrush(ClientRectangle,high?ControlPaint.Light(fill):fill,end,50f))
            using(var pen=new Pen(high||Focused?aqua:Primary?fill:Color.FromArgb(78,116,162),1.25f)){
                g.FillPath(bg,box);g.DrawPath(pen,box);
            }
            TextRenderer.DrawText(g,Text,Font,ClientRectangle,Enabled?ForeColor:soft,TextFormatFlags.HorizontalCenter|TextFormatFlags.VerticalCenter);
            if(Focused&&ShowFocusCues)ControlPaint.DrawFocusRectangle(g,new Rectangle(8,6,Width-16,Height-12),ForeColor,fill);
        }
    }
    class TransferBar:Control{
        public int Value=-1;
        int offset;
        public TransferBar(){DoubleBuffered=true;AccessibleRole=AccessibleRole.ProgressBar;}
        public void Animate(){offset=(offset+7)%(Width+Width/3);Invalidate();}
        protected override void OnPaint(PaintEventArgs e){
            var g=e.Graphics;g.SmoothingMode=SmoothingMode.AntiAlias;
            using(var box=Box(0,1,Width-1,Height-2,(Height-2)/2))
            using(var track=new SolidBrush(Color.FromArgb(30,53,89)))
            using(var gradient=new LinearGradientBrush(ClientRectangle,Color.FromArgb(147,114,255),aqua,0f)){
                g.FillPath(track,box);g.SetClip(box);
                int fill=Value<0?Width:Width*Value/100;
                if(Value<0)g.FillRectangle(gradient,offset-Width/3,0,Width/3,Height);
                else{
                    g.FillRectangle(gradient,0,0,fill,Height);
                    using(var glint=new SolidBrush(Color.FromArgb(80,255,255,255)))g.FillRectangle(glint,offset-Width/3,0,Math.Max(0,Math.Min(26,fill-offset+Width/3)),Height);
                }
            }
        }
    }
    // Each card has its own vector scene. Keep repainting inexpensive while extracting.
    static void Emblem(Graphics g,int slide,int alpha,double t){
        var save=g.Save();g.TranslateTransform(744,281);
        using(var halo=new SolidBrush(Color.FromArgb(alpha,night)))
        using(var p=new Pen(Color.FromArgb(alpha,aqua),2.6f)){
            g.FillEllipse(halo,-35,-35,70,70);g.DrawEllipse(p,-35,-35,70,70);
            p.LineJoin=LineJoin.Round;p.StartCap=p.EndCap=LineCap.Round;
            switch(slide){
            case 0:
                for(int i=-4;i<=4;i++){
                    int h=(int)(3+(15-3*Math.Abs(i))*(.65+.35*Math.Sin(t*6+i)));
                    g.DrawLine(p,i*5,-h,i*5,h);
                }break;
            case 1:
                g.DrawEllipse(p,-18,-18,36,36);g.DrawEllipse(p,-8,-18,16,36);
                g.DrawLine(p,-17,-5,17,-5);g.DrawLine(p,-17,5,17,5);break;
            case 2:
                g.DrawPolygon(p,new[]{new Point(-14,-18),new Point(-9,12),new Point(-2,6),new Point(7,19),new Point(13,15),new Point(4,2),new Point(14,0)});break;
            case 3:
                g.DrawRectangle(p,-17,-14,34,30);g.DrawLine(p,-17,-5,17,-5);
                g.DrawLine(p,-8,-18,-8,-10);g.DrawLine(p,8,-18,8,-10);
                g.DrawLines(p,new[]{new Point(-6,4),new Point(-2,9),new Point(7,1)});break;
            case 4:
                g.DrawBezier(p,0,17,-40,-10,-9,-25,0,-10);
                g.DrawBezier(p,0,17,40,-10,9,-25,0,-10);break;
            case 5:
                g.DrawRectangle(p,-13,-13,26,26);g.DrawRectangle(p,-6,-6,12,12);
                for(int i=0;i<4;i++){for(int x=-8;x<=8;x+=8)g.DrawLine(p,x,13,x,18);g.RotateTransform(90);}break;
            case 6:
                g.DrawEllipse(p,-8,-19,16,16);g.DrawLine(p,-9,-2,9,-2);
                for(int side=-1;side<=1;side+=2)g.DrawBezier(p,side*6,-2,side*5,7,side*11,8,side*13,12);
                g.DrawRectangle(p,-15,12,30,6);break;
            case 7:
                g.DrawRectangle(p,-19,-14,38,26);g.DrawLine(p,0,12,0,18);g.DrawLine(p,-9,18,9,18);
                g.DrawLine(p,-6,-1,6,-1);g.DrawLine(p,0,-7,0,5);break;
            }
        }
        g.Restore(save);
    }
    // Miniature diagrams in the carousel are illustrative, never installation metrics.
    void SceneCard(Graphics g,int slide,int alpha,double t){
        if(slide==0)return;
        var snap=g.Save();
        g.TranslateTransform(558,160+(int)(Math.Sin(t*1.6)*4));
        using(var path=Box(0,0,202,123,12))
        using(var p=new Pen(Color.FromArgb(alpha,aqua),2))
        using(var fill=new SolidBrush(Color.FromArgb(alpha,night))){
            g.FillPath(fill,path);g.DrawPath(p,path);
            p.LineJoin=LineJoin.Round;p.StartCap=p.EndCap=LineCap.Round;
            p.Color=Color.FromArgb(alpha,74,113,166);g.DrawLine(p,1,23,200,23);
            fill.Color=Color.FromArgb(alpha,aqua);
            for(int i=0;i<3;i++)g.FillEllipse(fill,162+i*11,9,5,5);
            p.Color=fill.Color;
            switch(slide){
            case 1:
                g.DrawEllipse(p,88,31,26,26);g.DrawEllipse(p,95,31,12,26);
                g.DrawLine(p,88,44,114,44);
                using(var query=Box(19,66,164,22,10))g.DrawPath(p,query);
                g.DrawEllipse(p,28,72,8,8);g.DrawLine(p,35,79,39,83);
                int n=(int)(t%6*7);
                for(int i=0;i<Math.Min(16,n);i++)g.DrawLine(p,51+i*6,75,51+i*6,79);
                break;
            case 2:
                for(int i=0;i<3;i++){
                    int y=36+i*26;
                    g.DrawLine(p,30,y,160,y);fill.Color=Color.FromArgb(alpha,night);
                    int x=(int)(92+44*Math.Sin(.8*t+i*2.35));
                    g.FillEllipse(fill,x-6,y-6,12,12);g.DrawEllipse(p,x-6,y-6,12,12);
                }break;
            case 3:
                for(int i=0;i<7;i++){
                    fill.Color=Color.FromArgb(alpha,i==2?aqua:Color.FromArgb(43,83,128));
                    using(var tile=Box(16+i*25,33,20,20,4))g.FillPath(fill,tile);
                }
                g.DrawEllipse(p,22,65,13,13);g.DrawLines(p,new[]{new Point(25,71),new Point(28,74),new Point(32,69)});
                g.DrawLine(p,47,72,149,72);g.DrawEllipse(p,22,89,13,13);g.DrawLine(p,47,96,98,96);break;
            case 4:
                for(int i=0;i<3;i++){
                    using(var row=Box(22,34+i*24,140-i*9,17,5))g.DrawPath(p,row);
                    g.FillEllipse(fill,28,40+i*24,6,6);g.DrawLine(p,43,43+i*24,128-i*18,43+i*24);
                }break;
            case 5:
                for(int i=0;i<3;i++)for(int j=0;j<4;j++)for(int h=0;h<3;h++){
                    p.Color=Color.FromArgb(90*alpha/255,148,174,255);
                    g.DrawLine(p,26+i*47,43+j*18,73+i*47,50+h*18);
                }
                for(int i=0;i<4;i++)for(int j=0;j<4;j++){
                    fill.Color=Color.FromArgb(alpha,(i+j+(int)t)%3==0?Color.FromArgb(211,143,255):aqua);
                    g.FillEllipse(fill,22+i*47,39+j*18,8,8);
                }break;
            case 6:
                for(int i=0;i<8;i++)for(int j=0;j<8;j++){
                    fill.Color=Color.FromArgb(alpha,(i+j)%2==0?Color.FromArgb(189,240,255):Color.FromArgb(55,93,158));
                    g.FillRectangle(fill,57+i*11,28+j*11,11,11);
                }
                for(int j=0;j<2;j++)for(int i=0;i<8;i++){
                    fill.Color=Color.FromArgb(alpha,j==0?night:aqua);
                    g.FillEllipse(fill,59+11*i,29+j*77,7,9);g.FillEllipse(fill,59+11*i,41+j*55,7,7);
                }break;
            case 7:
                g.DrawEllipse(p,62,93,78,11);g.DrawEllipse(p,75,96,52,5);
                g.DrawLine(p,87,108,115,108);break;
            }
        }
        g.Restore(snap);
    }
    void DrawScene(Graphics g,double t){
        int k=(int)(t/6)%captions.Length;
        int alpha=t<1?255:(int)(255*Math.Min(1,Math.Min(6-t%6,t%6)*3));
        g.SmoothingMode=SmoothingMode.AntiAlias;g.InterpolationMode=InterpolationMode.HighQualityBicubic;
        if(sky!=null)g.DrawImage(sky,0,0,CanvasWidth,CanvasHeight);
        using(var bg=new SolidBrush(night))
        using(var line=new Pen(Color.FromArgb(106,202,234)))
        using(var sheet=Box(27,25,433,483,21)){
            g.FillPath(bg,sheet);g.DrawPath(line,sheet);
            line.Color=Color.FromArgb(48,85,118);g.DrawLine(line,55,91,431,91);g.DrawLine(line,55,292,431,292);
            var star=new[]{new Point(65,46),new Point(69,56),new Point(79,60),new Point(69,64),new Point(65,75),new Point(61,64),new Point(51,60),new Point(61,56)};
            bg.Color=aqua;g.FillPolygon(bg,star);
            using(var card=Box(485,85,347,380,21)){
                bg.Color=night;g.FillPath(bg,card);
                var state=g.Save();g.SetClip(card);
                if(orbit!=null)g.DrawImage(orbit,485,85,347,245);
                g.Restore(state);line.Color=Color.FromArgb(159,170,253);g.DrawPath(line,card);
            }
            int dy=(int)(Math.Sin(t*1.6)*4);
            line.Color=aqua;line.Width=2;g.DrawArc(line,547,98,222,222,(float)t*16,60);
            line.Color=Color.FromArgb(191,158,253);g.DrawArc(line,547,98,222,222,180+(float)t*16,55);
            if(k==0)g.DrawImage(portrait,568,117+dy,181,181);
            else{
                SceneCard(g,k,alpha,t);
                if(k==7)g.DrawImage(portrait,629,194+dy,59,59);
                else g.DrawImage(portrait,527,118+dy,68,68);
            }
            Emblem(g,k,alpha,t);
            using(var h=new Font("Segoe UI",21,FontStyle.Bold,GraphicsUnit.Pixel))
            using(var p=new Font("Segoe UI",15,GraphicsUnit.Pixel))
            using(var f=new StringFormat{Alignment=StringAlignment.Center}){
                bg.Color=Color.FromArgb(alpha,Color.White);
                g.DrawString(captions[k],h,bg,new RectangleF(489,340,338,34),f);
                bg.Color=Color.FromArgb(alpha,soft);
                g.DrawString(descriptions[k],p,bg,new RectangleF(493,376,330,56),f);
            }
            for(int i=0;i<captions.Length;i++){
                bg.Color=i==k?aqua:Color.FromArgb(58,85,129);
                if(i==k)g.FillRectangle(bg,585+20*i,438,15,5);
                else g.FillEllipse(bg,590+20*i,438,5,5);
            }
        }
    }
    protected override void OnPaint(PaintEventArgs e){
        base.OnPaint(e);if(portrait==null)return;
        var g=e.Graphics;g.ScaleTransform(ClientSize.Width/(float)CanvasWidth,ClientSize.Height/(float)CanvasHeight);
        DrawScene(g,test?1:animation.Elapsed.TotalSeconds);
    }
    async void Start(object s,EventArgs e){
        if(working)return;
        if(done){
            try{Process.Start(new ProcessStartInfo(Path.Combine(app,"AstraOS.exe")){WorkingDirectory=app});Close();}
            catch{state.Text="Не получилось запустить Астру. Попробуй ещё раз.";}
            return;
        }
        bool selection=chess.Checked;
        wantVoice=giga.Checked&&!test;voiceNote="";skipVoice=false;
        working=true;stopping=locked=false;cancel.Enabled=true;go.Enabled=chess.Enabled=false;
        chess.Visible=giga.Visible=false;bar.Value=-1;bar.Visible=true;bar.BringToFront();
        go.Text="Подожди…";heading.Text=Directory.Exists(app)?"Обновляем Астру":"Устанавливаем Астру";
        ShowTransfer(1,"Проверяю папку установки","Подготавливаю файлы…",-1);
        Refresh();
        try{
            await Task.Run(()=>Install(selection));
            done=true;heading.Text="Астра готова";go.Text="Запустить Астру";cancel.Text="Закрыть";
            info.Text="Ярлык Astra OS на рабочем столе. Распознаватель речи можно сменить в настройках.";
            detail.Text=(skipped?"Шахматы пропущены.":"Версия "+VersionName+" установлена.")+"\n"+voiceNote;
            state.Text="Установка завершена    ·    100 %";bar.Value=100;bar.Invalidate();
        }catch(Exception ex){
            heading.Text=stopping?"Установка отменена":"Не удалось установить";
            bar.Visible=false;go.Text="Повторить";chess.Enabled=chess.Visible=giga.Visible=giga.Enabled=true;cancel.Text="Закрыть";
            info.Text=UserMessage(ex);detail.Text="Чаты, модели и настройки остаются в профиле.";
            state.Text=phase>0?"Шаг "+phase+" из "+StepCount+"   ·   "+stages[phase]:"Проверка системы";if(skipped)chess.Checked=false;
        }finally{bar.Visible=done;voiceActive=false;working=false;go.Enabled=cancel.Enabled=true;}
    }
    class Problem:Exception{public Problem(string message):base(message){}}
    string UserMessage(Exception ex){
        if(stopping||ex is OperationCanceledException)return "Изменения отменены.";
        if(ex is Problem)return ex.Message;
        if(ex is UnauthorizedAccessException)return "Нет доступа к папке установки. Проверь разрешения текущего пользователя.";
        if(ex is IOException)return "Не удалось записать файлы. Проверь место на диске и закрой Астру.";
        return "Не удалось проверить компоненты. Повтори установку.";
    }
    static readonly string[] stages={"","Проверка системы","Версия и свободное место","Резервная копия","Проверка компонентов","Загрузка компонентов","Распаковка и перенос","Установка и обновление","Проверка целостности","Сохранение версии","Распознавание речи на ПК"};
    int StepCount{get{return wantVoice?10:9;}}
    void Check(){if(stopping)throw new OperationCanceledException();}
    void Step(int n,string label){phase=n;lastPaint=0;Report(label,0,0,null);}
    static int Percent(long count,long total){
        if(total<=0)return -1;
        return count>=total?100:(int)Math.Min(99,100d*count/total);
    }
    static string Stats(long count,long total,long ms,long resume){
        if(count==0&&total<=0)return "Идёт подготовка…";
        string text=total>0?String.Format("{0:0.0} из {1:0.0} МБ    ·    осталось {2:0.0} МБ",count/1e6,total/1e6,Math.Max(0,total-count)/1e6):
            String.Format("Получено {0:0.00} МБ    ·    размер неизвестен",count/1e6);
        if(ms>=1000&&count>resume){
            double rate=(count-resume)*1000d/ms;
            text+=String.Format("\n{0:0.00} МБ/с",rate/1e6);
            if(total>count)text+=String.Format("    ·    осталось около {0:0} с",Math.Ceiling((total-count)/rate));
        }
        return text;
    }
    void Report(string label,long count,long total,Stopwatch watch,long resume=0){
        Check();int number=phase;
        long ms=watch==null?0:watch.ElapsedMilliseconds;
        if(watch!=null&&ms-lastPaint<110&&count!=total&&lastPaint>0)return;
        lastPaint=watch==null?0:Math.Max(1L,ms);
        if(test){
#if SETUP_QA
            if(observeTransfer!=null&&number==5&&count>0&&count<total&&resume>0&&ms>=1000){
                ShowTransfer(number,label,Stats(count,total,ms,resume),Percent(count,total));
                observeTransfer();
            }
#endif
            return;
        }
        string line=Stats(count,total,ms,resume);
        int pct=Percent(count,total);
        BeginInvoke((Action)delegate{
            if(working&&!stopping)ShowTransfer(number,label,line,pct);
        });
    }
    void ShowTransfer(int number,string label,string line,int pct){
        info.Text="Шаг "+number+" из "+StepCount+"\n"+stages[number];
        state.Text=label+(pct<0?"":"    ·    "+pct+" %");detail.Text=line;
        bar.AccessibleName=state.Text;bar.Value=pct;bar.Invalidate();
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
    string Sum(string path,Action<long> progress=null){
        using(var fs=File.OpenRead(path))return Sum(fs,progress);
    }
    string Sum(Stream fs,Action<long> progress){
        using(var sha=SHA256.Create()){
            int n;while((n=fs.Read(buffer,0,buffer.Length))>0){Check();sha.TransformBlock(buffer,0,n,null,0);if(progress!=null)progress(fs.Position);}
            sha.TransformFinalBlock(buffer,0,0);return Digest(sha.Hash);
        }
    }
    bool Valid(string dir,Entry e,Action<long> progress=null){
        string path=Target(dir,e.Name);
        var file=new FileInfo(path);
        if(!file.Exists||file.Length!=e.Size||(file.Attributes&FileAttributes.ReparsePoint)!=0)return false;
        for(var d=file.Directory;d!=null&&d.FullName!=dir;d=d.Parent)SafeFolder(d.FullName);
        return Sum(path,progress)==e.Hash;
    }
    long Copy(Stream from,Stream to,long required,string label,long offset=0){
        long n=0;var sw=Stopwatch.StartNew();lastPaint=0;
        long total=required>=0?offset+required:required;
        Report(label,offset,total,null,offset);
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
    // Keep retry dialogs owned by this installer. Stop the animated background
    // while the modal is open, including on an update of an existing profile.
    DialogResult AskUser(Form prompt){
        bool restart=slides.Enabled;
        slides.Stop();
        try{
            prompt.ShowInTaskbar=false;
            prompt.BackColor=night;prompt.ForeColor=Color.White;
            prompt.Shown+=(s,e)=>{prompt.BringToFront();prompt.Activate();};
            foreach(Control c in prompt.Controls){
                if(c is Label){c.BackColor=night;((Label)c).UseMnemonic=false;}
                if(c is Button){((Button)c).UseVisualStyleBackColor=false;c.ForeColor=Color.White;}
            }
            return prompt.ShowDialog(this);
        }finally{if(restart&&!IsDisposed&&!Disposing)slides.Start();}
    }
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
                return AskUser(prompt);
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
            Step(5,start>0?"Возобновляю загрузку шахмат":"Подключаюсь к серверу шахмат");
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
        var cache=Path.Combine(root,"Downloads");
        var zip=Path.Combine(cache,p.Hash+".zip");var partial=zip+".part";
        for(int attempt=0;;attempt++){
            Check();
            try{
                SafeFolder(cache);Directory.CreateDirectory(cache);
                foreach(string path in new[]{zip,partial})if(File.Exists(path)&&(File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0)throw new IOException();
                if(File.Exists(zip)){if(Sum(zip)==p.Hash)return zip;File.Delete(zip);}
                if(attempt==0&&File.Exists(file)){
                    if(Sum(file)==p.Hash)return file;
                    throw new InvalidDataException();
                }
                if(test&&origin==null)throw new IOException();
                if(!File.Exists(partial)||Sum(partial)!=p.Hash){
                    if(File.Exists(partial)&&new FileInfo(partial).Length>100000000)File.Delete(partial);
                    ServicePointManager.SecurityProtocol=SecurityProtocolType.Tls12;
                    foreach(var uri in origin!=null?new[]{origin}:Sources){
                        try{
                            Download(uri,partial);
                            Step(5,"Проверяю SHA-256 шахмат");
                            if(Sum(partial)!=p.Hash){File.Delete(partial);throw new InvalidDataException();}
                            break;
                        }
                        catch(Exception){Check();if(uri==Sources.Last()||origin!=null)throw;}
                    }
                }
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
    // The base update is committed before the optional online step. Cancelling here
    // stops the ASR download only, leaving the verified base and built-in Vosk intact.
    string VoiceAttempt(){
        if(test||!wantVoice||root!=DefaultRoot())throw new InvalidOperationException();
        SafeFolder(root);SafeFolder(app);SafeFolder(Path.Combine(root,"Profile"));
        if(Process.GetProcessesByName("AstraOS").Any())return "busy";
        var pi=new ProcessStartInfo(Path.Combine(app,"runtime","python.exe"),
            "-B -I -u -X utf8 voice_setup116.py --install-giga"){
            WorkingDirectory=app,UseShellExecute=false,CreateNoWindow=true,
            RedirectStandardOutput=true,RedirectStandardInput=true};
        pi.EnvironmentVariables["LOCALAPPDATA"]=Path.GetDirectoryName(root);
        pi.EnvironmentVariables.Remove("PYTHONPATH");pi.EnvironmentVariables.Remove("PYTHONHOME");
        Step(10,"Проверяю выбор распознавателя");
        using(var proc=Process.Start(pi)){
            var elapsed=Stopwatch.StartNew();
            var clock=new Stopwatch();
            long first=0;
            string result="error";
            bool sent=false;
            long stopAt=0;
            try{
                var line=proc.StandardOutput.ReadLineAsync();
                while(true){
                    if(!sent&&(skipVoice||elapsed.Elapsed.TotalMinutes>30)){
                        sent=true;stopAt=elapsed.ElapsedMilliseconds;
                        try{proc.StandardInput.Close();}catch(IOException){}
                    }
                    if(sent&&elapsed.ElapsedMilliseconds-stopAt>35000)break;
                    if(!line.Wait(150))continue;
                    string message=line.Result;
                    if(message==null)break;
                    var fields=message.Split(' ');
                    long count,total;
                    if(fields.Length==2&&fields[0]=="result")result=fields[1];
                    if(!sent&&fields.Length==3&&fields[0]=="progress"&&
                        long.TryParse(fields[1],out count)&&long.TryParse(fields[2],out total)&&
                        count>=0&&count<=total&&total<=250000000){
                        if(total==0||count==total){
                            clock.Reset();Step(10,"Проверяю файлы и запуск GigaAM");
                        }else{
                            if(!clock.IsRunning){first=count;clock.Start();lastPaint=0;}
                            Report("Загружаю GigaAM v3",count,total,clock,first);
                        }
                    }
                    line=proc.StandardOutput.ReadLineAsync();
                }
                if(!proc.WaitForExit(3000))return "error";
                if(proc.ExitCode!=0&&result!="space"&&result!="cancelled")return "error";
                return result;
            }finally{
                if(!proc.HasExited){
                    try{proc.StandardInput.Close();}catch{}
                    if(!proc.WaitForExit(30000))try{proc.Kill();proc.WaitForExit(2000);}catch{}
                }
            }
        }
    }
    void VoiceAfterCommit(){
        if(test||!wantVoice)return;
        voiceNote="GigaAM пропущена. Можно скачать позже.";
        try{
            Invoke((Action)delegate{
                voiceActive=true;cancel.Enabled=true;cancel.Text="Пропустить";
                heading.Text="Настраиваем речь";
                go.Text="Астра установлена";
                ShowTransfer(10,"Проверяю файлы GigaAM","Микрофон не используется.",-1);
            });
            while(!skipVoice){
                string result;
                try{result=VoiceAttempt();}catch{result="error";}
                if(result=="ready"){voiceNote="GigaAM v3 готова к распознаванию речи.";return;}
                if(result=="whisper"){voiceNote="Сохранён твой выбор Whisper.";return;}
                if(result=="vosk"){voiceNote="Сохранён твой выбор Vosk.";return;}
                if(skipVoice||result=="cancelled")return;
                string message=result=="space"?"Не хватило места для голосового пакета.":
                    result=="busy"?"Закрой Астру перед загрузкой распознавателя.":
                    "Не удалось загрузить или проверить GigaAM. Проверь подключение к интернету.";
                var choice=(DialogResult)Invoke((Func<DialogResult>)(()=>{
                    if(skipVoice)return DialogResult.Cancel;
                    using(var prompt=new Form{Text="Распознавание речи · GigaAM v3",ClientSize=new Size(500,182),
                        StartPosition=FormStartPosition.CenterParent,BackColor=BackColor,ForeColor=ForeColor,
                        Font=Font,FormBorderStyle=FormBorderStyle.FixedDialog,MaximizeBox=false,MinimizeBox=false}){
                        prompt.Controls.Add(new Label{Bounds=new Rectangle(20,16,460,99),Text=message+
                            "\nАстра уже установлена. Можно пропустить загрузку и добавить голосовой пакет позже в настройках."});
                        var retry=new Button{Bounds=new Rectangle(20,124,222,40),Text="Повторить",
                            DialogResult=DialogResult.Retry,BackColor=Color.FromArgb(17,52,67),FlatStyle=FlatStyle.Flat};
                        var skip=new Button{Bounds=new Rectangle(258,124,222,40),Text="Пропустить",
                            DialogResult=DialogResult.Cancel,BackColor=Color.FromArgb(17,52,67),FlatStyle=FlatStyle.Flat};
                        prompt.Controls.Add(retry);prompt.Controls.Add(skip);
                        prompt.CancelButton=skip;prompt.AcceptButton=retry;
                        return AskUser(prompt);
                    }
                }));
                if(choice!=DialogResult.Retry)return;
            }
        }catch(Exception){voiceNote="Голосовой пакет доступен в настройках.";}
    }
    void Smoke(string stage,string temp,bool withChess){
        string imports="client,ssl,PIL.Image,listener,local_engine,preferences,tools.tools"+(withChess?",chess_tools,chess_vision,opera_match":"");
#if !SETUP_QA
        imports+=",asr114,giga114,voice_setup116,images117,documents117,works117";
#endif
        var pi=new ProcessStartInfo(Path.Combine(stage,"runtime","python.exe"),"-B -X utf8 -c \"import "+imports+"\""){
            WorkingDirectory=stage,UseShellExecute=false,CreateNoWindow=true};
        pi.EnvironmentVariables["LOCALAPPDATA"]=temp;pi.EnvironmentVariables.Remove("PYTHONPATH");pi.EnvironmentVariables.Remove("PYTHONHOME");
        if(test){
            pi.EnvironmentVariables["APPDATA"]=temp;pi.EnvironmentVariables["USERPROFILE"]=temp;
            pi.EnvironmentVariables["TMP"]=temp;pi.EnvironmentVariables["TEMP"]=temp;
        }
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
        if(name.EndsWith(".gguf",StringComparison.OrdinalIgnoreCase))return "Локальные модели";
        if(name.StartsWith("web/"))return "Интерфейс и 3D-персонаж";
        if(name.StartsWith("engine/"))return "Локальный ИИ";
        if(name.Contains("vosk")||name.Contains("speech")||name.Contains("voice")||name.Contains("silero"))return "Голос и микрофон";
        if(name=="OperaBoard.exe"||name.Contains("chess")||name.Contains("onnx"))return "Шахматы и распознавание доски";
        return "Файлы приложения";
    }
    static string FileVersion(string app){
        var stamp=Path.Combine(app,"installed.version");
        if(File.Exists(stamp)&&new FileInfo(stamp).Length<80){
            string v=File.ReadAllText(stamp).Trim();
            if(System.Text.RegularExpressions.Regex.IsMatch(v,"^[0-9]+[.][0-9]+[.][0-9]+(?:-[a-zA-Z0-9]+(?:[.][a-zA-Z0-9]+)*)?$"))return v;
        }
        var exe=Path.Combine(app,"AstraOS.exe");
        return File.Exists(exe)?(FileVersionInfo.GetVersionInfo(exe).FileVersion??"ранняя сборка"):"";
    }
    static IEnumerable<string> LegacyModels(string models){
        SafeFolder(models);
        foreach(var file in Directory.GetFiles(models,"*.gguf")){
            if((File.GetAttributes(file)&FileAttributes.ReparsePoint)!=0)throw new Problem("Проверь ссылки на локальные модели.");
            yield return file;
        }
        foreach(var child in Directory.GetDirectories(models))
            foreach(var file in LegacyModels(child))yield return file;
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
            Step(2,version==""?"Новая установка":version==VersionName?"Повторная установка":version+"  →  "+VersionName);
            Check();
            var list=Manifest().Where(f=>withChess||f.Part!="chess").ToList();
            bool web=!HasWebView();
            string profile=Path.Combine(root,"Profile");SafeFolder(profile);
            var saved=Directory.Exists(profile)?Directory.GetFiles(profile).Where(path=>
                new[]{".dpapi",".sqlite3",".enc"}.Contains(Path.GetExtension(path).ToLowerInvariant())||
                path.EndsWith(".sqlite3-wal")||Path.GetFileName(path)=="voice.settings").ToList():new List<string>();
            var legacy=new List<Entry>();
            foreach(string parent in new[]{"local-ai","models"}){
                string models=Path.Combine(app,parent);SafeFolder(models);
                if(parent=="local-ai"){models=Path.Combine(models,"models");SafeFolder(models);}
                if(!Directory.Exists(models))continue;
                foreach(string file in LegacyModels(models)){
                    string rel=file.Substring(app.Length+1);
                    legacy.Add(new Entry{Part="user",Name=rel,Size=new FileInfo(file).Length});
                }
            }
            // --verify still unpacks and checks every component. It never installs
            // WebView or downloads chess, so reserve only the bootstrap and overhead.
            long needed=list.Sum(x=>x.Size)+legacy.Sum(x=>x.Size)+saved.Sum(x=>new FileInfo(x).Length)+
                parts.Where(x=>x.Name!="core").Sum(x=>x.Size)+(withChess&&!test?70000000:0)+(web&&!test?650000000:100000000);
            RequireSpace(spaceOverride>=0?spaceOverride:new DriveInfo(Path.GetPathRoot(root)).AvailableFreeSpace,needed);
            string work=Path.Combine(root,"s-"+Guid.NewGuid().ToString("N").Substring(0,12));
            if(Directory.Exists(work))throw new IOException();
            string stage=Path.Combine(work,"App");Directory.CreateDirectory(stage);
            bool committed=false;
            try{
                Step(3,saved.Count>0?"Сохраняю настройки и базу памяти":"Профиль не требует копирования");
                var backup=Path.Combine(work,"Backup");
                if(saved.Count>0){
                    Directory.CreateDirectory(backup);
                    long savedSize=saved.Sum(x=>new FileInfo(x).Length),savedDone=0;
                    var backupTimer=Stopwatch.StartNew();
                    foreach(var path in saved){
                        Check();if((File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0)throw new IOException();
                        string copy=Path.Combine(backup,Path.GetFileName(path));
                        using(var source=File.OpenRead(path))using(var dest=File.Open(copy,FileMode.CreateNew,FileAccess.Write)){
                            int n;
                            while((n=source.Read(buffer,0,buffer.Length))>0){
                                Check();dest.Write(buffer,0,n);savedDone+=n;
                                Report("Сохраняю профиль",savedDone,savedSize,backupTimer);
                            }
                        }
                        if(Sum(path)!=Sum(copy))throw new Problem("Не удалось проверить резервную копию профиля.");
                    }
                }
                Step(4,"Сверяю версии и контрольные суммы");
                foreach(var f in legacy){
                    string path=Target(app,f.Name);if((File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0)throw new IOException();
                    var timer=Stopwatch.StartNew();lastPaint=0;
                    f.Hash=Sum(path,n=>Report("Проверяю локальную модель",n,f.Size,timer));f.Reuse=true;
                }
                var sw=Stopwatch.StartNew();lastPaint=0;
                long size=list.Sum(f=>f.Size),doneBytes=0;
                // There cannot be reusable files on a fresh install. Skip thousands
                // of negative filesystem lookups while retaining all final hashes.
                if(Directory.Exists(app))foreach(var f in list){
                    Check();f.Reuse=Valid(app,f,n=>Report(Component(f.Name),doneBytes+n,size,sw));doneBytes+=f.Size;
                    if(f.Reuse)reused++;
                    Report(Component(f.Name),doneBytes,size,sw);
                }
                Step(5,"Подбираю необходимые компоненты");
                var packages=new Dictionary<string,string>();
                using(var fs=File.OpenRead(Application.ExecutablePath)){
                    long coreStart=-1,coreSize=0;
                    fs.Position=fs.Length-parts.Sum(x=>x.Size);
                    foreach(var p in parts){
                        Check();
                        if(p.Name=="webview"?!web&&!test:!list.Any(f=>f.Part==p.Name&&!f.Reuse)){
                            fs.Position+=p.Size;continue;
                        }
                        if(p.Name=="core"){
                            coreStart=fs.Position;coreSize=p.Size;
                            Step(5,"Проверяю пакет Астры");
                            var timer=Stopwatch.StartNew();
                            using(var core=new Slice(fs,coreStart,coreSize)){
                                if(Sum(core,n=>Report("Проверяю пакет Астры",n,coreSize,timer))!=p.Hash||core.Position!=coreSize)
                                    throw new Problem("Не совпала контрольная сумма. Скачай установщик заново.");
                            }
                            continue;
                        }
                        if(p.Name=="chess"&&p.Size==0){
                            string path=Chess(p);
                            if(path==null){withChess=false;list.RemoveAll(f=>f.Part=="chess");}
                            else packages.Add(p.Name,path);
                            continue;
                        }
                        string file=Path.Combine(work,p.Name+(p.Name=="webview"?".exe":".zip"));
                        using(var output=File.Create(file))Copy(fs,output,p.Size,p.Name=="webview"?"Microsoft WebView2":"Читаю установочный пакет");
                        Step(5,p.Name=="webview"?"Проверяю WebView2":"Проверяю пакет Астры");
                        if(Sum(file)!=p.Hash.ToUpperInvariant())throw new Problem("Не совпала контрольная сумма. Скачай установщик заново.");
                        packages.Add(p.Name,file);
                    }
                Step(6,"Подготавливаю приложение");
                list.AddRange(legacy);size=list.Sum(f=>f.Size);doneBytes=0;
                sw.Restart();
                foreach(var group in list.GroupBy(f=>f.Part)){
                    using(var z=group.Key=="core"&&coreStart>=0?
                            new ZipArchive(new Slice(fs,coreStart,coreSize),ZipArchiveMode.Read,false):
                            packages.ContainsKey(group.Key)?ZipFile.OpenRead(packages[group.Key]):null){
                        foreach(var f in group){
                            Check();
                            string target=Target(stage,f.Name);Directory.CreateDirectory(Path.GetDirectoryName(target));
                            var member=f.Reuse?null:z.GetEntry(f.Name);
                            if(!f.Reuse&&(member==null||member.Length!=f.Size))throw new InvalidDataException();
                            {
                                using(var input=f.Reuse?File.OpenRead(Target(app,f.Name)):member.Open())using(var stream=File.Open(target,FileMode.CreateNew,FileAccess.Write)){
                                    long left=f.Size;
                                    while(left>0){
                                        Check();int n=input.Read(buffer,0,(int)Math.Min(buffer.Length,left));if(n==0)throw new EndOfStreamException();
                                        stream.Write(buffer,0,n);left-=n;
                                        Report(Component(f.Name),doneBytes+f.Size-left,size,sw);
                                    }
                                }
                            }
                            doneBytes+=f.Size;Report(Component(f.Name),doneBytes,size,sw);
                        }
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
                    if(!Valid(stage,f,n=>Report(Component(f.Name),doneBytes+n,size,sw)))throw new Problem("Проверка файлов не пройдена. Повтори установку.");
                    doneBytes+=f.Size;Report(Component(f.Name),doneBytes,size,sw);
                }
                Step(8,"Проверяю запуск локальной среды");
                Smoke(stage,work,withChess);
                Step(9,"Сохраняю рабочую версию");
                if(!test&&Process.GetProcessesByName("AstraOS").Any())throw new Problem("Закрой Астру и повтори установку.");
                string last=Path.Combine(root,"ProfileBackup"),old=Path.Combine(work,"OldBackup");
                bool swapped=false;
                try{
                    if(Directory.Exists(backup)){
                        SafeFolder(last);
                        if(Directory.Exists(last))Directory.Move(last,old);
                        Directory.Move(backup,last);swapped=true;
                    }
                    Commit(stage,work);
                }catch{
                    if(swapped)Directory.Move(last,backup);
                    if(Directory.Exists(old))Directory.Move(old,last);
                    throw;
                }
                committed=true;
                if(!test&&wantVoice)VoiceAfterCommit();
            }finally{
                // If Windows could not undo a directory rename, keep the recovery files.
                if(committed||(!Directory.Exists(Path.Combine(work,"Previous"))&&!Directory.Exists(Path.Combine(work,"OldBackup"))))
                    try{RemoveTree(work);}catch{}
            }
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
    Action observeTransfer;
    void Snapshot(string output,string name,double time,bool progress){
        using(var b=new Bitmap(ClientSize.Width,ClientSize.Height)){
            using(var g=Graphics.FromImage(b)){g.Clear(BackColor);DrawScene(g,time);}
            foreach(Control c in Controls){
                if(c==bar&&!progress||(c==chess||c==giga)&&progress||c==sound&&music.Stream==null)continue;
                c.DrawToBitmap(b,c.Bounds);
            }
            b.Save(Path.Combine(output,name+".png"),System.Drawing.Imaging.ImageFormat.Png);
        }
    }
    void QA(){
        string output=AppDomain.CurrentDomain.BaseDirectory;
        string log=Path.Combine(output,"qa.txt");
        File.WriteAllText(log,"Isolated setup QA\n");
        Action<string> note=x=>File.AppendAllText(log,"PASS "+x+"\n");
        CreateControl();
        Snapshot(output,"installer",1,false);
        note("UI render");
        if(music.Stream!=null){
            music.Load();
            Assert(music.IsLoadCompleted,"music load");
            ToggleAudio();
            using(var restart=new Setup(root,true))Assert(restart.muted,"audio setting persisted");
            ToggleAudio();Assert(!muted&&!File.Exists(Path.Combine(root,"setup.muted")),"unmute");
            note("WAV loaded, sound setting persisted and restored, no playback");
        }
        Assert(Percent(1048576,1200000)==87&&Percent(1,-1)==-1&&Percent(99999,100000)==99&&Percent(1,1)==100,"byte percentage");
        Assert(Stats(3000000,5000000,2000,2000000).EndsWith("4 с"),"remaining estimate excludes resume");
        Assert(!Stats(3000000,-1,2000,2000000).Contains("осталось"),"unknown size");
        note("byte progress, unknown total, ETA excludes resumed bytes");
        using(var backing=new MemoryStream(new byte[]{1,2,3,4,5,6})){
            using(var range=new Slice(backing,1,3)){
                var sample=new byte[6];
                Assert(range.Read(sample,0,6)==3&&sample[0]==2&&sample[2]==4&&range.ReadByte()==-1,"bounded stream EOF");
                Assert(range.Seek(-1,SeekOrigin.End)==2&&range.ReadByte()==4,"relative seek");
                try{range.Seek(-1,SeekOrigin.Begin);throw new Exception();}catch(IOException){}
                try{range.Position=4;throw new Exception();}catch(IOException){}
                try{range.WriteByte(9);throw new Exception();}catch(NotSupportedException){}
            }
            Assert(backing.ReadByte()==5,"stream owner retained");
            try{new Slice(backing,4,3);throw new Exception();}catch(InvalidDataException){}
        }
        note("read-only ZIP stream bounds, seeks, owner and truncation");
        using(var sheet=new Bitmap(4*348,2*380)){
            using(var g=Graphics.FromImage(sheet))for(int i=0;i<8;i++){
                var saved=g.Save();g.TranslateTransform(348*(i%4)-485,380*(i/4)-85);
                g.SetClip(new Rectangle(485,85,348,380));DrawScene(g,i*6+1);g.Restore(saved);
            }
            sheet.Save(Path.Combine(output,"slides.png"),System.Drawing.Imaging.ImageFormat.Png);
        }
        note("eight 6-second illustration frames at logical timestamps");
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
        spaceOverride=Manifest().Sum(x=>x.Size)+parts.Where(x=>x.Name!="core").Sum(x=>x.Size)+100000000;
        Verify();note("fresh install and Python imports");
        spaceOverride=-1;
        string profile=Path.Combine(root,"Profile");Directory.CreateDirectory(profile);
        string[] names={"profile.dpapi","memory.sqlite3","model.gguf","voice.settings","preferences.enc","expert-keys.dpapi"};
        foreach(string name in names)File.WriteAllText(Path.Combine(profile,name),"fixture "+name);
        File.WriteAllText(Path.Combine(app,"installed.version"),"1.1.0");
        var marker=Path.Combine(app,"qa.marker");File.WriteAllText(marker,"old");
        var priorBackup=Path.Combine(root,"ProfileBackup");Directory.CreateDirectory(priorBackup);
        File.WriteAllText(Path.Combine(priorBackup,"profile.dpapi"),"earlier");
        string gguf=Path.Combine(app,"models","folder","sample.gguf");
        Directory.CreateDirectory(Path.GetDirectoryName(gguf));File.WriteAllText(gguf,"legacy fixture");
        using(var update=new Setup(root,true)){
            update.CreateControl();update.Snapshot(output,"upgrade",19,false);
            Assert(update.chess.Checked,"retaining installed chess");
        }
        adjacent=root;
        fault=true;
        try{Install(true);throw new Exception();}catch(Problem ex){Assert(ex.Message.Contains("отката"),"fault");}
        fault=false;
        Assert(File.ReadAllText(marker)=="old","rollback");
        Assert(File.ReadAllText(Path.Combine(priorBackup,"profile.dpapi"))=="earlier","restore previous profile backup");
        note("injected post-swap fault and recovery of app and previous backup");
        Install(true);
        Assert(FileVersion(app)==VersionName&&File.Exists(Path.Combine(previous,"qa.marker")),"upgrade");
        Assert(networkCalls==0&&reused==Manifest().Count,"all files reused");
        note("upgrade offline, no network, reused "+reused+" entries");
        foreach(string name in names)Assert(File.ReadAllText(Path.Combine(profile,name))=="fixture "+name,"profile");
        Assert(File.ReadAllText(Path.Combine(root,"ProfileBackup","profile.dpapi"))=="fixture profile.dpapi","profile backup");
        Assert(File.ReadAllText(gguf)=="legacy fixture","nested user model preserved");
        foreach(var name in names.Where(x=>!x.EndsWith(".gguf")))
            Assert(File.ReadAllText(Path.Combine(root,"ProfileBackup",name))=="fixture "+name,"profile backup");
        note("profile preserved, nested legacy GGUF and encrypted store paths copied");
        var core=Path.Combine(app,"AstraOS.exe");File.WriteAllText(core,"changed");
        var bundled=parts.First(x=>x.Name=="core");var real=bundled.Hash;
        try{
            bundled.Hash=new string('0',64);
            try{Install(true);throw new Exception();}catch(Problem ex){Assert(ex.Message.Contains("контрольная сумма"),"reject core");}
            Assert(File.ReadAllText(core)=="changed","core failure preserves prior state");
        }finally{bundled.Hash=real;}
        Install(true);Assert(networkCalls==0&&Valid(app,Manifest().First(x=>x.Name=="AstraOS.exe")),"repair core");
        note("bad core SHA rejected, retry repairs core offline");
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
        bool drawn=false;
        observeTransfer=()=>{
            if(drawn)return;
            heading.Text="Устанавливаем Астру";go.Text="Подожди…";go.Enabled=false;
            Snapshot(output,"resuming",13,true);drawn=true;
        };
        var file=Chess(module);observeTransfer=null;
        Assert(drawn&&detail.Text.Contains("МБ/с")&&detail.Text.Contains("осталось около"),"actual resume snapshot with ETA");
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

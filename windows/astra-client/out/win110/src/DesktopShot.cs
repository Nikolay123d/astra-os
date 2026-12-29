using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Windows.Forms;

internal sealed partial class ChatWindow
{
    // Tests substitute a drawn screen. No background capture loop or page API.
    private Func<Bitmap> sampleScreen = null;

    [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr context);
    [DllImport("user32.dll")] static extern IntPtr OpenInputDesktop(uint flags, bool inherit, uint access);
    [DllImport("user32.dll")] static extern bool CloseDesktop(IntPtr desktop);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)]
    static extern bool GetUserObjectInformation(IntPtr handle,int index,StringBuilder buffer,int bytes,out int needed);

    static Bitmap VisibleDesktop()
    {
        IntPtr desktop=OpenInputDesktop(0,false,1);
        if (desktop==IntPtr.Zero) throw new InvalidOperationException();
        try {
            var name=new StringBuilder(128);
            int needed;
            if (!GetUserObjectInformation(desktop,2,name,256,out needed) ||
                !String.Equals(name.ToString(),"Default",StringComparison.OrdinalIgnoreCase))
                throw new InvalidOperationException();
        } finally { CloseDesktop(desktop); }

        IntPtr dpi=SetThreadDpiAwarenessContext(new IntPtr(-4));
        try {
            Rectangle area=SystemInformation.VirtualScreen;
            if (area.Width<=0 || area.Height<=0 || (long)area.Width*area.Height>64000000)
                throw new InvalidOperationException();
            var bitmap=new Bitmap(area.Width,area.Height,PixelFormat.Format24bppRgb);
            try {
                using (var g=Graphics.FromImage(bitmap))
                    g.CopyFromScreen(area.Location,Point.Empty,area.Size,CopyPixelOperation.SourceCopy);
                return bitmap;
            } catch { bitmap.Dispose(); throw; }
        } finally { if (dpi!=IntPtr.Zero) SetThreadDpiAwarenessContext(dpi); }
    }

    static string EncodeScreen(Bitmap image)
    {
        double scale=Math.Min(1,Math.Min(3200.0/image.Width,1800.0/image.Height));
        using (var stream=new MemoryStream()) {
            if (scale==1) image.Save(stream,ImageFormat.Jpeg);
            else using (var small=new Bitmap(Math.Max(1,(int)(image.Width*scale)),Math.Max(1,(int)(image.Height*scale)))) {
                using (var g=Graphics.FromImage(small)) {
                    g.InterpolationMode=InterpolationMode.HighQualityBilinear;
                    g.DrawImage(image,0,0,small.Width,small.Height);
                }
                small.Save(stream,ImageFormat.Jpeg);
            }
            return stream.Length>8000000 ? "" : Convert.ToBase64String(stream.ToArray());
        }
    }

    // PrintWindow renders the selected window only. Never fall back to a
    // desktop grab in this path, as unrelated windows may be visible on top.
    static string WindowOnly(TargetWindow target){
        var old=SetThreadDpiAwarenessContext(new IntPtr(-4));
        try {
            BrowserRect r;
            if(!target.Current()||IsIconic(target.Handle)||!GetWindowRect(target.Handle,out r))return "";
            var area=Rectangle.FromLTRB(r.L,r.T,r.R,r.B);
            using(var image=BrowserPixels(target,area)){
                int min=765,max=0;
                for(int y=1;y<20;y++)for(int x=1;x<24;x++){
                    var c=image.GetPixel(x*image.Width/24,y*image.Height/20);
                    int v=c.R+c.G+c.B;
                    min=Math.Min(min,v);max=Math.Max(max,v);
                }
                if(max-min<32||!target.Current())return "";
                // Omit browser tab titles and address bar from the shared region.
                if(BrowserProcess.IsMatch(target.Name)&&image.Height>360){
                    int top=Math.Min(image.Height/3,Math.Max(132,(int)(130*ShotDpi(target.Handle)/96.0)));
                    using(var body=image.Clone(new Rectangle(0,top,image.Width,image.Height-top),PixelFormat.Format24bppRgb))
                        return EncodeScreen(body);
                }
                return EncodeScreen(image);
            }
        } finally {if(old!=IntPtr.Zero)SetThreadDpiAwarenessContext(old);}
    }
    [DllImport("user32.dll",EntryPoint="GetDpiForWindow")]
    static extern uint ShotDpi(IntPtr window);
    bool looking;
    async Task LookAtWindow(string key,string name){
        string reply="";
        if(looking){Notify("look",key+" ");return;}
        looking=true;
        try{
            if(userControl||!Regex.IsMatch(name,@"^(active|browser|Opera|Chrome|Edge|Firefox|notepad|explorer|telegram|hl|cs2)$"))return;
            var front=GetForegroundWindow();
            bool chatFront=front==Handle;
            var wanted=chatFront?lastOutside:front;
            var all=WindowsFor(name=="active"||name=="browser"?"":name);
            if(name=="browser")all.RemoveAll(w=>!BrowserProcess.IsMatch(w.Name));
            var target=all.Find(w=>w.Handle==wanted);
            if(target==null&&name!="active")target=all.Find(w=>w.Handle==lastBrowser);
            if(target==null&&name!="active"&&all.Count==1)target=all[0];
            if(target==null||!target.Current()||Regex.IsMatch(target.Title,@"captcha|вход|авторизац|подтверждение|банкинг|банк|плат[её]ж|оплат|checkout|payment|sign.?in|log.?in|oauth|api.?key|billing|private browsing|инкогнито",RegexOptions.IgnoreCase))return;
            if(IsIconic(target.Handle)){
                if(name=="active")return;
                ShowWindowAsync(target.Handle,9);
                await Task.Delay(320);
            }
            if(userControl||!target.Current())return;
            var task=Task.Run(()=>WindowOnly(target));
            if(await Task.WhenAny(task,Task.Delay(2400))!=task||userControl||!target.Current())return;
            if(name=="active"&&front!=GetForegroundWindow())return;
            reply=await task;
        } catch(Exception){reply="";}
        finally{looking=false;if(!IsDisposed)Notify("look",key+" "+reply);}
    }

    void DesktopShot(string key)
    {
        if (!Regex.IsMatch(key,@"\A[0-9]{1,15}\z")) return;
        string encoded="";
        try {
            using (var bitmap=sampleScreen==null ? VisibleDesktop() : sampleScreen())
                encoded=EncodeScreen(bitmap);
        } catch (Exception) { encoded=""; }
        Notify("desktop",key+" "+encoded);
        if (encoded.Length==0 || sampleScreen!=null) return;
        var badge=new NotifyIcon { Icon=Icon ?? SystemIcons.Information,Text="Agent Chat · Снимок по команде" };
        var timer=new Timer { Interval=6000 };
        timer.Tick+=delegate { timer.Stop(); badge.Dispose(); timer.Dispose(); };
        timer.Start();
        badge.Visible=true;
        if (WindowState==FormWindowState.Minimized || !ContainsFocus)
            badge.ShowBalloonTip(3000,"Agent Chat","Сделан один снимок рабочего стола по команде.",ToolTipIcon.Info);
    }
}

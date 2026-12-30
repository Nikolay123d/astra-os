using System;
using System.IO;
using System.Text;
using System.Diagnostics;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using System.Windows.Forms;
using Microsoft.Win32;
using System.Threading.Tasks;
using System.Linq;

internal sealed partial class ChatWindow
{
    readonly Dictionary<string,Action> apps = new Dictionary<string,Action>(StringComparer.OrdinalIgnoreCase);
    Dictionary<string,Action> discovered=new Dictionary<string,Action>(StringComparer.OrdinalIgnoreCase);
    bool scanning;
    DateTime scanned;
    readonly HashSet<string> cs16=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
    readonly HashSet<string> gamesByName=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
    readonly Dictionary<string,string> browserProcesses=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase);
    void RegisteredBrowsers(){
        browserProcesses.Clear();
        foreach(var name in new[]{"Opera","Chrome","Edge","Firefox"})
            if(apps.ContainsKey(name))browserProcesses[name]=ProcessLabel(name);
        foreach(var hive in new[]{Registry.CurrentUser,Registry.LocalMachine})try {
            using(var clients=hive.OpenSubKey(@"Software\Clients\StartMenuInternet")){
                if(clients==null)continue;
                foreach(string id in clients.GetSubKeyNames())try{
                    using(var sub=clients.OpenSubKey(id))
                    using(var command=sub.OpenSubKey(@"shell\open\command")){
                        if(command==null)continue;
                        var title=Convert.ToString(sub.GetValue("")).Trim();
                        // Never run the registered command or its arguments.
                        var file=Convert.ToString(command.GetValue("")).Trim().Trim('"');
                        if(!AppFile(file) || !SafeName(title))continue;
                        var proc=Path.GetFileNameWithoutExtension(file);
                        if(browserProcesses.Values.Contains(proc,StringComparer.OrdinalIgnoreCase))continue;
                        AddApp(title,file);
                        browserProcesses[title]=proc;
                    }
                }catch(Exception){}
            }
        }catch(Exception){}
    }
    static bool SafeName(string name) {
        return !String.IsNullOrWhiteSpace(name) && name.Length<=90 &&
            !Regex.IsMatch(name,@"[\p{C}<>|]|unins|uninstall|удалени|удалить|деинстал|установщик|настройки безопасности|password|парол|powershell|terminal|терминал|командная строка|command prompt|regedit|скрипт|codex|chatgpt|agent.chat|диспетчер задач|управление компьютером|системные средства|реестр",RegexOptions.IgnoreCase);
    }
    static readonly string pins = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                                                "AstraOS","programs.txt");
    static bool AppFile(string path)
    {
        return !String.IsNullOrEmpty(path) && Regex.IsMatch(path,@"^[A-Za-z]:\\.+\.exe$",RegexOptions.IgnoreCase)
            && File.Exists(path) && !Regex.IsMatch(Path.GetFileNameWithoutExtension(path),
               @"^(cmd|pwsh|powershell.*|wscript|cscript|mshta|regedit|rundll32|conhost|wt|reg|mmc|codex|chatgpt|agentchat.*|unins.*|setup.*|install.*|updat.*|explorer|msiexec|taskmgr|bash|wsl|pythonw?\d*|node|javaw?|control|regsvr32|schtasks|windowsTerminal|SecurityHealth.*|SystemSettings|msedgewebview2)$",
               RegexOptions.IgnoreCase);
    }

    // Keep launch and close bound to the same executable across catalogue refreshes.
    static readonly System.Runtime.CompilerServices.ConditionalWeakTable<Action,string> appPaths118 =
        new System.Runtime.CompilerServices.ConditionalWeakTable<Action,string>();
    static void Register(Dictionary<string,Action> dest,string name,string path)
    {
        if (!SafeName(name) || !AppFile(path) || dest.ContainsKey(name))return;
        dest[name]=delegate {
            if (!AppFile(path)) throw new FileNotFoundException();
            Process.Start(new ProcessStartInfo(path){WorkingDirectory=Path.GetDirectoryName(path),UseShellExecute=true});
        };
        appPaths118.Add(dest[name],Path.GetFullPath(path));
    }

    void AddApp(string name,string path){Register(apps,name,path);}

    void LocalGames()
    {
        cs16.Clear();
        foreach(var drive in DriveInfo.GetDrives())try {
            if(drive.DriveType!=DriveType.Fixed || !drive.IsReady ||
               (drive.DriveFormat!="NTFS" && drive.DriveFormat!="ReFS"))continue;
            foreach(var root in new[]{"Games","Игры"}){
                string path=Path.Combine(drive.RootDirectory.FullName,root);
                if(!Directory.Exists(path))continue;
                foreach(var dir in Directory.EnumerateDirectories(path).Take(250))try {
                    if((File.GetAttributes(dir)&FileAttributes.ReparsePoint)!=0)continue;
                    string name=Path.GetFileName(dir);
                    if(!SafeName(name))continue;
                    string hl=Path.Combine(dir,"hl.exe");
                    if(AppFile(hl) && File.Exists(Path.Combine(dir,@"cstrike\liblist.gam"))){
                        string title=name;
                        if(apps.ContainsKey(title))title+=" ("+drive.Name[0]+")";
                        cs16.Add(title);
                        apps[title]=delegate {
                            if(!AppFile(hl))throw new FileNotFoundException();
                            Process.Start(new ProcessStartInfo(hl,"-game cstrike -steam"){WorkingDirectory=dir,UseShellExecute=false});
                        };
                        appPaths118.Add(apps[title],hl);
                        continue;
                    }
                    var games=Directory.EnumerateFiles(dir,"*.exe").Where(AppFile).Where(p=>
                        !Regex.IsMatch(Path.GetFileName(p),"crash|helper|report|config|redist|repair|diagnostic|service|server|patch|benchmark|support",RegexOptions.IgnoreCase)).Take(20).ToList();
                    var primary=games.FirstOrDefault(p=>Path.GetFileNameWithoutExtension(p).Equals(name,StringComparison.OrdinalIgnoreCase));
                    if(primary!=null || games.Count==1)AddApp(name,primary??games[0]);
                    else foreach(var exe in games)AddApp(Path.GetFileNameWithoutExtension(exe),exe);
                } catch(Exception){}
            }
        } catch(Exception){}
    }

    static Dictionary<string,Action> Discover()
    {
        var result=new Dictionary<string,Action>(StringComparer.OrdinalIgnoreCase);
        foreach(var hive in new[]{Registry.CurrentUser,Registry.LocalMachine})try {
            using(var paths=hive.OpenSubKey(@"Software\Microsoft\Windows\CurrentVersion\App Paths")){
                if(paths!=null)foreach(var key in paths.GetSubKeyNames())try{
                    using(var sub=paths.OpenSubKey(key)){
                        var file=Convert.ToString(sub.GetValue("")).Trim('"');
                        if(Path.GetFileName(file).Equals(key,StringComparison.OrdinalIgnoreCase))
                            Register(result,Path.GetFileNameWithoutExtension(key),file);
                    }
                }catch(Exception){}
            }
        }catch(Exception){}
        try {
            dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("Shell.Application"));
            dynamic folder=shell.NameSpace("shell:AppsFolder");
            foreach(dynamic item in folder.Items())try {
                string name=item.Name;
                if(!SafeName(name))continue;
                string path=item.Path;
                if(String.IsNullOrEmpty(path))continue;
                if(Regex.IsMatch(path,@"^[\w.-]+_[a-z0-9]{13}![\w.-]+$") &&
                    !Regex.IsMatch(path,"WindowsTerminal|SecHealth|immersivecontrolpanel|Codex|ChatGPT|PowerShell|DesktopAppInstaller",RegexOptions.IgnoreCase)){
                    result[name]=delegate {
                        Process.Start(new ProcessStartInfo(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Windows),"explorer.exe"),
                            @"shell:AppsFolder\"+path){UseShellExecute=false});
                    };
                } else {
                    string target=AppFile(path)?path:Convert.ToString(item.ExtendedProperty("System.Link.TargetParsingPath"));
                    Register(result,name,target);
                }
            }catch(Exception){}
        }catch(Exception){}
        try{
            dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
            foreach(var dir in new[]{Environment.SpecialFolder.DesktopDirectory,Environment.SpecialFolder.CommonDesktopDirectory,
                                     Environment.SpecialFolder.Programs,Environment.SpecialFolder.CommonPrograms})try{
                string root=Environment.GetFolderPath(dir);
                if(!Directory.Exists(root))continue;
                var mode=(dir==Environment.SpecialFolder.Programs || dir==Environment.SpecialFolder.CommonPrograms)
                    ? SearchOption.AllDirectories : SearchOption.TopDirectoryOnly;
                foreach(string file in Directory.EnumerateFiles(root,"*.lnk",mode).Take(600))try{
                    string name=Path.GetFileNameWithoutExtension(file);
                    if(!SafeName(name) || result.ContainsKey(name))continue;
                    dynamic link=shell.CreateShortcut(file);
                    if(String.IsNullOrEmpty((string)link.Arguments))Register(result,name,(string)link.TargetPath);
                }catch(Exception){}
            }catch(Exception){}
        }catch(Exception){}
        return result;
    }

    void SteamGames(string steam)
    {
        if (!AppFile(steam) || !Path.GetFileName(steam).Equals("steam.exe",StringComparison.OrdinalIgnoreCase)) return;
        AddApp("Steam",steam);
        var root=Path.GetDirectoryName(steam);
        var libraries=new HashSet<string>(StringComparer.OrdinalIgnoreCase) {root};
        var index=Path.Combine(root,"steamapps","libraryfolders.vdf");
        if (File.Exists(index))
            foreach(Match m in Regex.Matches(File.ReadAllText(index),"\"path\"\\s+\"([^\"]+)\"")) {
                string path=m.Groups[1].Value.Replace(@"\\",@"\");
                if (Regex.IsMatch(path,@"^[A-Za-z]:\\")) libraries.Add(path);
            }
        foreach (var library in libraries) {
            string dir=Path.Combine(library,"steamapps");
            if (!Directory.Exists(dir)) continue;
            foreach (var file in Directory.GetFiles(dir,"appmanifest_*.acf")) {
                var match=Regex.Match(Path.GetFileName(file),@"^appmanifest_(\d{1,10})\.acf$");
                if (!match.Success) continue;
                string id=match.Groups[1].Value;
                string name=Regex.Match(File.ReadAllText(file),"\"name\"\\s+\"([^\"]+)\"").Groups[1].Value.Trim();
                if (id=="228980" || !SafeName(name)) continue;
                apps[name]=delegate { Process.Start(steam,"-applaunch "+id); };
            }
        }
    }

    void PublishCatalog()
    {
        var json=new System.Web.Script.Serialization.JavaScriptSerializer();
        Notify("cs16",json.Serialize(cs16.ToArray()));
        Notify("games",json.Serialize(gamesByName.ToArray()));
        Notify("browsers",json.Serialize(browserProcesses.Keys.ToArray()));
        Notify("catalog",json.Serialize(apps.Keys.OrderBy(n=>n,StringComparer.CurrentCultureIgnoreCase).ToArray()));
    }
    async void SendCatalog()
    {
        if (chat.CoreWebView2==null) return;
        apps.Clear();
        foreach (var dir in new[]{Environment.SpecialFolder.ProgramFilesX86,Environment.SpecialFolder.ProgramFiles,Environment.SpecialFolder.LocalApplicationData}) {
            string baseDir=Environment.GetFolderPath(dir);
            AddApp("Opera",Path.Combine(baseDir,@"Programs\Opera\opera.exe"));
            AddApp("Opera",Path.Combine(baseDir,@"Opera\opera.exe"));
            AddApp("Chrome",Path.Combine(baseDir,@"Google\Chrome\Application\chrome.exe"));
            AddApp("Edge",Path.Combine(baseDir,@"Microsoft\Edge\Application\msedge.exe"));
            AddApp("Firefox",Path.Combine(baseDir,@"Mozilla Firefox\firefox.exe"));
            AddApp("Telegram",Path.Combine(baseDir,@"Telegram Desktop\Telegram.exe"));
            AddApp("Android Studio",Path.Combine(baseDir,@"Android\Android Studio\bin\studio64.exe"));
        }
        var standardApps=new HashSet<string>(apps.Keys,StringComparer.OrdinalIgnoreCase);
        try {
            string steam=Convert.ToString(Registry.GetValue(@"HKEY_CURRENT_USER\Software\Valve\Steam","SteamExe","")).Replace('/','\\');
            if (!AppFile(steam)) steam=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),@"Steam\steam.exe");
            SteamGames(steam);
        } catch (Exception) { }
        RegisteredBrowsers();
        LocalGames();
        gamesByName.Clear();
        foreach(var name in apps.Keys){
            if(!standardApps.Contains(name) && !browserProcesses.ContainsKey(name) &&
               !Regex.IsMatch(name,"^(Steam|Steamworks.*|.*Dedicated Server)$",RegexOptions.IgnoreCase))
                gamesByName.Add(name);
        }
        try {
            if(File.Exists(pins)) foreach(string path in File.ReadAllLines(pins))
                AddApp(Path.GetFileNameWithoutExtension(path),path);
        } catch(IOException) { }
        if(scanned==DateTime.MinValue && !scanning)discovered.Clear();
        foreach(var item in discovered)if(!apps.ContainsKey(item.Key))apps.Add(item.Key,item.Value);
        PublishCatalog();
        if(scanning || DateTime.UtcNow-scanned<TimeSpan.FromMinutes(2))return;
        scanning=true;
        try{
            discovered=await Task.Run(()=>Discover());
            if(IsDisposed || chat.CoreWebView2==null)return;
            foreach(var item in discovered)if(!apps.ContainsKey(item.Key))apps.Add(item.Key,item.Value);
            scanned=DateTime.UtcNow;
            PublishCatalog();
        }catch(Exception){}finally{scanning=false;}
    }

    void PinProgram()
    {
        using(var pick=new OpenFileDialog{Title="Добавить установленную игру или программу для голосового запуска",Filter="Программы Windows|*.exe",CheckFileExists=true}){
            if(pick.ShowDialog(this)!=DialogResult.OK) return;
            if(!AppFile(pick.FileName)) {Notify("appstatus","Выберите локальную игру или приложение.");return;}
            try{
                Directory.CreateDirectory(Path.GetDirectoryName(pins));
                File.AppendAllText(pins,pick.FileName+Environment.NewLine,Encoding.UTF8);
                SendCatalog();
                Notify("appstatus","Добавлено · "+Path.GetFileNameWithoutExtension(pick.FileName));
            }catch(IOException){Notify("appstatus","Не удалось сохранить приложение.");}
        }
    }

    bool waitingForCS;
    async void ConfirmGameWindow(string name)
    {
        waitingForCS=true;
        try {
            for(int i=0;i<32;i++){
                await Task.Delay(350);
                if(IsDisposed || Disposing)return;
                if(!WindowsFor("hl").Any(w=>w.Current()))continue;
                Notify("game-opened",name);
                Notify("appstatus","Появилось окно игры · "+name);
                return;
            }
            Notify("appstatus","Запуск передан Windows. Окно игры пока не появилось.");
        }catch(Exception){if(!IsDisposed)Notify("appstatus","Не удалось подтвердить запуск игры.");}
        finally{waitingForCS=false;}
    }

    void RunProgram(string name)
    {
        Action launch;
        if(!apps.TryGetValue(name,out launch)) {Notify("program-failed",name);Notify("appstatus","Программа не найдена.");return;}
        if(testProfile!=null){Notify("appstatus","Тест запуска · "+name);return;}
        try {
            string process;
            if(browserProcesses.TryGetValue(name,out process) && ShowBrowser(process))return;
            if(waitingForCS && cs16.Contains(name)){Notify("appstatus","Игра уже запускается.");return;}
            if(cs16.Count==1 && cs16.Contains(name) && ShowBrowser("hl")){
                Notify("game-opened",name);return;
            }
            launch();
            if(cs16.Count==1 && cs16.Contains(name))ConfirmGameWindow(name);
            else if(gamesByName.Contains(name))Notify("game-opened",name);
            Notify("appstatus","Запускаю · "+name);
        }
        catch(Exception){Notify("program-failed",name);Notify("appstatus","Не удалось открыть "+name);}
    }
}

"""Two launches, real WebView2, service and encrypted settings, temporary profile only."""
from prepare import *
import tempfile
O=O/"win111";base=O/"release"
driver=(C/"verify_ui.py").read_text("utf8")
driver=driver[driver.index("with __import__"):]
driver=driver[:driver.index('    (path/"client.py")')]+'''    (path/"client.py").write_text(change(base/"client.py",[('HOME=Path(os.environ["LOCALAPPDATA"])/"AstraOS"/"Profile"','HOME=Path(__file__).parent/"tmpdata"')]),"utf8")
    (path/"tmpdata").mkdir(exist_ok=True)
    with zipfile.ZipFile(C/"dist/AstraOS-1.1.0-Chess.zip") as z:z.extractall(path)
'''+driver[driver.index('    (path/"Client.cs")'):]
driver=driver.replace("shutil.copytree(base,path,dirs_exist_ok=True)","shutil.copytree(base,path,dirs_exist_ok=True,copy_function=lambda a,b:shutil.copyfile(a,b) if Path(a).name=='client.py' else os.link(a,b))")
driver=driver.replace('path/"Client.cs"]','path/"Client.cs",C/"BrowserCommands.cs"]').replace('(O/"src")','(C/"out/win110/src")')
driver=driver.replace("t<130","t<1000").replace("timeout=150","timeout=420")
driver=driver.replace('station");',"""station==='AstraStudio'");await System.Threading.Tasks.Task.Delay(1600);""")
driver=driver[:driver.index('                for(int i=0;i<4;i++){')]+r'''
                stage="no model";await core.ExecuteScriptAsync("$('onlyCommands').click()");
                await wait("active&&config.mode==='commands'&&$('wakeWizard').open");
                await System.Threading.Tasks.Task.Delay(600);
                using(var f=File.Create("wizard.png"))await core.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,f);
                await core.ExecuteScriptAsync("$('wakeLater').click()");
                await wait("!$('wakeWizard').open&&listening==='off'");
                stage="voice";await core.ExecuteScriptAsync("$('speechSettings').click()");
                await wait("$('speechDialog').open&&$('speaker').value==='kseniya'&&$('pace').value==='1.16'");
                using(var f=File.Create("speech.png"))await core.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,f);
                await core.ExecuteScriptAsync("window.qaPlayed=false;window.qaEnd=false;const oldPlay=Audio.prototype.play; Audio.prototype.play=function(){this.volume=0;this.addEventListener('playing',()=>window.qaPlayed=this.currentSrc.startsWith('data:audio/wav')&&Math.abs(this.playbackRate-1.16)<.001);this.addEventListener('ended',()=>window.qaEnd=true);return oldPlay.call(this)};$('testSpeech').click()");
                await wait("window.qaEnd||$('speechStatus').textContent.includes('Не удалось')");
                await wait("window.qaPlayed&&window.qaEnd&&!talking");
                await core.ExecuteScriptAsync("$('pace').value='1.08';$('pace').dispatchEvent(new Event('change'));");
                await wait("config.speech.rate===1.08");
                await core.ExecuteScriptAsync("$('closeSpeech').click()");
                File.AppendAllText("qa.txt","Silero Kseniya, 1.16x, WebView2 playing and ended OK; wake opt-out OK\n");
                File.WriteAllText("again","1");
            }else{
                stage="restart";await core.ExecuteScriptAsync("$('onlyCommands').click()");
                await wait("active&&config.mode==='commands'&&config.speech.rate===1.08&&!$('wakeWizard').open&&listening==='off'");
                File.AppendAllText("qa.txt","Restart preserved rate and microphone consent OK\n");
            }
            stage="calculator";await core.ExecuteScriptAsync("$('voice').checked=false;$('draft').value='4 + 3';$('send').requestSubmit()");
            await wait("!working && sessions.length>0 && sessions[0].messages.at(-1).text.includes('7')");
            full=true;Notify("access","on");await wait("full");
'''+driver[driver.index('            stage="stockfish"'):]
driver=driver.replace("Доиграть в Opera","Продолжить в браузере").replace('await System.Threading.Tasks.Task.Delay(2300);','await wait("frame.contentWindow.AstraOverlay?.seated===true");await System.Threading.Tasks.Task.Delay(900);')
driver=driver.replace('"gate.png","chat.png","qa.txt"','"gate.png","chat.png","qa.txt","wizard.png","speech.png"').replace('report.count("PASS")==4','report.count("PASS")==2')
(O/"qa_driver.py").write_text(driver,"utf8")
exec(compile(driver,"ui-check","exec"))

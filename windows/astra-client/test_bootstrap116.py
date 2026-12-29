"""Run RC6's real child-process protocol on an isolated copy of the four cached downloads."""
from pathlib import Path
import tempfile,shutil,subprocess,json,time,os,hashlib
BASE=Path(__file__).resolve().parent/'out/win116'
stage=BASE/'release'
cache=BASE/'retest/Speech114/giga-2.0.4'
assert cache.is_dir()
with tempfile.TemporaryDirectory(dir=BASE,prefix='bootstrap-') as tmp:
    root=Path(tmp)/'AstraOS'
    app=root/'App'
    home=root/'Profile/Speech114'
    store=home/cache.name
    store.mkdir(parents=True)
    app.mkdir()
    for name in ('asr114.py','giga114.py','silero_vad.onnx','voice_setup116.py','version.txt'):
        shutil.copyfile(stage/name,app/name)
    shutil.copyfile(stage/'version.txt',app/'installed.version')
    shutil.copytree(stage/'runtime',app/'runtime')
    for lib in (stage/"speech").glob("numpy*"):
        if lib.is_dir():shutil.copytree(lib,app/"speech"/lib.name)
    import sys
    sys.path.insert(0,str(stage))
    import giga114
    for name,(_,digest,size) in giga114.ASSETS.items():
        src=cache/name
        with src.open("rb") as f:assert src.stat().st_size==size and hashlib.file_digest(f,'sha256').hexdigest()==digest
        shutil.copyfile(src,store/name)
    env=dict(os.environ,LOCALAPPDATA=tmp,USERPROFILE=tmp,APPDATA=tmp)
    command=[app/'runtime/python.exe','-B','-I','-u','-X','utf8','voice_setup116.py','--install-giga']
    rows=[]
    for first in (True,False):
        start=time.monotonic()
        p=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,cwd=app,env=env)
        try:
            p.wait(timeout=200)
            lines=p.stdout.read().decode().splitlines()
        finally:
            p.stdin.close()
            if p.poll() is None:p.kill();p.wait()
        print(p.returncode,lines[-3:],flush=True)
        assert p.returncode==0 and lines[-1]=='result ready'
        assert (store/'lib').is_dir() and json.loads((home/'recognizer.json').read_text('utf8'))['engine']=='giga'
        assert not any(int(l.split()[1])>0 for l in lines if l.startswith('progress '))
        rows.append(dict(first=first,seconds=round(time.monotonic()-start,2),ready=True,cache=True,network_bytes=0))
    (BASE/'bootstrap116.json').write_text(json.dumps(rows,indent=2),'utf8')

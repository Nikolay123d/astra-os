"""User-initiated local, encrypted export. No credentials in the archive."""
import time
from pathlib import Path
import zipfile
def export(home):
    dest=Path.home()/"Downloads"/("Astra-Profile-"+str(int(time.time()))+".zip")
    dest.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(dest,"x") as z:
        for name in ("profile.dpapi","previous.dpapi","quota-ledger.json","memory.sqlite3"):
            if (home/name).is_file():z.write(home/name,name)
    return dict(message="Сохранила копию без ключей в Загрузки · "+dest.name)

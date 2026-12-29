import json,hashlib
from pathlib import Path
with open("baseline.exe","rb") as base,open("updated.bin","rb") as diff,open("files/AstraOS-1.1.1-rc4-Windows-x64.exe","wb") as out:
    assert hashlib.file_digest(base,"sha256").hexdigest()=="c77f555226ee19f22bbbd1335addd29cfc3015c4bb9fa61f337736cf88338162"
    for start,length in json.loads(Path("ranges.json").read_text("ascii")):
        if start<0:block=diff.read(length)
        else:
            base.seek(start)
            block=base.read(length)
        assert len(block)==length
        out.write(block)
    assert not diff.read(1)

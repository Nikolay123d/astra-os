import json,hashlib
from pathlib import Path
with open("baseline.exe","rb") as base,open("updated.bin","rb") as diff,open("files/AstraOS-1.1.1-rc2-Windows-x64.exe","wb") as out:
    assert hashlib.file_digest(base,"sha256").hexdigest()=="d7763b6c20a370d951873953cea0dbe0efc6f731820b7bda7ebee85ae63d0045"
    for start,length in json.loads(Path("ranges.json").read_text("ascii")):
        if start<0:block=diff.read(length)
        else:
            base.seek(start)
            block=base.read(length)
        assert len(block)==length
        out.write(block)
    assert not diff.read(1)

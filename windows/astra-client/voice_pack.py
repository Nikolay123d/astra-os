"""Build the same pinned CPU voice used in the personal edition."""
from prepare import C,A,put,check,shutil,Path
import voice
def bundle(folder):
    target=folder/"speech"
    check(A/"v5_5_ru.pt",voice.SHA.upper())
    put(A/"v5_5_ru.pt",target)
    libs=A/"silero-libs"
    names="filelock fsspec jinja2 markupsafe mpmath networkx sympy torch torchgen functorch typing_extensions".split()
    omit=shutil.ignore_patterns("__pycache__","*.pyc","*.lib","*.h","*.hpp","*.cu","*.cuh","*.pdb","include","test","tests","testing_none","*.pyi","*.exe","*.bat","*.cmd")
    for item in libs.iterdir():
        if item.name.split("-")[0] in names or item.name=="typing_extensions.py":
            if item.is_dir():shutil.copytree(item,target/item.name,ignore=omit,dirs_exist_ok=True)
            else:put(item,target)
    for name in ("numpy","numpy.libs","numpy-2.5.0.dist-info"):
        shutil.copytree(C/"out/win110/core"/name,target/name,dirs_exist_ok=True,ignore=omit)
    (target/"Silero-LICENSE.txt").write_text("""Silero Team, Silero Models, Russian TTS v5_5_ru. Weights unmodified.
https://github.com/snakers4/silero-models
https://models.silero.ai/models/tts/ru/v5_5_ru.pt
Creative Commons Attribution-NonCommercial 4.0 International
https://creativecommons.org/licenses/by-nc/4.0/
Use the Silero component for non-commercial purposes only.
CPU inference via PyTorch. See individual dependency license files in *.dist-info.
""","utf8")
    put(C/"voice.py",folder)
if __name__=="__main__":bundle(C/"out/win111/release")

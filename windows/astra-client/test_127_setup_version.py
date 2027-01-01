"""Exercise the actual installer version parser, without running installation."""
from pathlib import Path
import os
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent
HARNESS=r"""
using System;
using System.IO;
partial class Setup {
    static Blob[] parts=new Blob[0];
    internal static void TestVersions(string folder) {
        string p=Path.Combine(folder,"installed.version");
        foreach(string value in new[]{"1.1.1-rc12.6","1.1.1-rc12.7","1.1.1-rc12","1.1.0","1.1.0-beta.2"}){
            File.WriteAllText(p,value+"\r\n");
            if(FileVersion(folder)!=value)throw new Exception("Version rejected: "+value);
        }
        foreach(string value in new[]{"1.1.1-rc12.","1.1.1-rc..2","1.1.1-rc/12","1.1.1-rc12\n.7",new string('x',100)}){
            File.WriteAllText(p,value);
            if(FileVersion(folder)!="")throw new Exception("Invalid version accepted");
        }
    }
}
class VerifyVersion {
    public static void Main(string[] args){Setup.TestVersions(args[0]);}
}
"""

class SetupVersion(unittest.TestCase):
    def test_installed_version(self):
        compiler=Path(os.environ["SystemRoot"])/"Microsoft.NET/Framework64/v4.0.30319/csc.exe"
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            test=Path(folder)/"Harness.cs"
            test.write_text(HARNESS,encoding="utf-8")
            exe=test.with_suffix(".exe")
            refs="System.Drawing System.Windows.Forms System.IO.Compression System.IO.Compression.FileSystem System.Core Microsoft.CSharp".split()
            subprocess.run([compiler,"/nologo","/codepage:65001","/platform:x64","/main:VerifyVersion",
                            "/out:"+str(exe),*["/r:"+n+".dll" for n in refs],ROOT/"Setup.cs",test],check=True)
            subprocess.run([exe,folder],check=True,timeout=10)

if __name__=="__main__":unittest.main()

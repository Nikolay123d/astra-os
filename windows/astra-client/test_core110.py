"""Run from the client directory against fresh sources + staged dependencies."""
import tempfile,sys,subprocess,unittest,time
from pathlib import Path
C=Path(__file__).resolve().parent
sys.path.insert(1,str(C/"out/win110/release"))
import skills_core as s,client

class Core(unittest.TestCase):
    def test_selected_tools(self):
        for text,kind,arg in [
            ("Можешь открыть браузер?","open_browser",""),
            ("Пожалуйста, открой калькулятор","open_application","калькулятор"),
            ("Пожалуйста, переключись на окно Opera","window_control","Opera"),
            ("Можешь найти фильмы ужасов?","search_web","фильмы ужасов"),
            ("Оцени позицию в шахматах","chess_control",""),
            ("Включи разговорный режим","conversation_mode",""),
            ("Перейди в режим охоты","patrol_mode","")]:
            p=dict(name=kind,argument=arg)
            self.assertEqual(p,s.validate(p,text))
            self.assertIsNone(s.validate(dict(p,full=True),text))
            self.assertIsNone(s.validate(p,"Здравствуйте"))
            self.assertIsNone(s.validate(dict(p,argument="cmd.exe /c start"),text))
        self.assertIsNone(s.validate(dict(name="open_application",argument="opera"),"Открой Edge"))
        self.assertIsNone(s.validate(dict(name="open_application",argument="cmd"),"Открой cmd"))
    def test_math(self):
        for expr,expected in [("1+2*3","7"),("2**10","1024"),("10 / 4","2.5"),("1,1+0,2","1.3"),("(-4+5)*3","3")]:
            self.assertEqual(s.calculate(expr),expected)
        self.assertEqual(s.calculate("(3,)"),"3")  # Russian decimal separator, trailing zero omitted
        for expr in ("__import__('os')","9**9**9","1/0","1e9999","[1]","(3,4,5)", "1"*500):
            with self.assertRaises((ValueError,SyntaxError,ArithmeticError)):s.calculate(expr)
    def test_input_budget(self):
        a=s.context("я"*5000,[dict(role="user",text="日"*4000)]*500,"Задача")
        self.assertLessEqual(len(a),8)
        self.assertLessEqual(sum(len(x["content"].encode()) for x in a),2900)
        self.assertEqual(a[-1]["content"],"Задача")
    def test_upgrade(self):
        with tempfile.TemporaryDirectory() as d:
            old=C/"out/win104/release"
            subprocess.run([old/"runtime/python.exe","-B","-X","utf8","-c",
              "import sys,client; c=client.Client(client.Path(sys.argv[1])); c.settings['sessions']=[dict(id='x',title='Мой чат',messages=[dict(role='user',text='Добрый день')])]; c.settings['order'].reverse(); c.save()",d],check=True,cwd=old)
            c=client.Client(Path(d))
            self.assertEqual(c.settings["sessions"][0]["messages"][0]["text"],"Добрый день")
            self.assertEqual(c.settings["order"],list(reversed(client.REGISTRY)))
            c.unlocked=True
            def ask(text):return c.handle(dict(op="chat",text=text,i=1))["session"]["messages"][-1]
            self.assertEqual(ask("Посчитай 5*(6-2)")["text"],"20")
            self.assertEqual(ask("Сколько времени?")["model"],"Astra Core")
            self.assertIn("Напомню",ask("Напомни через 1 секунду перерыв")["text"])
            c.handle(dict(op="memory",name="Альма"))
            self.assertEqual(c.local.generations,0)
            c=client.Client(Path(d))
            c.unlocked=True
            self.assertEqual(c.handle(dict(op="memory"))["name"],"Альма")
            time.sleep(2.1)
            self.assertEqual(c.handle(dict(op="reminders-due"))["items"],["перерыв"])
            self.assertEqual(c.handle(dict(op="reminders-due"))["items"],[])
            self.assertTrue(any(x["id"]=="x" for x in c.settings["sessions"]))
if __name__=="__main__":unittest.main()

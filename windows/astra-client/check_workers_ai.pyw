"""Read-only Cloudflare probe from the Windows source checkout. Never writes credentials."""
from pathlib import Path
import sys
import queue
import threading
import tkinter as tk
from tkinter import ttk
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"shared"))
import imageproviders125 as provider

def main():
    window=tk.Tk()
    window.title("Astra OS · Проверка Workers AI")
    window.geometry("640x450")
    window.minsize(580,420)
    frame=ttk.Frame(window,padding=20)
    frame.pack(fill="both",expand=True)
    def line(value):
        ttk.Label(frame,text=value,wraplength=550,justify="left").pack(anchor="w",pady=6)
    line("Проверка Cloudflare Workers AI без сохранения")
    line("Проверка токена и каталога только на api.cloudflare.com через HTTPS. Без генерации, изменения прав и подключения к профилю.")
    line("Account ID со страницы аккаунта (32 символа, не Zone ID)")
    account=ttk.Entry(frame,show="•")
    account.pack(fill="x")
    line("API Token с правом Workers AI, без Bearer")
    key=ttk.Entry(frame,show="•")
    key.pack(fill="x")
    result=tk.StringVar()
    replies=queue.Queue()
    def report():
        try:message=replies.get_nowait()
        except queue.Empty:
            window.after(100,report)
            return
        result.set(message)
        check.configure(state="normal")
    def run():
        secret,identifier=key.get().strip(),account.get().strip().lower()
        for field in (key,account):field.delete(0,tk.END)
        check.configure(state="disabled")
        result.set("Идёт проверка…")
        def probe():
            try:
                _,message=provider.check("cf_image",secret,identifier)
                text=str(message)
                for value in (secret,identifier):
                    if value:text=text.replace(value,"•••")
                replies.put(text)
            except Exception:
                replies.put("Сбой проверки. Секреты не сохранены.")
        threading.Thread(target=probe,daemon=True).start()
        window.after(100,report)
    check=ttk.Button(frame,text="Проверить без сохранения",command=run)
    check.pack(pady=12,anchor="w")
    ttk.Label(frame,textvariable=result,wraplength=550,justify="left").pack(fill="x")
    ttk.Button(frame,text="Закрыть",command=window.destroy).pack(side="bottom",anchor="e")
    window.mainloop()

if __name__=="__main__":main()

"""Windows-only local-engine benchmark. No UI, downloads or user profile."""
import ctypes as c
import json
import os
import platform
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out/win113"
STAGE = OUT / "release"
RESULT = OUT / "qwen-results.json"
MODEL = ROOT / "out/win110/qa-models/Qwen3-1.7B-Q8_0.gguf"
CLOCK = time.perf_counter


def available():
    mem = (c.c_uint64 * 8)()
    mem[0] = 64
    if not c.windll.kernel32.GlobalMemoryStatusEx(c.byref(mem)):
        raise c.WinError()
    return mem[2] // 2**20


def snapshot(proc):
    handle = c.c_void_p(int(proc._handle))
    times = (c.c_uint64 * 4)()
    if not c.windll.kernel32.GetProcessTimes(handle, *(c.byref(times, i * 8) for i in range(4))):
        raise c.WinError()
    # PROCESS_MEMORY_COUNTERS_EX (x64), skipping cb + PageFaultCount.
    mem = (c.c_uint64 * 10)()
    mem[0] = c.sizeof(mem)
    if not c.windll.psapi.GetProcessMemoryInfo(handle, c.byref(mem), c.sizeof(mem)):
        raise c.WinError()
    return dict(cpu_seconds=round((times[2]+times[3])/1e7, 4), rss_mib=round(mem[2]/2**20, 1),
                peak_rss_mib=round(mem[1]/2**20, 1), private_mib=round(mem[9]/2**20, 1))


def main():
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(STAGE))
    import local_engine as engine
    assert engine.BIN == STAGE/"engine/llama-server.exe"
    results = dict(test="P113-QWEN", version=(STAGE/"version.txt").read_text().strip(),
                   os=platform.platform(), cpu=platform.processor(), logical_processors=os.cpu_count(),
                   total_ram_mib=engine.ram()//2**20, available_start_mib=available(),
                   ngl=0, context=4096, threads=max(1,min(6,(os.cpu_count() or 2)//2)),
                   model=MODEL.name, model_bytes=MODEL.stat().st_size, endpoint="127.0.0.1",
                   api="local_engine.Local.reply", external_calls=0, status="RUNNING", requests=[])
    def save():
        RESULT.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    save()
    started = CLOCK()
    prompts = [("Сколько будет 7 плюс 5? Ответь только числом.", "12"),
               ("What is the capital of Italy? Reply with the English name only.", "Rome"),
               ("Яка столиця України? Дай відповідь одним словом українською.", "Київ"),
               ("Какой город является столицей Франции? Ответь одним словом.", "Париж")]
    with tempfile.TemporaryDirectory(prefix="astra-qwen111-") as tmp:
        local = engine.Local(tmp)
        proc = None
        timer = threading.Timer(250, local.close)
        timer.daemon = True
        timer.start()
        try:
            if MODEL.stat().st_size != engine.weights.SIZE:
                raise ValueError("Unexpected model size")
            results["sha256"] = engine.weights.digest(MODEL)
            if results["sha256"] != engine.weights.SHA:
                raise ValueError("Unexpected model hash")
            results["verification_s"] = round(CLOCK()-started,3)
            now = CLOCK()
            local.connect({"path":str(MODEL)})
            proc = local.proc
            results.update(start_s=round(CLOCK()-now,3), ready=snapshot(proc))
            save()
            print("Local server ready", results["start_s"], flush=True)
            for prompt, expected in prompts:
                if CLOCK()-started>170 and results["requests"]:
                    break
                before = snapshot(proc)
                count = local.generations
                now = CLOCK()
                answer = local.reply([{"role":"system","content":"You are Astra. Answer in the requested language and format."},
                                      {"role":"user","content":prompt}],threading.Event())
                elapsed = CLOCK()-now
                after = snapshot(proc)
                tokens = local.last_usage.get("completion_tokens",0)
                generation = elapsed-local.ttft/1000
                passed = answer.strip().rstrip(".!").casefold()==expected.casefold() and local.generations-count==1
                item = dict(prompt=prompt, expected=expected, answer=answer, status="PASS" if passed else "FAIL",
                            generations=local.generations-count, ttft_ms=local.ttft, elapsed_s=round(elapsed,4),
                            usage=local.last_usage, tokens_per_second_including_prompt=round(tokens/elapsed,3) if tokens else None,
                            tokens_per_second_after_first=round((tokens-1)/generation,3) if tokens>1 and generation>0 else None,
                            cpu_percent_of_host=round((after["cpu_seconds"]-before["cpu_seconds"])*100/elapsed/(os.cpu_count() or 1),1),
                            process=after,available_ram_mib=available())
                results["requests"].append(item)
                save()
                print(item,flush=True)
            results["status"]="PASS" if results["requests"] and all(r["status"]=="PASS" for r in results["requests"]) else "FAIL"
        except Exception as exc:
            results.update(status="BLOCKED",error=type(exc).__name__)
        finally:
            timer.cancel()
            local.close()
            results.update(server_stopped=proc is None or proc.poll() is not None, local_calls=local.generations,
                           total_s=round(CLOCK()-started,3),available_end_mib=available())
            save()
            print(results["status"], "server stopped:", results["server_stopped"],flush=True)
    return 0 if results["status"]=="PASS" and results["server_stopped"] else 1


if __name__=="__main__":
    sys.exit(main())

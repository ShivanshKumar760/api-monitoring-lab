import argparse
import threading
import time 
import urllib.request

parser = argparse.ArgumentParser()
parser.add_argument("host",help="IP or host name of the API(no path)")
parser.add_argument("--workers",type=int,default=8,help="parallel client")
parser.add_argument("--seconds",type=int,default=120,help="how long to run")
parser.add_argument("--ms",type=int,default=300,help="CPU time each /load request burn")
args = parser.parse_args()

base = args.host.rstrip("/")
if not base.startswith("http"):
    base = "http://"+base 
target = f"{base}/load?ms={args.ms}"

stop_at = time.time() + args.seconds
lock = threading.Lock()
stats = {"ok":0,"err":0}

def worker():
    while time.time() < stop_at:
        try:
            with urllib.request.urlopen(target,timeout=30) as resp:
                resp.read()
            with lock:
                stats["ok"] +=1
        except Exception:
            with lock:
                stats["err"] +=1
            time.sleep(0.5)

threads = [threading.Thread(target=worker,daemon=True) for _ in range(args.workers)]
for t in threads:
    t.start()

print(f"Hitting {target} with {args.workers} workers for {args.seconds}s (Ctrl+C to stop)")
last_ok=0
try:
    while any(t.is_alive() for t in threads):
        time.sleep(5)
        with lock:
            ok,err = stats["ok"],stats["err"]
        print(f"{time.strftime('%H:%M:%S')} ok={ok} errors={err} ~{(ok-last_ok)/5:.1f} req/s")
        last_ok = ok 
except KeyboardInterrupt:
    stop_at = 0
print("Done.")
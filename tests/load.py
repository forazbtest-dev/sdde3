"""ضغط: 300 عميل في نفس الوقت. python tests/load.py http://127.0.0.1:5000  (على نسخة تجريبية بس، ORDER_LIMIT=1000)"""
import json, sys, threading, time, urllib.parse, urllib.request
base, times, errors = sys.argv[1], [], []
gate = threading.Barrier(300)

def hit(path, data=None):
    t = time.time()
    with urllib.request.urlopen(base + path, data and urllib.parse.urlencode(data).encode(), timeout=30) as r:
        body = r.read()
    times.append(time.time() - t)
    return body

def customer(n):
    gate.wait()
    try:
        token = json.loads(hit("/order", dict(name=f"c{n}", phone="01000000000", kind="pickup", request="x", method="cash")))["token"]
        for _ in range(5):
            hit("/order/" + token)
    except Exception as e:
        errors.append(repr(e))

start = time.time()
threads = [threading.Thread(target=customer, args=(n,)) for n in range(300)]
[t.start() for t in threads]; [t.join() for t in threads]
times.sort()
print(f"requests={len(times)} errors={len(errors)} total={time.time()-start:.1f}s median={times[len(times)//2]:.2f}s p95={times[int(len(times)*.95)]:.2f}s", errors[:2])

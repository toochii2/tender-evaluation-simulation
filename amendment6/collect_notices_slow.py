"""Amendment 6: collect_notices.py at a slower pace. Usage: python3 -B -I amendment6/collect_notices_slow.py <out_dir>

The first collection sent requests faster than the service allows, and refused requests left weeks incomplete. This wrapper
runs the frozen script unchanged except that requests are sent one at a time, at most one a second, and a refused request
is repeated after a wait of one minute, up to 15 times. The sample, fields and seed are the same.
"""
import json
import subprocess
import threading
import time
from pathlib import Path

lock, last, seen = threading.Lock(), [0.0], {}


def run(cmd, **kw):
    with lock:
        for k in range(15):
            time.sleep(max(0, last[0] + 1.0 - time.time()))
            r = subprocess.run(["curl", "-sL", "-m", "60", "-w", "\n%{http_code}", cmd[-1]], capture_output=True)
            last[0] = time.time()
            body, _, code = r.stdout.rpartition(b"\n")
            seen[code.decode()] = seen.get(code.decode(), 0) + 1
            n = sum(seen.values())
            if n % 25 == 0 or code != b"200":
                print(n, seen, flush=True)
            if code == b"200":
                return subprocess.CompletedProcess(cmd, 0, body, b"")
            if code == b"404":
                break
            time.sleep(60)
    return subprocess.CompletedProcess(cmd, 1, b"", b"")


class Paced:
    CompletedProcess, run = subprocess.CompletedProcess, staticmethod(run)


src = Path(__file__).with_name("collect_notices.py").read_text().replace("import subprocess\n", "")
exec(compile(src, "collect_notices.py", "exec"), dict(__name__="__main__", subprocess=Paced))
print("responses", json.dumps(seen))

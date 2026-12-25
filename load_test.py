import os
import time
import uuid
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import httpx

URL = os.getenv("TARGET_URL", "http://gateway:8000/v1/chat")
KEY = os.environ["LOAD_KEY"]
DURATION = int(os.getenv("DURATION", "180"))
WORKERS = int(os.getenv("WORKERS", "20"))


def worker(end):
    results = Counter()
    while time.time() < end:
        try:
            # Koneksi baru tiap request, supaya pod yang baru muncul ikut kebagian.
            r = httpx.post(URL, headers={"x-api-key": KEY}, json={"message": str(uuid.uuid4())}, timeout=10)
            results[str(r.status_code)] += 1
        except httpx.HTTPError:
            results["gagal"] += 1
    return results


def main():
    start = time.time()
    total = Counter()
    with ThreadPoolExecutor(WORKERS) as pool:
        for result in pool.map(worker, [start + DURATION] * WORKERS):
            total += result
    seconds = time.time() - start
    count = sum(total.values())
    print(f"Lama       : {seconds:.0f} detik")
    print(f"Total      : {count} request")
    print(f"Per detik  : {count / seconds:.1f}")
    for status, n in sorted(total.items()):
        print(f"Status {status:6}: {n}")


main()
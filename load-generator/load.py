
import concurrent.futures
import time
import urllib.error
import urllib.request

URL = "http://localhost:8000/work?iterations=2000000"
CONCURRENCY = 12
DURATION_SECONDS = 120


def send_request():
    try:
        with urllib.request.urlopen(URL, timeout=30) as response:
            return response.status
    except (urllib.error.URLError, TimeoutError) as error:
        return f"ERROR: {error}"


end_time = time.time() + DURATION_SECONDS
request_count = 0
errors = 0

print(f"Sending concurrent CPU workload to {URL}")
print(f"Concurrency: {CONCURRENCY}; duration: {DURATION_SECONDS}s")
print("Press Ctrl+C to stop early.")

try:
    with concurrent.futures.ThreadPoolExecutor(
        max_workers=CONCURRENCY
    ) as executor:
        while time.time() < end_time:
            futures = [
                executor.submit(send_request)
                for _ in range(CONCURRENCY)
            ]
            for future in concurrent.futures.as_completed(futures):
                result = future.result()
                request_count += 1
                if result != 200:
                    errors += 1
            print(
                f"Completed: {request_count} | Errors: {errors}",
                flush=True,
            )
except KeyboardInterrupt:
    print("\nLoad test stopped.")

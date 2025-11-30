import requests
import concurrent.futures
import time
import threading
from settings import STRESS_TEST

# We use a thread-local session to reuse TCP connections (Keep-Alive)
# This mimics real browser behavior and is MUCH faster than opening a new connection every time.
thread_local = threading.local()

def get_session():
    if not hasattr(thread_local, "session"):
        thread_local.session = requests.Session()
    return thread_local.session

def send_request(request_id):
    session = get_session()
    try:
        start = time.time()
        # timeout is crucial to prevent threads from hanging forever
        response = session.get(STRESS_TEST['TARGET_URL'], timeout=STRESS_TEST['TIMEOUT']) 
        latency = time.time() - start
        
        return {
            "status": response.status_code,
            "data": response.json(),
            "latency": latency
        }
    except Exception as e:
        return {"status": "error", "error": str(e)}

def run_stress_test():
    print(f"🚀 Starting Stress Test: {STRESS_TEST['TOTAL_REQUESTS']} requests with {STRESS_TEST['CONCURRENT_THREADS']} concurrent threads...")
    print(f"Target: {STRESS_TEST['TARGET_URL']}")
    print("NOTE: Using Session reuse for higher throughput without killing the OS.")
    print("-" * 50)

    success_count = 0
    error_count = 0
    total_latency = 0
    
    start_time = time.time()

    with concurrent.futures.ThreadPoolExecutor(max_workers=STRESS_TEST['CONCURRENT_THREADS']) as executor:
        future_to_req = {executor.submit(send_request, i): i for i in range(STRESS_TEST['TOTAL_REQUESTS'])}
        
        for future in concurrent.futures.as_completed(future_to_req):
            result = future.result()
            
            if isinstance(result, dict) and result.get('status') == 200 and result.get('data', {}).get('status') == 'success':
                success_count += 1
                total_latency += result.get('latency', 0)
            else:
                error_count += 1
                
            if (success_count + error_count) % 200 == 0:  # Print progress every 100 requests
                print(f"Processed {success_count + error_count}/{STRESS_TEST['TOTAL_REQUESTS']} requests... (Errors: {error_count})")

    duration = time.time() - start_time
    if duration == 0: 
        duration = 0.001  # Prevent div by zero
    rps = (success_count + error_count) / duration

    print("-" * 50)
    print("✅ STRESS TEST COMPLETE")
    print("-" * 50)
    print(f"Total Time:     {duration:.2f} seconds")
    print(f"Throughput:     {rps:.2f} Requests Per Second (RPS)")
    print(f"Successful:     {success_count}")
    print(f"Failed:         {error_count}")
    if success_count > 0:
        print(f"Avg Latency:    {total_latency / success_count:.4f} seconds")
    print("-" * 50)
    print("Check your 'load_balancer.py' dashboard now!")

if __name__ == "__main__":
    run_stress_test()
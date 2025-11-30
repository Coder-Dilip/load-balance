import requests
from requests.adapters import HTTPAdapter
from requests.packages.urllib3.util.retry import Retry
import threading
import time
import concurrent.futures
from flask import Flask, jsonify, render_template_string
from settings import BACKEND_SERVERS, RETRY_CONFIG, POOL_CONFIG, HEALTH_CHECK

app = Flask(__name__)

# --- CONFIGURATION ---
SERVERS_CONFIG = BACKEND_SERVERS

# --- NETWORK CONFIGURATION ---
backend_session = requests.Session()
health_check_session = requests.Session()

retry_strategy = Retry(
    total=RETRY_CONFIG['TOTAL'],
    backoff_factor=RETRY_CONFIG['BACKOFF_FACTOR'],
    status_forcelist=RETRY_CONFIG['STATUS_FORCELIST'],
    allowed_methods=["GET", "POST"]
)

health_check_retry = Retry(
    total=0,  # Fail fast on health checks
    connect=1,
    read=1,
    allowed_methods=["GET"]
)

adapter = HTTPAdapter(
    pool_connections=POOL_CONFIG['CONNECTIONS'],
    pool_maxsize=POOL_CONFIG['MAXSIZE'],
    max_retries=retry_strategy
)
hc_adapter = HTTPAdapter(
    pool_connections=POOL_CONFIG['CONNECTIONS'],
    pool_maxsize=POOL_CONFIG['MAXSIZE'],
    max_retries=health_check_retry
)

backend_session.mount("http://", adapter)
health_check_session.mount("http://", hc_adapter)

class ThreadSafeRoundRobin:
    def __init__(self, servers):
        self.servers = servers
        self.length = len(servers)
        self.counter = -1 # Start at -1 so first request is 0
        self.lock = threading.Lock()
        
    def update_servers(self, new_servers):
        with self.lock:
            # We must be careful here. If the pool shrinks, reset counter.
            self.servers = new_servers
            self.length = len(new_servers)
            # If counter is out of bounds due to shrinkage, reset
            if self.counter >= self.length:
                self.counter = -1
                
    def get_next(self):
        with self.lock:
            if self.length == 0:
                return None
            # Simple, atomic modulo increment
            self.counter = (self.counter + 1) % self.length
            return self.servers[self.counter]

# Global State
lb_cycle = ThreadSafeRoundRobin([]) 
server_status = {s['url']: "UNKNOWN" for s in SERVERS_CONFIG}
server_counts = {s['url']: 0 for s in SERVERS_CONFIG} 
stats_lock = threading.Lock()

# --- HEALTH CHECKER ---
def check_server_health(server):
    url = server['url']
    weight = server['weight']
    try:
        # Very short timeout for health checks
        resp = health_check_session.get(f"{url}/health", timeout=HEALTH_CHECK['TIMEOUT'])
        if resp.status_code == 200:
            return url, "UP", weight
        return url, "DOWN", 0
    except Exception:
        return url, "DOWN", 0

def health_check_loop():
    global lb_cycle
    print("Starting Health Check Loop...")
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(SERVERS_CONFIG)) as executor:
        while True:
            start_time = time.time()
            
            # 1. Submit checks
            futures = [executor.submit(check_server_health, s) for s in SERVERS_CONFIG]
            
            results = []
            # 2. Gather results
            for f in concurrent.futures.as_completed(futures):
                results.append(f.result())

            # --- THE FIX IS HERE ---
            # We MUST sort the results. `as_completed` returns in random order 
            # based on who responds first. Sorting ensures the list structure 
            # is always [5001, 5001, 5002, 5003] and not [5002, 5001, 5003, 5001].
            results.sort(key=lambda x: x[0]) 

            temp_pool = []
            for url, status, weight in results:
                server_status[url] = status
                if status == "UP" and weight > 0:
                    temp_pool.extend([url] * weight)
            
            # Update the balancer
            lb_cycle.update_servers(temp_pool)
            
            # Sleep remainder of 2 seconds
            elapsed = time.time() - start_time
            time.sleep(max(0.1, HEALTH_CHECK['INTERVAL'] - elapsed))

thread = threading.Thread(target=health_check_loop, daemon=True)
thread.start()

# --- ROUTES ---

@app.route('/dispatch')
def dispatch_request():
    server = lb_cycle.get_next()
    if not server:
        return jsonify({"status": "error", "message": "No healthy backends"}), 503
    
    try:
        # Proxy to backend
        response = backend_session.get(server, timeout=2)
        
        with stats_lock:
            server_counts[server] += 1
            
        return jsonify({
            "status": "success", 
            "served_by": server,
            "response": response.json()
        })
    except Exception:
        return jsonify({"status": "error", "message": "Backend failure"}), 502

@app.route('/')
def dashboard():
    return render_template_string(HTML_TEMPLATE, servers=SERVERS_CONFIG)

@app.route('/stats')
def get_stats():
    # Only send unique counts logic to frontend
    return jsonify({
        "statuses": server_status, 
        "counts": server_counts
    })

# --- FRONTEND (Unchanged) ---
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>High Perf Load Balancer</title>
    <style>
        .control-group {
            margin-bottom: 10px;
        }
        label {
            display: inline-block;
            width: 150px;
            margin-right: 10px;
        }
        input[type="number"] {
            width: 100px;
            padding: 5px;
            margin-right: 10px;
        }
        .simulate-btn {
            padding: 8px 20px;
            background-color: #4CAF50;
            color: white;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            font-size: 16px;
            margin-top: 10px;
        }
        .simulate-btn:hover {
            background-color: #45a049;
        }
        body { font-family: 'Segoe UI', sans-serif; text-align: center; padding: 20px; background: #f0f2f5; }
        h1 { color: #333; }
        .server-container { display: flex; justify-content: center; gap: 20px; margin-top: 30px; flex-wrap: wrap;}
        
        .server-box { 
            position: relative; width: 180px; padding: 20px; 
            border: 2px solid #ddd; border-radius: 12px; transition: all 0.3s ease-in-out; 
            background: white; transform: scale(1);
            box-shadow: 0 4px 6px rgba(0,0,0,0.05);
            display: flex; flex-direction: column; align-items: center;
        }
        
        .status-indicator {
            width: 10px;
            height: 10px;
            border-radius: 50%;
            margin-top: 8px;
            background: #ddd;
            transition: all 0.3s ease;
        }
        
        .UP .status-indicator {
            background: #4CAF50;
            box-shadow: 0 0 10px rgba(76, 175, 80, 0.5);
        }
        
        .DOWN .status-indicator {
            background: #f44336;
            box-shadow: 0 0 10px rgba(244, 67, 84, 0.5);
        }
        
        .weight-badge {
            position: absolute; top: -10px; right: -10px;
            background: #FF9800; color: white; width: 30px; height: 30px;
            border-radius: 50%; display: flex; align-items: center; justify-content: center;
            font-weight: bold; font-size: 14px; border: 2px solid white;
            box-shadow: 0 2px 4px rgba(0,0,0,0.2);
        }

        .count-display {
            font-size: 2.5em; font-weight: bold; color: #555; margin: 10px 0;
        }
        .count-label { font-size: 0.8em; text-transform: uppercase; color: #999; letter-spacing: 1px;}

        .UP { border-color: #4CAF50; background-color: #f1f8e9; }
        .DOWN { 
            border-color: #f44336; 
            background-color: #ffebee; 
            opacity: 0.9;
            transform: scale(0.98);
            box-shadow: 0 2px 4px rgba(244, 67, 54, 0.2);
        }
        
        .status-text { font-weight: bold; font-size: 0.9em; margin-top: auto; display: block; }
        .UP .status-text { 
            color: #2e7d32;
            font-weight: 600;
            letter-spacing: 0.5px;
        }
        .DOWN .status-text { 
            color: #c62828;
            font-weight: 600;
            letter-spacing: 0.5px;
            text-transform: uppercase;
            font-size: 0.85em;
        }

        .controls {
            background: white; padding: 20px; border-radius: 50px; display: inline-flex;
            gap: 10px; align-items: center; box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        }
        
        input { 
            padding: 10px 15px; font-size: 1.2em; width: 80px; text-align: center; 
            border: 2px solid #eee; border-radius: 10px; outline: none;
        }
        input:focus { border-color: #2196F3; }

        button { 
            padding: 12px 30px; font-size: 1.1em; cursor: pointer; 
            background: #2196F3; color: white; border: none; border-radius: 30px; 
            transition: 0.2s;
        }
        button:hover { background: #1976D2; }
        button:active { transform: scale(0.95); }
        
        #log { margin: 25px auto; padding: 15px; max-width: 600px; background: #fff; border-radius: 8px; min-height: 20px; color: #555; }
    </style>
</head>
<body>
    <h1>System Dashboard (Connection Pooled)</h1>
    <p>Server 5001 (Weight 3) | Servers 5002/5003 (Weight 1)</p>
    
    <div class="controls">
        <div class="control-group">
            <label for="userCount">Number of Requests:</label>
            <input type="number" id="userCount" min="1" value="1000">
        </div>
        <div class="control-group">
            <label for="batchSize">Batch Size:</label>
            <input type="number" id="batchSize" min="1" max="500" value="100">
        </div>
        <button onclick="simulateTraffic()" class="simulate-btn">Simulate Traffic</button>
    </div>

    <div id="log">Ready to balance load...</div>
    
    <div class="server-container">
        {% for server in servers %}
        <div class="server-box" id="box-{{ server.url }}">
            <div class="weight-badge" title="Weight">{{ server.weight }}</div>
            <h3>Port {{ server.url.split(':')[-1] }}</h3>
            
            <div class="count-display" id="count-{{ server.url }}">0</div>
            <div class="count-label">Requests Handled</div>

            <span class="status-text" id="status-{{ server.url }}">Checking...</span>
            <div class="status-indicator" id="indicator-{{ server.url }}"></div>
        </div>
        {% endfor %}
    </div>

    <script>
        async function simulateTraffic() {
            const count = parseInt(document.getElementById('userCount').value);
            const batchSize = parseInt(document.getElementById('batchSize').value);
            const log = document.getElementById('log');
            
            if (isNaN(count) || count < 1) {
                log.innerText = 'Please enter a valid number of requests (minimum 1)';
                log.style.color = 'red';
                return;
            }
            
            if (isNaN(batchSize) || batchSize < 1) {
                log.innerText = 'Please enter a valid batch size (minimum 1)';
                log.style.color = 'red';
                return;
            }
            
            log.innerText = `Starting ${count} requests (in batches of ${batchSize})...`;
            log.style.color = '#555';

            let success = 0;
            let failures = 0;

            for (let i = 0; i < count; i += batchSize) {
                const batchPromises = [];
                const currentBatchSize = Math.min(batchSize, count - i);
                
                for (let j = 0; j < currentBatchSize; j++) {
                    batchPromises.push(
                        fetch('/dispatch')
                        .then(r => r.json())
                        .catch(e => ({status: 'error'})) 
                    );
                }

                const results = await Promise.all(batchPromises);
                
                const batchSuccess = results.filter(r => r.status === 'success').length;
                success += batchSuccess;
                failures += (results.length - batchSuccess);
                
                log.innerText = `Processed ${i + currentBatchSize}/${count}... (Success: ${success} | Failed: ${failures})`;
                
                if (i % 500 === 0) updateDashboard();
            }
            
            log.innerText = `Simulation Complete! Success: ${success} | Failed: ${failures}`;
            if(failures > 0) log.style.color = '#c62828';
            else log.style.color = '#2e7d32';
            updateDashboard();
        }

        function updateDashboard() {
            fetch('/stats').then(r => r.json()).then(data => {
                for (const [url, status] of Object.entries(data.statuses)) {
                    const box = document.getElementById(`box-${url}`);
                    const text = document.getElementById(`status-${url}`);
                    const count = document.getElementById(`count-${url}`);
                    
                    if(box) {
                        box.className = `server-box ${status}`;
                        text.innerText = status;
                        if(data.counts && data.counts[url] !== undefined) {
                            count.innerText = data.counts[url];
                        }
                    }
                }
            });
        }
        
        setInterval(updateDashboard, 2000);
    </script>
</body>
</html>
"""

if __name__ == '__main__':
    print("Starting Optimized Load Balancer on port 8080...")
    # Threaded=True is essential for concurrency!
    app.run(port=8080, threaded=True)
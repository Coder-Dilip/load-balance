# Load Balancing Demo with Python

A high-performance load balancer implementation in Python using Flask (cause it breaks and its fun to scale it) and Waitress, featuring weighted round-robin load balancing, health checks, and a real-time dashboard.

## Key Features

- **Weighted Round-Robin** load balancing algorithm
- **Health Monitoring** with configurable intervals
- **Connection Pooling** for high performance
- **Real-time Dashboard** with server statistics
- **Stress Testing** script to simulate high traffic
- **Thread-safe** implementation for concurrent requests

## Prerequisites

- Python 3.7+
- pip (Python package manager)

## Installation

1. Clone the repository (if not already done)
2. Create and activate a virtual environment (recommended):
   ```bash
   python -m venv venv
   .\venv\Scripts\activate  # On Windows
   # OR
   source venv/bin/activate  # On macOS/Linux
   ```

3. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Create .env file by copying the content present in .env.example file

## Running the Demo

### 1. Start the Backend Servers

Open a terminal and run:
```bash
python start_backend_servers.py
```
This will start 4 backend servers on ports 5001-5004. Add or remove ports as you need.

### 2. Start the Load Balancer

Open a new terminal (keep the backend servers running) and run:
```bash
python wsgi.py
```
This will start the load balancer on port 8080.

### 3. Access the Dashboard

Open your web browser and navigate to:
```
http://localhost:8080
```

## Running Stress Tests

To simulate traffic on your load balancer, use the stress test script in a new terminal:

```bash
python stress_test.py
```

This will send 2000 requests with 200 concurrent threads by default. You can modify these values in `stress_test.py` if needed.

## Understanding the Dashboard

The dashboard shows:
- Real-time status of each backend server (UP/DOWN)
- Number of requests handled by each server
- Server weights and configuration
- Response times and health status

## Configuration

You can modify the following configurations:

1. **Backend Servers**: Edit `SERVERS_CONFIG` in `load_balancer.py`
   ```python
   SERVERS_CONFIG = [
       {"url": "http://127.0.0.1:5001", "weight": 2},  # Higher weight = more traffic
       {"url": "http://127.0.0.1:5002", "weight": 1},
       # Add more servers as needed
   ]
   ```

2. **Health Check Interval**: Modify the sleep time in `health_check_loop()` in `load_balancer.py`

3. **Stress Test Parameters**: Adjust in `stress_test.py`
   ```python
   TOTAL_REQUESTS = 2000     # Total number of requests
   CONCURRENT_THREADS = 200  # Number of concurrent requests
   REQUEST_TIMEOUT = 10      # Timeout in seconds
   ```

## How It Works

1. The load balancer uses a weighted round-robin algorithm to distribute requests.
2. Health checks run every 2 seconds to monitor server status.
3. The dashboard updates in real-time to show server status and request distribution.
4. The stress test script simulates multiple concurrent users to test the system's performance.

## Dependencies

- Flask: Web framework
- Requests: HTTP client
- Waitress: Production WSGI server

All dependencies are listed in `requirements.txt`.

## License

This project is open source and available under the MIT License.

---

Happy load balancing! 🚀

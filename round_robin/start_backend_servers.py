import threading
import logging
from backend import create_app
from settings import SERVER_CONFIG

# Configure logging to reduce output
logging.basicConfig(level=logging.WARNING)
logging.getLogger('werkzeug').setLevel(logging.ERROR)

def run_server(port):
    """Run a Flask server on the specified port."""
    app = create_app(port)
    print(f" -> Backend started on port {port}")
    app.run(
        host=SERVER_CONFIG['HOST'],
        port=port,
        threaded=True,
        debug=SERVER_CONFIG['DEBUG'],
        use_reloader=False
    )

def main():
    # Ports for the backend servers
    ports = SERVER_CONFIG['PORTS']
    
    print("Starting backend servers...")
    threads = []
    
    for port in ports:
        t = threading.Thread(target=run_server, args=(port,))
        t.daemon = True
        t.start()
        threads.append(t)
    
    # Keep main thread alive
    try:
        for t in threads:
            t.join()
    except KeyboardInterrupt:
        print("\nStopping servers...")

if __name__ == "__main__":
    main()
from load_balancer import app
from waitress import serve
import os
from settings import SERVER_CONFIG

if __name__ == '__main__':
    # Server configuration from settings
    host = SERVER_CONFIG['HOST']
    port = SERVER_CONFIG['PORT']
    
    # Calculate number of threads based on CPU cores and multiplier
    num_threads = os.cpu_count() * SERVER_CONFIG['THREADS_MULTIPLIER'] + 1
    
    print(f"Starting Waitress server on {host}:{port} with {num_threads} threads...")
    
    serve(
        app,
        host=host,
        port=port,
        threads=num_threads,
        connection_limit=1000,  # Increased from default
        cleanup_interval=30,    # Clean up idle connections every 30s
        channel_timeout=10      # Timeout for request processing
    )
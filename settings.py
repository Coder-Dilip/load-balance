import os
import json
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
env_path = Path(__file__).parent / '.env'
load_dotenv(env_path)

# Server Configuration
SERVER_CONFIG = {
    'HOST': os.getenv('SERVER_HOST', '0.0.0.0'),
    'PORT': int(os.getenv('SERVER_PORT', '8080')),
    'DEBUG': os.getenv('DEBUG', 'False').lower() == 'true',
    'THREADS_MULTIPLIER': int(os.getenv('THREADS_MULTIPLIER', '2')),
    'PORTS': [5001, 5002, 5003, 5004]  # Ports for backend servers
}

# Backend Servers Configuration
BACKEND_SERVERS = json.loads(os.getenv('BACKEND_SERVERS', '{"servers": []}'))['servers']

# Retry Strategy
RETRY_CONFIG = {
    'TOTAL': int(os.getenv('RETRY_TOTAL', '3')),
    'BACKOFF_FACTOR': float(os.getenv('RETRY_BACKOFF_FACTOR', '0.1')),
    'STATUS_FORCELIST': [int(x) for x in os.getenv('RETRY_STATUS_FORCELIST', '502,503,504').split(',')]
}

# Connection Pooling
POOL_CONFIG = {
    'CONNECTIONS': int(os.getenv('POOL_CONNECTIONS', '20')),
    'MAXSIZE': int(os.getenv('POOL_MAXSIZE', '50'))
}

# Stress Test Configuration
STRESS_TEST = {
    'TARGET_URL': os.getenv('STRESS_TARGET_URL', 'http://127.0.0.1:8080/dispatch'),
    'TOTAL_REQUESTS': int(os.getenv('STRESS_TOTAL_REQUESTS', '1000')),
    'CONCURRENT_THREADS': int(os.getenv('STRESS_CONCURRENT_THREADS', '100')),
    'TIMEOUT': int(os.getenv('STRESS_TIMEOUT', '10'))  # in seconds
}

# Health Check Configuration
HEALTH_CHECK = {
    'INTERVAL': int(os.getenv('HEALTH_CHECK_INTERVAL', '5')),  # in seconds
    'TIMEOUT': int(os.getenv('HEALTH_CHECK_TIMEOUT', '2'))     # in seconds
}

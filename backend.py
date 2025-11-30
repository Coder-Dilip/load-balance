from flask import Flask, jsonify
from settings import SERVER_CONFIG

def create_app(port=None):
    """Create and configure the Flask application.
    
    Args:
        port (int, optional): The port number the server will run on.
                             If None, must be provided when running the app.
    """
    app = Flask(__name__)
    
    # Set debug mode from settings
    app.config['DEBUG'] = SERVER_CONFIG['DEBUG']
    
    @app.route('/')
    def home():
        return jsonify({
            "message": f"Hello from Server on port {port}",
            "server_id": port
        })

    @app.route('/health')
    def health():
        # In a real app, you might check DB connection here too
        return jsonify({"status": "healthy"}), 200
    
    return app
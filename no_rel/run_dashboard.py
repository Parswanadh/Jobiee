import os
import sys
import webbrowser
import http.server
import socketserver
import threading
import time

PORT = 8000
DIRECTORY = os.path.dirname(os.path.abspath(__file__))

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

def start_server():
    # Allow port reuse to prevent address already in use errors
    socketserver.TCPServer.allow_reuse_address = True
    try:
        with socketserver.TCPServer(("", PORT), Handler) as httpd:
            print(f"[Dashboard Server] Serving visualizer at http://localhost:{PORT}")
            httpd.serve_forever()
    except Exception as e:
        print(f"[Dashboard Server Error] Failed to start server: {e}")

if __name__ == "__main__":
    print("[Dashboard Server] Initializing Local HTTP Visualizer Server...")
    
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()
    
    time.sleep(1.0) # Wait brief moment for socket binding
    
    url = f"http://localhost:{PORT}/workflow_dashboard.html"
    print(f"[Dashboard Server] Launching default web browser targeting: {url}")
    webbrowser.open(url)
    
    print("\nDashboard Visualizer Control Center is active and online.")
    print("Keep this terminal window open to monitor. Press Ctrl+C to terminate.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[Dashboard Server] Terminating local server. Goodbye!")
        sys.exit(0)

from http.server import BaseHTTPRequestHandler, HTTPServer


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"healthy")
        else:
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"not found")


server = HTTPServer(("127.0.0.1", 8000), HealthHandler)

print("Demo service running at http://127.0.0.1:8000")
server.serve_forever()

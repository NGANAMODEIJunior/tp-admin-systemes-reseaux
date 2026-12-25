import socket
from http.server import BaseHTTPRequestHandler, HTTPServer

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        lignes = [f"Backend conteneurise - conteneur {socket.gethostname()}",
                  f"Connexion vue par le backend : {self.client_address[0]}",
                  "--- En-tetes recus ---"]
        lignes += [f"{k}: {v}" for k, v in self.headers.items()]
        corps = "\n".join(lignes) + "\n"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(corps.encode())

HTTPServer(("0.0.0.0", 8080), Handler).serve_forever()

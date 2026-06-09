import os
import http.server
import socketserver
import urllib.request
import urllib.parse
import json

PORT = 3000
# Get the absolute path of the directory containing server.py
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PUBLIC_DIR = os.path.join(BASE_DIR, 'public')

# Change working directory to public to serve static files easily
os.chdir(PUBLIC_DIR)

class ProxyHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_GET(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path
        query = urllib.parse.parse_qs(parsed_url.query)

        # 1. API proxy route for meals
        if path == '/api/meal':
            target_url = "https://open.neis.go.kr/hub/mealServiceDietInfo"
            params = {k: v[0] for k, v in query.items() if v}
            params['Type'] = 'json'
            
            url_parts = list(urllib.parse.urlparse(target_url))
            url_parts[4] = urllib.parse.urlencode(params)
            full_url = urllib.parse.urlunparse(url_parts)
            
            self.proxy_request(full_url)
            return

        # 2. API proxy route for school basic info
        elif path == '/api/school-info':
            target_url = "https://open.neis.go.kr/hub/schoolInfo"
            params = {k: v[0] for k, v in query.items() if v}
            params['Type'] = 'json'
            
            url_parts = list(urllib.parse.urlparse(target_url))
            url_parts[4] = urllib.parse.urlencode(params)
            full_url = urllib.parse.urlunparse(url_parts)
            
            self.proxy_request(full_url)
            return

        # 3. Serve static files from PUBLIC_DIR (current working directory)
        else:
            if path == '/':
                self.path = '/index.html'
            super().do_GET()

    def proxy_request(self, target_url):
        try:
            req = urllib.request.Request(
                target_url, 
                headers={'User-Agent': 'Mozilla/5.0'}
            )
            with urllib.request.urlopen(req) as response:
                content = response.read()
                self.send_response(response.status)
                self.send_header('Access-Control-Allow-Origin', '*')
                self.send_header('Content-Type', 'application/json; charset=utf-8')
                self.end_headers()
                self.wfile.write(content)
        except Exception as e:
            self.send_response(500)
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.end_headers()
            err_msg = json.dumps({
                "RESULT": {
                    "CODE": "ERROR-500",
                    "MESSAGE": f"파이썬 프록시 서버 에러: {str(e)}"
                }
            }, ensure_ascii=False).encode('utf-8')
            self.wfile.write(err_msg)

if __name__ == '__main__':
    handler = ProxyHTTPRequestHandler
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("", PORT), handler) as httpd:
        print(f"Python Proxy Server is running on http://localhost:{PORT}")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopping server...")

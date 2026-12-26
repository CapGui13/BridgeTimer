from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import time,sys
content=Path(sys.argv[1]).read_bytes()
class H(BaseHTTPRequestHandler):
 def do_GET(self):
  if self.path.split('?')[0] not in ('/','/index.html'):
   self.send_error(404);return
  self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(content)));self.send_header('Cache-Control','no-store');self.end_headers()
  if 'slow=1' in self.path:
   i=content.index(b'<script>const') if b'<script>const' in content else content.index(b'<script>var timerInitializationPending')
   self.wfile.write(content[:i]);self.wfile.flush();time.sleep(1.0);self.wfile.write(content[i:]);self.wfile.flush()
  else:self.wfile.write(content)
ThreadingHTTPServer(('127.0.0.1',19462),H).serve_forever()

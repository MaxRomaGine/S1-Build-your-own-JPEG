from http.server import BaseHTTPRequestHandler, HTTPServer
import subprocess
import json


class FFmpegHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        if self.path == "/health":
            response = {
                "status": "ok",
                "ffmpeg": subprocess.run(
                    ["ffmpeg", "-version"],
                    capture_output=True,
                    text=True
                ).stdout.splitlines()[0]
            }

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())

        else:
            self.send_response(404)
            self.end_headers()


server = HTTPServer(("0.0.0.0", 8001), FFmpegHandler)
print("FFmpeg service running on port 8001")

server.serve_forever()

#!/usr/bin/env python3
"""Local server for encrypting and decrypting MuleSoft Secure Configuration Properties values.

Listens only on 127.0.0.1 and calls the official MuleSoft jar through subprocess.
The key and the value are never passed through a shell and are never logged.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(HERE, "static")
JAR = os.path.normpath(os.path.join(HERE, "..", "vendor", "secure-properties-tool-j17.jar"))
# The official tool is downloaded from MuleSoft's documentation, never bundled here.
JAR_URL = "https://docs.mulesoft.com/mule-runtime/latest/_attachments/secure-properties-tool-j17.jar"
JAR_SHA256 = "802bb7ead7b5a5811cb69333fb05ec6dd507c615058663553c87c84ae404437c"
MAIN_CLASS = "com.mulesoft.tools.SecurePropertiesTool"
ALGORITHMS = {"AES", "Blowfish", "DES", "DESede", "RC2", "RCA"}
MODES = {"CBC", "CFB", "ECB", "OFB"}
MAX_BODY = 64 * 1024
HOST = "127.0.0.1"
PORT = int(os.environ.get("TENAVU_TOOLS_PORT", "8765"))

# Only these static files are served; anything else is a 404.
STATIC_FILES = {
    "/static/tokens.css": ("tokens.css", "text/css; charset=utf-8"),
    "/static/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/static/favicon.svg": ("favicon.svg", "image/svg+xml"),
    "/static/fonts/SourceSans3-Regular.ttf": ("fonts/SourceSans3-Regular.ttf", "font/ttf"),
    "/static/fonts/SourceSans3-Bold.ttf": ("fonts/SourceSans3-Bold.ttf", "font/ttf"),
}


def java_bin():
    java_home = os.environ.get("JAVA_HOME")
    if java_home:
        candidate = os.path.join(java_home, "bin", "java")
        if os.path.exists(candidate):
            return candidate
    return shutil.which("java")


def run_tool(operation, algorithm, mode, key, value, random_iv):
    java = java_bin()
    if not java:
        raise RuntimeError("Java was not found. Install Java 17 or set JAVA_HOME.")
    cmd = [java, "-cp", JAR, MAIN_CLASS, "string", operation, algorithm, mode, key, value]
    if random_iv:
        cmd.append("--use-random-iv")
    # Argument list, no shell: key and value are never interpreted.
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if proc.returncode != 0:
        # The jar's own output is not echoed back, because it may contain the key or value.
        raise RuntimeError("The MuleSoft jar could not process the input. Check the key, algorithm and mode.")
    return proc.stdout.strip()


class Handler(BaseHTTPRequestHandler):
    server_version = "tenavu-tools"

    def _send(self, status, payload, content_type="application/json; charset=utf-8"):
        body = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; font-src 'self'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                return self._send(200, f.read(), "text/html; charset=utf-8")
        if self.path in STATIC_FILES:
            rel, content_type = STATIC_FILES[self.path]
            with open(os.path.join(STATIC_DIR, rel), "rb") as f:
                return self._send(200, f.read(), content_type)
        self._send(404, {"error": "Not found."})

    def do_POST(self):
        if self.path != "/api/run":
            return self._send(404, {"error": "Not found."})
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self._send(400, {"error": "Invalid request."})
        if length <= 0 or length > MAX_BODY:
            return self._send(400, {"error": "Invalid request size."})
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return self._send(400, {"error": "Invalid JSON."})
        if not isinstance(data, dict):
            return self._send(400, {"error": "Invalid JSON."})

        operation = data.get("operation")
        algorithm = data.get("algorithm", "AES")
        mode = data.get("mode", "CBC")
        key = data.get("key", "")
        value = data.get("value", "")
        random_iv = bool(data.get("randomIv", False))

        if operation not in ("encrypt", "decrypt"):
            return self._send(400, {"error": "Operation must be encrypt or decrypt."})
        if algorithm not in ALGORITHMS or mode not in MODES:
            return self._send(400, {"error": "Unsupported algorithm or mode."})
        if not isinstance(key, str) or not key or not isinstance(value, str) or not value:
            return self._send(400, {"error": "Key and value are required."})
        if "#" in key or "#" in value:
            return self._send(400, {"error": "The MuleSoft jar does not accept the # character."})

        if operation == "decrypt" and value.startswith("![") and value.endswith("]"):
            value = value[2:-1]

        try:
            result = run_tool(operation, algorithm, mode, key, value, random_iv)
        except subprocess.TimeoutExpired:
            return self._send(500, {"error": "The jar timed out."})
        except RuntimeError as exc:
            return self._send(500, {"error": str(exc)})

        if operation == "encrypt":
            result = "![" + result + "]"
        return self._send(200, {"result": result})

    def log_message(self, fmt, *args):
        # Request bodies are never logged, so keys and values cannot leak into logs.
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_jar(dest=JAR):
    """Download the official jar to dest and verify its SHA-256 before keeping it."""
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + ".part"
    with urllib.request.urlopen(JAR_URL, timeout=60) as response, open(tmp, "wb") as out:
        shutil.copyfileobj(response, out)
    if sha256_of(tmp) != JAR_SHA256:
        os.remove(tmp)
        raise RuntimeError("Checksum mismatch: the downloaded file is not the expected MuleSoft jar. Nothing was kept.")
    os.replace(tmp, dest)


def ensure_jar():
    """Make sure the official jar is present, asking before any download."""
    if os.path.exists(JAR) and sha256_of(JAR) == JAR_SHA256:
        return
    if os.path.exists(JAR):
        sys.exit("The jar at %s does not match the expected SHA-256. Delete it and run again." % JAR)
    print("The MuleSoft Secure Properties Tool is not installed yet.")
    print("Source: %s" % JAR_URL)
    print("It is downloaded from MuleSoft's documentation to: %s" % JAR)
    if not sys.stdin.isatty():
        sys.exit("Run server.py in a terminal to confirm the download, or download the file yourself to the path above.")
    answer = input("Download it now? [y/N] ").strip().lower()
    if answer not in ("y", "yes"):
        sys.exit("Download declined. The server did not start.")
    print("Downloading...")
    try:
        download_jar()
    except (OSError, RuntimeError) as exc:
        sys.exit("Download failed: %s" % exc)
    print("Downloaded and verified (SHA-256 OK).")


def main():
    ensure_jar()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print("tenavu-tools running at http://%s:%d (Ctrl+C to stop)" % (HOST, PORT))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()

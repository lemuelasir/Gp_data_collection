import urllib.request
import json

ports = [9222, 9223, 9333, 9444, 19222]

for port in ports:
    url = f"http://localhost:{port}/json"
    try:
        print(f"Checking port {port}...")
        with urllib.request.urlopen(url, timeout=2) as response:
            data = json.loads(response.read().decode())
            print(f"Successfully connected to port {port}!")
            print(json.dumps(data, indent=2))
    except Exception as e:
        print(f"Failed to connect to port {port}: {e}")

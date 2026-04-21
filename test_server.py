import json
import subprocess
import time

def send_request(process, request):
    process.stdin.write(json.dumps(request) + "\n")
    process.stdin.flush()
    return process.stdout.readline()

def main():
    print("Starting server test...")
    process = subprocess.Popen(
        ["python3", "src/server.py"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        cwd="."
    )

    try:
        # 1. Initialize
        print("Sending initialize...")
        init_resp = send_request(process, {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {}
        })
        print(f"Init response: {init_resp}")

        # 2. List tools
        print("\nListing tools...")
        list_resp = send_request(process, {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/list",
            "params": {}
        })
        print(f"List response: {list_resp}")

        # 3. Store a preference
        print("\nStoring preference...")
        store_resp = send_request(process, {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "store_preference",
                "arguments": {
                    "category": "style",
                    "key": "tests",
                    "value": "Always add e2e tests using Playwright"
                }
            }
        })
        print(f"Store response: {store_resp}")

        # 4. Get preferences
        print("\nGetting preferences...")
        get_resp = send_request(process, {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {
                "name": "get_preferences",
                "arguments": {
                    "category": "style"
                }
            }
        })
        print(f"Get response: {get_resp}")

        # 5. Search preferences
        print("\nSearching preferences...")
        search_resp = send_request(process, {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {
                "name": "search_preferences",
                "arguments": {
                    "query": "Playwright"
                }
            }
        })
        print(f"Search response: {search_resp}")

    finally:
        process.terminate()
        print("\nTest finished.")

if __name__ == "__main__":
    main()

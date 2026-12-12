import requests
import json

url = "http://127.0.0.1:8000/chat/stream"

data = {
    "messages": [
        {
            "role": "user",
            "content": "Explain artificial intelligence in simple words with an example."
        }
    ]
}

response = requests.post(url, json=data, stream=True)
response.raise_for_status()

print("AI: ", end="", flush=True)

for line in response.iter_lines(decode_unicode=True):

    if not line:
        continue

    if line.startswith("data: "):
        event_data = json.loads(line[6:])

        if "content" in event_data:
            print(event_data["content"], end="", flush=True)

        elif event_data.get("done"):
            break

        elif "error" in event_data:
            print("\nError:", event_data["error"])
            break

print("\n")
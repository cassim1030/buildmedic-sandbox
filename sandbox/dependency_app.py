import json

def load_payload(text: str) -> dict:
    return json.loads(text)

if __name__ == '__main__':
    print(load_payload('{"status": "ok"}')['status'])

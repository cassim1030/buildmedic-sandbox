"""Offline dependency-failure sandbox. The broken version imports jsonn; fix is import json."""
import jsonn

def load_payload(text: str) -> dict:
    return jsonn.loads(text)

if __name__ == '__main__':
    print(load_payload('{"status": "ok"}')['status'])

import json
import random
import time
import urllib.error
import urllib.request

BASE = "http://localhost:8000"


def chamar(metodo, caminho, corpo=None):
    dados = json.dumps(corpo).encode() if corpo else None
    req = urllib.request.Request(
        BASE + caminho, data=dados, method=metodo,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status
    except urllib.error.HTTPError as erro:
        return erro.code


if __name__ == "__main__":
    print("Gerando trafego (Ctrl+C para parar)...")
    n = 0
    while True:
        chamar("GET", "/")
        chamar("GET", "/books")
        chamar("GET", f"/books/{random.randint(1, 5)}")
        if n % 5 == 0:
            chamar("GET", "/books/99999")  # 404 proposital
        if n % 7 == 0:
            chamar("POST", "/loans", {"book_id": 99999, "borrower_name": "x",
                                      "due_date": "2030-01-01T00:00:00"})  # 400 proposital
        n += 1
        time.sleep(0.2)
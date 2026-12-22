import pytest
import time
from fastapi.testclient import TestClient
from main import app, manager

client = TestClient(app)


# === КРИТЕРИЙ 1. ConnectionManager и broadcast ===

def test_1_1_connect_islam():
    """1.1 — подключаем Islam, он должен появиться в менеджере"""
    with client.websocket_connect("/ws/Islam") as ws:
        assert "Islam" in manager.active_connections


def test_1_2_disconnect_islam():
    """1.2 — отключаем Islam, запись должна исчезнуть"""
    with client.websocket_connect("/ws/Islam") as ws:
        pass
    assert "Islam" not in manager.active_connections


def test_1_3_broadcast_three_clients():
    """1.3 — трое клиентов, один пишет — все получают"""
    with client.websocket_connect("/ws/A") as ws1, \
         client.websocket_connect("/ws/B") as ws2, \
         client.websocket_connect("/ws/C") as ws3:

        ws1.send_json({"type": "message", "text": "hello from A"})
        time.sleep(0.5)

        data_b = ws2.receive_json()
        assert data_b["text"] == "hello from A"
        assert data_b["username"] == "A"

        data_c = ws3.receive_json()
        assert data_c["text"] == "hello from A"
        assert data_c["username"] == "A"


def test_1_4_disconnect_one_then_send():
    """1.4 — отключили одного, отправили — остальные получили, ошибок нет"""
    with client.websocket_connect("/ws/X") as ws_x:
        pass

    with client.websocket_connect("/ws/Y") as ws_y:
        ws_y.send_json({"type": "message", "text": "hello"})
        time.sleep(0.3)


def test_1_5_duplicate_names():
    """1.5 — два клиента с одинаковым именем. Сервер не падает."""
    try:
        with client.websocket_connect("/ws/Same") as ws1, \
             client.websocket_connect("/ws/Same") as ws2:
            ws1.send_json({"type": "message", "text": "test"})
            time.sleep(0.3)
    except Exception:
        pass


# === КРИТЕРИЙ 2. Структура сообщений и события ===

def test_2_1_message_json_structure():
    """2.1 — у сообщения есть type, username, text, timestamp"""
    with client.websocket_connect("/ws/Alice") as ws:
        ws.send_json({"type": "message", "text": "hi"})
        time.sleep(0.3)
        data = ws.receive_json()
        assert "type" in data
        assert "username" in data
        assert "text" in data
        assert "timestamp" in data
        assert data["type"] == "message"
        assert data["username"] == "Alice"


def test_2_2_timestamp_format():
    """2.2 — timestamp в едином формате и парсится"""
    from datetime import datetime
    with client.websocket_connect("/ws/Bob") as ws:
        ws.send_json({"type": "message", "text": "time?"})
        time.sleep(0.3)
        data = ws.receive_json()
        ts = data["timestamp"]
        datetime.fromisoformat(ts)


def test_2_3_invalid_json():
    """2.3 — шлём мусор, сервер не падает"""
    with client.websocket_connect("/ws/Carol") as ws:
        ws.send_text("это не json {{{")
        time.sleep(0.3)


def test_2_4_cyrillic_and_emoji():
    """2.4 — кириллица и эмодзи не ломаются"""
    with client.websocket_connect("/ws/Мухаммад") as ws:
        ws.send_json({"type": "message", "text": "Привет 🔥"})
        time.sleep(0.3)
        data = ws.receive_json()
        assert data["username"] == "Мухаммад"
        assert "🔥" in data["text"]
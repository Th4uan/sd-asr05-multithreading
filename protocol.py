"""Protocolo de uma requisição JSON por conexão TCP."""

import json
import math
import operator

MAX_FRAME = 65_536
OPERATIONS = {
    "add": operator.add,
    "subtract": operator.sub,
    "multiply": operator.mul,
    "divide": operator.truediv,
}


def read_frame(stream):
    frame = stream.readline(MAX_FRAME + 1)
    if len(frame) > MAX_FRAME or not frame.endswith(b"\n"):
        raise ValueError("quadro ausente, incompleto ou maior que o limite")
    return json.loads(frame.decode("utf-8"))


def encode_frame(value):
    frame = json.dumps(value, allow_nan=False, ensure_ascii=False).encode("utf-8") + b"\n"
    if len(frame) > MAX_FRAME:
        raise ValueError("quadro maior que o limite")
    return frame


def calculate(item):
    try:
        if not isinstance(item, dict):
            raise ValueError("operação deve ser um objeto")
        name = item.get("op")
        if not isinstance(name, str) or name not in OPERATIONS:
            raise ValueError("operação desconhecida")
        left, right = item.get("a"), item.get("b")
        if type(left) not in (int, float) or type(right) not in (int, float):
            raise ValueError("a e b precisam ser números")
        if not math.isfinite(left) or not math.isfinite(right):
            raise ValueError("a e b precisam ser finitos")
        result = OPERATIONS[name](left, right)
        if not math.isfinite(result):
            raise ValueError("resultado fora do intervalo")
        return {"ok": True, "result": result}
    except ZeroDivisionError:
        return {"ok": False, "error": "divisão por zero"}
    except (ValueError, OverflowError) as exc:
        return {"ok": False, "error": str(exc)}


def dispatch(request):
    if not isinstance(request, dict):
        raise ValueError("requisição deve ser um objeto")
    operations = request.get("operations")
    if not isinstance(operations, list) or not 1 <= len(operations) <= 100:
        raise ValueError("envie de 1 a 100 operações em operations")
    return {"results": [calculate(item) for item in operations]}

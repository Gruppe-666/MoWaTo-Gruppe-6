from flask import Flask, request

app = Flask(__name__)

@app.route('/status',methods=['GET'])
def status():
    daten = {
        "status": "OK",
        "message": "Server is running"
    }
    return daten, 200

def pruefe_messwerte(daten):
    """Prüft die empfangenen Messwerte auf Gültigkeit."""
    if not isinstance(daten, dict):
        return False
    for feld in ["reechner, "cpu]:
        if feld not in daten:
            return False
    return None


@app.route('/messwerte', methods=['POST'])
def messwerte():
    request_data = request.get_json()
    return {"message": "Messwerte empfangen", "data": request_data}, 201

@app.route('/messwerte', methods=['GET'])
def get_messwerte():
    # Placeholder for handling messwerte GET requests
    pass

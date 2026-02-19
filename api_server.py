"""
api_server.py — Flask API for the HMM AI Trader dashboard.
"""

import traceback
from flask import Flask, jsonify, request
from flask_cors import CORS
from backtester import run_analysis

app = Flask(__name__)
CORS(app, origins=["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:5173", "http://127.0.0.1:5173"])

# Cache last analysis
_cache = {}


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "hmm-ai-trader"})


@app.route("/api/analyze", methods=["POST"])
def analyze():
    try:
        body = request.get_json(silent=True) or {}
        ticker = body.get("ticker", "BTC-USD")
        days = min(int(body.get("days", 730)), 730)
        interval = body.get("interval", "1h")
        leverage = float(body.get("leverage", 2.5))
        min_confirmations = int(body.get("min_confirmations", 7))
        cooldown_hours = int(body.get("cooldown_hours", 48))
        aggressive = bool(body.get("aggressive", False))

        results = run_analysis(
            ticker=ticker,
            days=days,
            interval=interval,
            leverage=leverage,
            min_confirmations=min_confirmations,
            cooldown_hours=cooldown_hours,
            aggressive=aggressive,
        )

        _cache["last"] = results
        return jsonify({"success": True, "data": results})

    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/status", methods=["GET"])
def status():
    if "last" in _cache:
        return jsonify({
            "success": True,
            "data": {
                "current_signal": _cache["last"]["current_signal"],
                "metrics": _cache["last"]["metrics"],
            },
        })
    return jsonify({"success": False, "error": "No analysis run yet. POST /api/analyze first."}), 404


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)

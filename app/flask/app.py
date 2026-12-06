import os
import time
from flask import Flask, jsonify
import redis

app = Flask(__name__)

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))

r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, socket_connect_timeout=2)


@app.route("/")
def index():
    try:
        visits = r.incr("visits")
        return jsonify({
            "status": "ok",
            "service": "flask-backend",
            "visits": visits
        }), 200
    except redis.RedisError as e:
        app.logger.error(f"Redis connection failed: {e}")
        return jsonify({
            "status": "error",
            "message": "Database (Redis) unavailable"
        }), 503


@app.route("/health")
def health():
    try:
        r.ping()
        return jsonify({"status": "healthy", "redis": "connected"}), 200
    except redis.RedisError as e:
        app.logger.error(f"Healthcheck failed - Redis down: {e}")
        return jsonify({"status": "unhealthy", "redis": "disconnected"}), 503


@app.route("/stress")
def stress():
    """روت کمکی برای تست بار CPU در فاز ۳"""
    end = time.time() + 0.05
    while time.time() < end:
        _ = 12345 * 67890
    return jsonify({"status": "stressed"}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
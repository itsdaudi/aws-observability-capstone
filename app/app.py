import os, time, logging, sys, threading
from flask import Flask, request
import pymysql
from aws_xray_sdk.core import xray_recorder, patch_all
from aws_xray_sdk.ext.flask.middleware import XRayMiddleware

logging.basicConfig(stream=sys.stdout, level=logging.INFO)
xray_recorder.configure(service="capstone-app",
    daemon_address=os.getenv("AWS_XRAY_DAEMON_ADDRESS", "127.0.0.1:2000"))
patch_all()

app = Flask(__name__)
XRayMiddleware(app, xray_recorder)

def db():
    return pymysql.connect(host=os.environ["DB_HOST"], user=os.environ["DB_USER"],
        password=os.environ["DB_PASS"], database=os.environ.get("DB_NAME", "appdb"),
        connect_timeout=5)

@app.route("/health")
def health(): return "ok", 200

@app.route("/")
def index():
    logging.info("INFO home page served")
    return "Capstone app tier OK", 200

@app.route("/slow")
def slow():
    time.sleep(3)
    return "slow response", 200

@app.route("/error")
def error():
    logging.error("ERROR simulated application failure")
    return "boom", 500

@app.route("/db")
def dbq():
    try:
        c = db().cursor()
        c.execute("SELECT SLEEP(2)")
        return "db ok", 200
    except Exception as e:
        logging.error("ERROR database failure: %s", e)
        return "db error", 500

@app.route("/cpu")
def cpu():
    secs = int(request.args.get("s", 120))
    def burn():
        end = time.time() + secs
        while time.time() < end: pass
    threading.Thread(target=burn, daemon=True).start()
    return f"burning CPU for {secs}s", 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, threaded=True)

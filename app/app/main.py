
import os
import socket
import time

from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse

APP_NAME = "KubeScale Demo App"
APP_VERSION = os.getenv("APP_VERSION", "v1.0.0")
POD_NAME = (
    os.getenv("POD_NAME")
    or os.getenv("HOSTNAME")
    or socket.gethostname()
)

app = FastAPI(
    title=APP_NAME,
    description="A demo application for Kubernetes scaling and rolling updates.",
    version=APP_VERSION,
)


@app.get("/", response_class=HTMLResponse)
def homepage():
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>{APP_NAME}</title>
        <style>
            body {{
                font-family: system-ui, sans-serif;
                max-width: 760px;
                margin: 60px auto;
                padding: 0 24px;
                background: #f4f7fb;
                color: #172033;
            }}
            main {{
                background: white;
                padding: 32px;
                border-radius: 16px;
                box-shadow: 0 8px 30px #17203312;
            }}
            .version {{
                display: inline-block;
                background: #dbeafe;
                color: #1d4ed8;
                padding: 6px 12px;
                border-radius: 20px;
                font-weight: 600;
            }}
            code {{ overflow-wrap: anywhere; }}
        </style>
    </head>
    <body>
        <main>
            <h1>{APP_NAME}</h1>
            <p>A live demonstration of Docker and Kubernetes.</p>
            <p class="version">Version: {APP_VERSION}</p>
            <h2>Serving instance</h2>
            <p>Pod / hostname: <code>{POD_NAME}</code></p>
            <h2>Try the endpoints</h2>
            <ul>
                <li><a href="/health">Health check</a></li>
                <li><a href="/info">Instance information</a></li>
                <li><a href="/docs">Interactive API documentation</a></li>
                <li><a href="/work?iterations=500000">CPU workload test</a></li>
            </ul>
        </main>
    </body>
    </html>
    """


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/info")
def info():
    return {
        "application": APP_NAME,
        "version": APP_VERSION,
        "pod_name": POD_NAME,
        "hostname": socket.gethostname(),
    }


@app.get("/work")
def work(
    iterations: int = Query(default=500_000, ge=1_000, le=2_000_000)
):
    start = time.perf_counter()

    result = 0
    for i in range(iterations):
        result += (i * i) % 97

    elapsed = time.perf_counter() - start

    return {
        "application": APP_NAME,
        "version": APP_VERSION,
        "pod_name": POD_NAME,
        "iterations": iterations,
        "result": result,
        "duration_ms": round(elapsed * 1000, 2),
    }

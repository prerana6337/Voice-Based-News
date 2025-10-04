from flask import Flask, jsonify, request, render_template
from flask_cors import CORS
import requests
from config import NEWS_API_KEY, NEWS_CATEGORIES, DEFAULT_CATEGORY, DEFAULT_COUNTRY, MAX_HEADLINES
from flask import Response
import time
import hashlib

app = Flask(__name__, static_folder="static", template_folder="templates")
CORS(app)


def get_news_headlines(category='general', country=DEFAULT_COUNTRY):
    try:
        if category not in NEWS_CATEGORIES.values():
            category = DEFAULT_CATEGORY
        api_url = f'https://newsapi.org/v2/top-headlines?country={country}&category={category}&apiKey={NEWS_API_KEY}'
        response = requests.get(api_url)
        if response.status_code != 200:
            return {"error": f"API Error: {response.status_code}"}, response.status_code
        data = response.json()
        if data.get('status') != 'ok':
            return {"error": f"API Error: {data.get('status')}"}, 502
        headlines = []
        for article in data.get('articles', [])[:MAX_HEADLINES]:
            headline = article.get('title', 'No title available')
            source = article.get('source', {}).get('name', '')
            if source:
                headline += f" (from {source})"
            headlines.append(headline)
        return {"category": category, "country": country, "count": len(headlines), "headlines": headlines}, 200
    except Exception as e:
        return {"error": f"Unexpected error: {str(e)}"}, 500


@app.get("/")
def index():
    return render_template("index.html", categories=list(NEWS_CATEGORIES.values()), default_category=DEFAULT_CATEGORY)


@app.get("/api/headlines")
def api_headlines():
    category = request.args.get("category", DEFAULT_CATEGORY)
    country = request.args.get("country", DEFAULT_COUNTRY)
    payload, status = get_news_headlines(category, country)
    return jsonify(payload), status


@app.get("/api/stream")
def api_stream():
    """
    Server-Sent Events stream of headlines. Polls NewsAPI every `interval` seconds,
    sends only new headlines since last poll.
    Query params: category, country, interval (seconds, default 60)
    """
    category = request.args.get("category", DEFAULT_CATEGORY)
    country = request.args.get("country", DEFAULT_COUNTRY)
    try:
        interval = int(request.args.get("interval", "60"))
        interval = max(10, min(interval, 600))  # clamp between 10s and 10m
    except ValueError:
        interval = 60

    def event_stream():
        seen = set()
        # initial fetch
        payload, status = get_news_headlines(category, country)
        if status == 200:
            for h in payload.get("headlines", []):
                hid = hashlib.sha1(h.encode("utf-8")).hexdigest()
                seen.add(hid)
            # send the initial batch
            import json as _json
            yield f"event: init\n" \
                  f"data: {_json.dumps(payload)}\n\n"
        else:
            import json as _json
            yield f"event: error\n" \
                  f"data: {_json.dumps({"error": payload.get('error', 'Unknown error')})}\n\n"
        # loop polling
        while True:
            time.sleep(interval)
            payload, status = get_news_headlines(category, country)
            if status != 200:
                import json as _json
                yield f"event: error\n" \
                      f"data: {_json.dumps({"error": payload.get('error', 'Fetch failed')})}\n\n"
                continue
            new_items = []
            for h in payload.get("headlines", []):
                hid = hashlib.sha1(h.encode("utf-8")).hexdigest()
                if hid not in seen:
                    seen.add(hid)
                    new_items.append(h)
            if new_items:
                import json as _json
                data = {"category": category, "country": country, "headlines": new_items, "count": len(new_items)}
                yield f"event: update\n" \
                      f"data: {_json.dumps(data)}\n\n"

    headers = {
        "Content-Type": "text/event-stream",
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
        "Access-Control-Allow-Origin": "*",
    }
    return Response(event_stream(), headers=headers)


if __name__ == "__main__":
    # Run dev server
    app.run(host="127.0.0.1", port=5000, debug=True)

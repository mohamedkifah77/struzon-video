from flask import Flask, request, Response, abort, make_response
import requests
import m3u8
from urllib.parse import urljoin, urlencode
from cachetools import TTLCache
import threading
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# رابط البروكسي بعد الرفع على Render
PROXY_BASE_URL = "https://struzon-video.onrender.com/proxy"

playlist_cache = TTLCache(maxsize=1000, ttl=300)
segment_cache = TTLCache(maxsize=10000, ttl=300)
cache_lock = threading.Lock()

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36"
}

def is_m3u8(url):
    return url.endswith('.m3u8')

def get_filename(url):
    return url.split('/')[-1] or 'file'

@app.route('/proxy')
def proxy():
    target_url = request.args.get('url')
    if not target_url:
        abort(400, description="Missing 'url' parameter.")

    filename = get_filename(target_url)

    if is_m3u8(target_url):
        with cache_lock:
            cached_playlist = playlist_cache.get(target_url)
        if cached_playlist:
            resp = make_response(cached_playlist)
            resp.headers['Content-Type'] = 'application/vnd.apple.mpegurl'
            return resp

        try:
            response = requests.get(target_url, headers=HEADERS, timeout=10)
            response.raise_for_status()
        except requests.RequestException as e:
            abort(502, description=f"Error fetching the URL: {e}")

        try:
            playlist = m3u8.loads(response.text)
        except Exception as e:
            abort(500, description=f"Error parsing M3U8 file: {e}")

        base_url = response.url
        for segment in playlist.segments:
            absolute_uri = urljoin(base_url, segment.uri)
            proxied_uri = f"{PROXY_BASE_URL}?{urlencode({'url': absolute_uri})}"
            segment.uri = proxied_uri

        if playlist.is_variant:
            for playlist_variant in playlist.playlists:
                absolute_uri = urljoin(base_url, playlist_variant.uri)
                proxied_uri = f"{PROXY_BASE_URL}?{urlencode({'url': absolute_uri})}"
                playlist_variant.uri = proxied_uri

        modified_playlist = playlist.dumps()

        with cache_lock:
            playlist_cache[target_url] = modified_playlist

        resp = make_response(modified_playlist)
        resp.headers['Content-Type'] = 'application/vnd.apple.mpegurl'
        return resp

    else:
        with cache_lock:
            cached_segment = segment_cache.get(target_url)
        if cached_segment:
            return Response(cached_segment, mimetype='video/MP2T')

        try:
            response = requests.get(target_url, headers=HEADERS, timeout=10)
            response.raise_for_status()
        except requests.RequestException as e:
            abort(502, description=f"Error fetching the URL: {e}")

        content_type = response.headers.get('Content-Type', '')
        mime_type = 'video/MP2T' if target_url.endswith('.ts') else (content_type or 'application/octet-stream')

        content = response.content
        with cache_lock:
            segment_cache[target_url] = content

        return Response(content, mimetype=mime_type)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10000)

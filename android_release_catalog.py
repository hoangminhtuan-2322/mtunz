"""Public Android release catalog: only stable, uploaded APKs from the mtunz repository."""
import json
import logging
import re
import threading
from pathlib import Path
import time
from urllib.request import Request, urlopen

REPO = 'hoangminhtuan-2322/mtunz'
API = f'https://api.github.com/repos/{REPO}/releases?per_page=100'
BASE = f'https://github.com/{REPO}/releases/download/'
TAG = re.compile(r'android-v(\d+\.\d+\.\d+)-code([1-9]\d{0,9})\Z')
LOG = logging.getLogger(__name__)
_lock = threading.Lock()
_cached = None
_expires = 0.0
_refreshing = False

def select_release(rows):
    candidates = []
    for row in rows:
        if not isinstance(row, dict) or row.get('draft') or row.get('prerelease'):
            continue
        tag = row.get('tag_name', '')
        match = TAG.fullmatch(tag) if isinstance(tag, str) else None
        if not match or not row.get('published_at'):
            continue
        version, code_text = match.groups()
        code = int(code_text)
        if code > 2100000000:
            continue
        name = f'mtunz-android-v{version}-code{code}.apk'
        url = BASE + tag + '/' + name
        for asset in row.get('assets', []) or []:
            if not isinstance(asset, dict):
                continue
            if asset.get('name') != name or asset.get('browser_download_url') != url:
                continue
            size = asset.get('size', 0)
            if asset.get('state') != 'uploaded' or not isinstance(size, int) or size <= 0:
                continue
            digest = asset.get('digest') or ''
            candidates.append({'available': True, 'platform': 'android',
                'package': 'com.mtunz.web', 'version': version, 'version_code': code,
                'size_bytes': size, 'published_at': row['published_at'], 'download_url': url,
                'sha256': digest[7:] if re.fullmatch(r'sha256:[a-f0-9]{64}', digest) else None})
    return max(candidates, key=lambda item: item['version_code'], default={
        'available': False, 'platform': 'android', 'package': 'com.mtunz.web'})

def verified_release_floor():
    # Checked-in metadata from the actual published, signed APK; no secrets.
    try:
        return json.loads((Path(__file__).resolve().parent / 'static/android-release-floor.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {'available': False, 'version_code': 0, 'platform': 'android', 'package': 'com.mtunz.web'}

def _refresh_catalog(known):
    global _cached, _expires, _refreshing
    result = {**known, 'stale': True}
    ttl = 30
    try:
        request = Request(API, headers={'Accept': 'application/vnd.github+json',
            'User-Agent': 'mtunz-release-catalog', 'X-GitHub-Api-Version': '2022-11-28'})
        with urlopen(request, timeout=5) as response:
            rows = json.loads(response.read(2 * 1024 * 1024))
        if not isinstance(rows, list):
            raise ValueError('Invalid release catalog')
        live = select_release(rows)
        result.pop('unavailable_reason', None)
        if live['available'] and live['version_code'] >= known.get('version_code', 0):
            if live['version_code'] == known.get('version_code') and not live['sha256']:
                live['sha256'] = known.get('sha256')
            result = live
        ttl = 120
    except (OSError, ValueError, TypeError, AttributeError) as error:
        result['unavailable_reason'] = 'catalog_unreachable'
        LOG.info('Android catalog refresh failed: %s', getattr(error, 'code', type(error).__name__))
    finally:
        with _lock:
            _cached = result
            _expires = time.monotonic() + ttl
            _refreshing = False


def latest_android_release():
    global _cached, _expires, _refreshing
    with _lock:
        if _cached is None:
            _cached = {**verified_release_floor(), 'stale': True}
        result = dict(_cached)
        if _refreshing or time.monotonic() < _expires:
            return result
        _refreshing = True
    # Serve the signed, verified metadata even while the upstream catalog is slow.
    try:
        threading.Thread(target=_refresh_catalog, args=(result,), daemon=True).start()
    except RuntimeError:
        with _lock:
            _expires = time.monotonic() + 30
            _refreshing = False
    return result

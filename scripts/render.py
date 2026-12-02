#!/usr/bin/env python3
"""Render index.html frame by frame with headless Chrome and encode with ffmpeg.

Standard library only. The page exposes window.seek(t) (returns a promise once the
frame is painted) and window.__ready; every frame is a pure function of t, so the
output is deterministic.

  python3 render.py                          # full video -> out/promo.mp4 (1080p60)
  python3 render.py --fps 30 --scale 0.5     # quick 540p preview
  python3 render.py --stills 3,12,25,50      # PNG stills -> out/stills/
  python3 render.py --start 19 --end 38      # render only a segment
"""
import argparse, base64, json, os, shutil, socket, struct, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent


class CDP:
    """Minimal Chrome DevTools Protocol client over a hand-rolled websocket."""

    def __init__(self, url):
        assert url.startswith('ws://')
        hostport, path = url[5:].split('/', 1)
        host, port = hostport.split(':')
        self.s = socket.create_connection((host, int(port)))
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall((f'GET /{path} HTTP/1.1\r\nHost: {hostport}\r\nUpgrade: websocket\r\n'
                        f'Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n').encode())
        resp = b''
        while b'\r\n\r\n' not in resp:
            resp += self.s.recv(4096)
        head, rest = resp.split(b'\r\n\r\n', 1)
        if b' 101 ' not in head.split(b'\r\n')[0]:
            raise RuntimeError(head.decode(errors='replace'))
        self.buf = bytearray(rest)
        self.n = 0

    def _send(self, obj):
        data = json.dumps(obj).encode()
        hdr = bytearray([0x81])
        n = len(data)
        if n < 126:
            hdr.append(0x80 | n)
        elif n < 65536:
            hdr.append(0x80 | 126); hdr += struct.pack('>H', n)
        else:
            hdr.append(0x80 | 127); hdr += struct.pack('>Q', n)
        mask = os.urandom(4)
        body = bytes(b ^ mask[i & 3] for i, b in enumerate(data))
        self.s.sendall(bytes(hdr) + mask + body)

    def _read(self, n):
        while len(self.buf) < n:
            chunk = self.s.recv(1 << 20)
            if not chunk:
                raise EOFError('devtools socket closed')
            self.buf += chunk
        out = bytes(self.buf[:n]); del self.buf[:n]
        return out

    def _recv(self):
        msg = bytearray()
        while True:
            b0, b1 = self._read(2)
            op, n = b0 & 0x0F, b1 & 0x7F
            if n == 126:
                n = struct.unpack('>H', self._read(2))[0]
            elif n == 127:
                n = struct.unpack('>Q', self._read(8))[0]
            payload = self._read(n)
            if op == 8:
                raise EOFError('devtools closed the connection')
            if op in (9, 10):
                continue
            msg += payload
            if b0 & 0x80:
                return json.loads(msg)

    def call(self, method, **params):
        self.n += 1
        i = self.n
        self._send({'id': i, 'method': method, 'params': params})
        while True:
            m = self._recv()
            if m.get('id') == i:
                if 'error' in m:
                    raise RuntimeError(f'{method}: {m["error"]}')
                return m.get('result', {})

    def eval(self, expr, await_promise=False):
        r = self.call('Runtime.evaluate', expression=expr, awaitPromise=await_promise, returnByValue=True)
        if 'exceptionDetails' in r:
            raise RuntimeError(json.dumps(r['exceptionDetails'])[:800])
        return r.get('result', {}).get('value')


def find_chrome():
    for c in ('google-chrome', 'chromium', 'chromium-browser'):
        p = shutil.which(c)
        if p:
            return p
    sys.exit('no Chrome/Chromium found')


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fps', type=int, default=60)
    ap.add_argument('--scale', type=float, default=1.0, help='output scale (0.5 = 960x540)')
    ap.add_argument('--start', type=float, default=0.0)
    ap.add_argument('--end', type=float, default=None, help='default: the page\'s DUR')
    ap.add_argument('--crf', type=int, default=16)
    ap.add_argument('--out', default=str(HERE / 'out' / 'promo.mp4'))
    ap.add_argument('--stills', default='', help='comma-separated times; writes PNGs instead of a video')
    a = ap.parse_args()

    port = free_port()
    profile = tempfile.mkdtemp(prefix='promo-chrome-')
    chrome = subprocess.Popen([find_chrome(), '--headless=new', f'--remote-debugging-port={port}',
                               f'--user-data-dir={profile}', '--hide-scrollbars', '--mute-audio',
                               '--no-first-run', '--no-default-browser-check', '--allow-file-access-from-files',
                               '--force-color-profile=srgb', '--window-size=1920,1080', 'about:blank'],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ff = None
    try:
        for _ in range(100):
            try:
                tabs = json.load(urllib.request.urlopen(f'http://127.0.0.1:{port}/json/list', timeout=1))
                page = next(t for t in tabs if t.get('type') == 'page')
                break
            except Exception:
                time.sleep(0.1)
        else:
            sys.exit('Chrome did not start')
        cdp = CDP(page['webSocketDebuggerUrl'])
        cdp.call('Emulation.setDeviceMetricsOverride', width=1920, height=1080, deviceScaleFactor=a.scale, mobile=False)
        cdp.call('Page.enable')
        cdp.call('Page.navigate', url=(HERE / 'index.html').as_uri() + '?render=1')
        for _ in range(300):
            try:
                if cdp.eval('window.__ready === true'):
                    break
            except RuntimeError:
                pass
            time.sleep(0.1)
        else:
            sys.exit('page never became ready')

        if a.end is None:
            a.end = cdp.eval('DUR')

        def shot(t):
            cdp.eval(f'window.seek({t:.6f})', await_promise=True)
            return base64.b64decode(cdp.call('Page.captureScreenshot', format='png')['data'])

        if a.stills:
            d = HERE / 'out' / 'stills'; d.mkdir(parents=True, exist_ok=True)
            for s in a.stills.split(','):
                t = float(s)
                (d / f't{t:05.2f}.png').write_bytes(shot(t))
                print('still', t, flush=True)
            return

        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', str(a.fps), '-c:v', 'png', '-i', '-',
                               '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo', '-shortest',
                               '-c:v', 'libx264', '-preset', 'slow', '-crf', str(a.crf), '-pix_fmt', 'yuv420p',
                               '-profile:v', 'high', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
                               '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', a.out], stdin=subprocess.PIPE)
        n0, n1 = round(a.start * a.fps), round(a.end * a.fps)
        t_start = time.time()
        for i in range(n0, n1):
            ff.stdin.write(shot(i / a.fps))
            if (i - n0) % (a.fps * 2) == 0:
                done = i - n0 + 1
                el = time.time() - t_start
                print(f'frame {done}/{n1 - n0}  t={i / a.fps:5.2f}s  {done / el:4.1f} fps  eta {(n1 - n0 - done) / max(done / el, 1e-6):5.0f}s', flush=True)
        ff.stdin.close()
        if ff.wait() != 0:
            sys.exit('ffmpeg failed')
        ff = None
        print('wrote', a.out)
    finally:
        if ff:
            ff.kill()
        chrome.terminate()
        try:
            chrome.wait(5)
        except subprocess.TimeoutExpired:
            chrome.kill()
        shutil.rmtree(profile, ignore_errors=True)


if __name__ == '__main__':
    main()

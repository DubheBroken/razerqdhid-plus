"""Windows desktop host. Only static assets are served over loopback."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import RLock, Thread
import sys
import time
import hid
import webview

READS = {
    0x0081, 0x0082, 0x0084, 0x008e, 0x028c, 0x0294, 0x0296, 0x0297,
    0x0485, 0x0486, 0x0580, 0x0581, 0x0588, 0x058a, 0x0680, 0x0688,
    0x0689, 0x068b, 0x068c, 0x068e, 0x0b83, 0x0b85, 0x0b8b, 0x0b8c,
    0x0b8d, 0x0f82, 0x0f84,
}
SUPPORTED = {(0x1532, p) for p in (0x99, 0xaa, 0xab)}
TEST = '--self-test' in sys.argv


class Mouse:
    def __init__(self, url):
        self._url = url
        self._lock = RLock()
        self._device = None
        self._writable = False
        self._seen = set()
        self._blocked = 0
        self._passed = False

    def _check(self):
        if self._window.get_current_url() != self._url:
            raise PermissionError('Invalid desktop origin')

    def _close(self):
        with self._lock:
            self._writable = False
            if self._device is not None:
                self._device.close()
                self._device = None

    def scan(self, filters, writable):
        self._check()
        with self._lock:
            self._close()
            pairs = {(f['vendorId'], f['productId']) for f in filters}
            custom = pairs - SUPPORTED
            if custom and (TEST or not self._window.create_confirmation_dialog(
                    '自定义设备', f'确认访问非标准设备 {custom} 的 HID 接口？')):
                raise PermissionError('已取消访问')
            self._items = [d for d in hid.enumerate()
                           if (d['vendor_id'], d['product_id']) in pairs
                           and d['interface_number'] == 3]
            if not self._items:
                raise RuntimeError('未找到鼠标控制接口，请检查 USB 连接后重试。')
            self._requested = writable is True and not TEST
            return [dict(productId=d['product_id'], vendorId=d['vendor_id'],
                         productName=d['product_string'], usage=d['usage'],
                         usagePage=d['usage_page']) for d in self._items]

    def connect(self, index):
        self._check()
        with self._lock:
            self._close()
            item = self._items[index]
            if self._requested:
                if not self._window.create_confirmation_dialog(
                        '允许修改鼠标配置？', '本次连接中，编辑设置会直接写入鼠标。确认开启写入？'):
                    raise PermissionError('已取消写入模式，请选择只读连接。')
                self._writable = True
            dev = hid.device()
            dev.open_path(item['path'])
            self._device = dev

    def send(self, data):
        self._check()
        with self._lock:
            if len(data) != 90 or data[5] > 80:
                raise ValueError('Invalid report')
            packet = bytes(data)
            cmd = int.from_bytes(packet[6:8], 'big')
            if (TEST or not self._writable) and cmd not in READS:
                self._blocked += 1
                raise PermissionError('只读模式，未写入鼠标。')
            if self._device.send_feature_report(b'\0' + packet) != 91:
                raise IOError('Incomplete report')
            self._seen.add(cmd)

    def receive(self):
        self._check()
        with self._lock:
            data = self._device.get_feature_report(0, 91)
            if len(data) != 91:
                raise IOError('Incomplete response')
            return list(data)

    def disconnect(self):
        self._check()
        self._close()


class Static(SimpleHTTPRequestHandler):
    extensions_map = {'.js': 'text/javascript', '.mjs': 'text/javascript',
                      '.wasm': 'application/wasm', '.css': 'text/css'}
    def log_message(self, *args):
        pass

    def list_directory(self, path):
        self.send_error(403)

    def end_headers(self):
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Content-Security-Policy', "default-src 'self' blob: data:; script-src 'self' 'unsafe-eval' blob:; style-src 'self' 'unsafe-inline'; frame-src 'none'; object-src 'none'; base-uri 'none'")
        super().end_headers()


def smoke(mouse):
    window = mouse._window
    js = window.evaluate_js
    try:
        for _ in range(90):
            if js("!!document.querySelector('#connect:not(.btn-disabled)')"):
                break
            time.sleep(.5)
        js("window.desktopErrors=0;addEventListener('error',()=>window.desktopErrors++);addEventListener('unhandledrejection',()=>window.desktopErrors++);undefined")
        js("document.querySelector('#connect')?.click();undefined")
        for _ in range(40):
            if js("!!document.querySelector('main')"):
                break
            time.sleep(.5)
        for tab in ['Basic', 'Button', 'LED', 'Profile', 'Macro', 'Sensor', 'Info']:
            js(f"Array.from(document.querySelectorAll('main button')).find(b=>b.innerText.trim()==='{tab}').click();undefined")
            time.sleep(2)
            print(tab, sorted(map(hex, mouse._seen)), flush=True)
        print('blocked', mouse._blocked, 'tables', js("document.querySelectorAll('main table').length"))
        print('errors', js("window.desktopErrors || []"))
        expected = {0x82, 0x81, 0x485, 0x486, 0x28c, 0xf82, 0x581, 0x68b, 0xb8b, 0x68e}
        mouse._passed = (expected <= mouse._seen <= READS and not mouse._blocked
                         and js("!window.desktopErrors && !!document.querySelector('main table') && document.querySelector('main table tr:nth-child(2) td:nth-child(2)').innerText.length > 0"))
        if not mouse._seen:
            print(js("document.body.innerText.slice(0,450)"))
    finally:
        window.destroy()


def main():
    base = Path(getattr(sys, '_MEIPASS', Path(__file__).parent))
    root = base / 'ui'
    if not (root / 'razerqdhid/index.html').is_file():
        raise FileNotFoundError(root)
    with ThreadingHTTPServer(('127.0.0.1', 0),
            lambda *args: Static(*args, directory=str(root))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        url = f'http://127.0.0.1:{server.server_port}/razerqdhid/index.html'
        mouse = Mouse(url)
        webview.settings['ALLOW_DOWNLOADS'] = True
        mouse._window = webview.create_window('RazerQDHID · Basilisk V3', url,
            js_api=mouse, width=1180, height=820, min_size=(820, 580), hidden=TEST)
        try:
            webview.start(smoke if TEST else None, mouse if TEST else None, gui='edgechromium')
        finally:
            mouse._close()
            server.shutdown()
        if TEST and not mouse._passed:
            raise SystemExit(2)


if __name__ == '__main__':
    main()

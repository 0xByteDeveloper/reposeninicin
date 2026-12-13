#!/usr/bin/env python3
"""ZBX v4 köprü istemcisi (AI tarafı).

Protokol (zbagent.exe reverse-engineering ile doğrulandı):
  wire  = "ZBX4." + base64( nonce(12B) || AES-256-GCM ct || tag(16B) )
  aad   = b"ZBX4"
  key   = zbx4/zbx_config.json -> encryption_key (64 hex)
  zarf  = {"type":"cmd","id":"<hex>","ts":<unix>,"from":"ai",
           "token":"<auth_token>","cmd":"<ad>","args":{...}}
  topic = zbx4/<session>/pc_cmd  (komut)
          zbx4/<session>/pc_evt  (yanıt: {"type":"ret","id":...,"result":...})

Anahtar/token configden okunur, koda gömülmez.
Kullanım:
  python3 zbx.py <cmd> [json_args] [--bekle sn]
  python3 zbx.py sys.info
  python3 zbx.py sh '{"cmd":"dir C:\\\\Users"}'
"""
import sys, os, json, time, base64, secrets, threading

import paho.mqtt.client as mqtt

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(KOK, 'zbx4', 'zbx_config.json')))
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ANAHTAR = bytes.fromhex(CFG['encryption_key'])
TOKEN = CFG['auth_token']
SESSION = CFG['session_id']
AAD = b'ZBX4'
T_CMD = f'zbx4/{SESSION}/pc_cmd'
T_EVT = f'zbx4/{SESSION}/pc_evt'


def sifrele(obj):
    """nesne -> ZBX4. zarfı"""
    acik = json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    nonce = secrets.token_bytes(12)
    ct = AESGCM(ANAHTAR).encrypt(nonce, acik, AAD)
    return b'ZBX4.' + base64.b64encode(nonce + ct[:-16] + ct[-16:])


def coz(payload):
    """ZBX4. zarfı -> nesne (veya None)"""
    if isinstance(payload, (bytes, bytearray)):
        payload = bytes(payload)
    else:
        payload = payload.encode('latin-1')
    if not payload.startswith(b'ZBX4.'):
        return None
    try:
        ham = base64.b64decode(payload[5:])
        if len(ham) < 28:
            return None
        nonce, ct, tag = ham[:12], ham[12:-16], ham[-16:]
        acik = AESGCM(ANAHTAR).decrypt(nonce, ct + tag, AAD)
        return json.loads(acik.decode('utf-8'))
    except Exception:
        return None


class Kopru:
    def __init__(self, bekle=25.0):
        self.bekle = bekle
        self.sonuclar = {}
        self.tum = []
        self.kilit = threading.Lock()
        self.hazir = threading.Event()
        self.c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                             client_id=f"zbx-ai-{secrets.token_hex(4)}")
        self.c.on_connect = self._baglandi
        self.c.on_message = self._mesaj

    def _baglandi(self, c, u, f, rc, props=None):
        c.subscribe([(T_EVT, 1)])
        self.hazir.set()

    def _mesaj(self, c, u, msg):
        if msg.topic != T_EVT:
            return
        obj = coz(msg.payload)
        if obj is None:
            return
        with self.kilit:
            self.tum.append(obj)
            i = obj.get('id')
            if i:
                self.sonuclar[i] = obj

    def ac(self):
        self.c.connect(CFG['broker'], CFG['port'], keepalive=30)
        self.c.loop_start()
        if not self.hazir.wait(15):
            raise RuntimeError('broker baglantisi kurulamadi')

    def kapat(self):
        try:
            self.c.loop_stop()
            self.c.disconnect()
        except Exception:
            pass

    def cagri(self, cmd, args=None, timeout=None):
        """komut gönder, eşleşen id'li yanıtı bekle.
        V482: 'v':4 alanı ZARURİ — ajan v'siz zarfları sessizce atıyor
        (canlı kanıt: aynı anahtarla çalışan başka denetleyici v:4 ile
        ret aldı; RE: zb::Agent::publishRet -> pc_evt, ret alanı 'ret')."""
        cid = secrets.token_hex(8)
        zarf = {'v': 4, 'type': 'cmd', 'id': cid, 'ts': time.time(),
                'from': 'ai', 'token': TOKEN,
                'cmd': cmd, 'args': args or {}}
        self.c.publish(T_CMD, sifrele(zarf), qos=1)
        t0 = time.time()
        bekle = timeout or self.bekle
        while time.time() - t0 < bekle:
            with self.kilit:
                if cid in self.sonuclar:
                    return self.sonuclar[cid]
            time.sleep(0.15)
        return {'hata': 'zaman_asimi', 'id': cid, 'cmd': cmd}


def ana():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    cmd = sys.argv[1]
    args = {}
    timeout = 25.0
    for a in sys.argv[2:]:
        if a.startswith('--bekle='):
            timeout = float(a.split('=')[1])
        else:
            args = json.loads(a)
    k = Kopru(bekle=timeout)
    k.ac()
    try:
        r = k.cagri(cmd, args, timeout)
        cikti = json.dumps(r, ensure_ascii=False, indent=1, default=str)
        print(cikti)
        # büyük binary yanıtları dosyaya kaydet
        if isinstance(r, dict):
            for anahtar in ('png_b64', 'b64', 'data_b64', 'icerik_b64'):
                if anahtar in r and isinstance(r[anahtar], str) and len(r[anahtar]) > 4096:
                    import base64 as b64
                    dosya = os.path.join(KOK, 'scripts', f'zbx_{cmd.replace(".", "_")}_{anahtar}.bin')
                    open(dosya, 'wb').write(b64.b64decode(r[anahtar]))
                    print(f"[kayit] {anahtar} -> {dosya}")
    finally:
        k.kapat()
    return 0


if __name__ == '__main__':
    sys.exit(ana())

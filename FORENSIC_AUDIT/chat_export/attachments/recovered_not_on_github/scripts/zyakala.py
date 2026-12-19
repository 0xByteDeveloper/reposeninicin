#!/usr/bin/env python3
"""ZBX v4 — pc_cmd kanalini dinle: karsi tarafin gonderdigi gercek zarfi yakala."""
import json, base64, time, uuid
import paho.mqtt.client as mqtt
from Crypto.Cipher import AES

CFG = json.load(open('/home/z/my-project/zbx4/zbx_config.json'))
KEY = bytes.fromhex(CFG['encryption_key'])
SES = CFG['session_id']
BR  = CFG['broker']; PORT = CFG['port']

def coz(p: bytes):
    """Her cesidi dene, plaintext dondur."""
    if p.startswith(b'ZBX4.'):
        try:
            raw = base64.b64decode(p[5:])
            for tag_pos, ad in ((12, 'nonce+tag+ct'), (len(raw)-16, 'nonce+ct+tag')):
                if tag_pos == 12:
                    nonce, tag, ct = raw[:12], raw[12:28], raw[28:]
                else:
                    nonce, ct, tag = raw[:12], raw[12:-16], raw[-16:]
                for aad in (None, b'ZBX4', b'ZBX4.', SES.encode(), f"zbx4/{SES}/pc_cmd".encode()):
                    try:
                        c = AES.new(KEY, AES.MODE_GCM, nonce=nonce)
                        if aad: c.update(aad)
                        return c.decrypt_and_verify(ct, tag).decode('utf-8','replace'), f'{ad}/AAD={aad}'
                    except Exception:
                        continue
        except Exception:
            pass
        return None, 'cozulemedi'
    return p.decode('utf-8','replace'), 'DUZ'

def on_connect(cl, ud, fl, rc, props=None):
    print(f"[mqtt] OK rc={rc} — pc_cmd + pc_evt + presence dinleniyor...", flush=True)
    cl.subscribe(f"zbx4/{SES}/pc_cmd")
    cl.subscribe(f"zbx4/{SES}/pc_evt")

def on_message(cl, ud, msg):
    t = time.strftime('%H:%M:%S')
    if 'presence' in msg.topic:
        return
    pt, ad = coz(msg.payload)
    print(f"[{t}] {msg.topic} ({ad}):\n  {pt[:800] if pt else msg.payload[:120]!r}\n", flush=True)

cl = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"ai-yakala-{int(time.time())}")
cl.on_connect = on_connect
cl.on_message = on_message
cl.connect(BR, PORT, 60)
cl.loop_start()
SURE = 90
t0 = time.time()
while time.time() - t0 < SURE:
    time.sleep(1)
cl.loop_stop()
print("sure bitti")

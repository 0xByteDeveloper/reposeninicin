#!/usr/bin/env python3
"""ZBX v4 — presence yakala + zarf formatini coezmuele (format keşif aracı)."""
import json, base64, sys, time
import paho.mqtt.client as mqtt
from Crypto.Cipher import AES

CFG = json.load(open('/home/z/my-project/zbx4/zbx_config.json'))
KEY = bytes.fromhex(CFG['encryption_key'])
TOK = CFG['auth_token']
SES = CFG['session_id']
BR  = CFG['broker']; PORT = CFG['port']

yakalandi = []

def dene_decrypt(payload: bytes):
    """'ZBX4.' + b64(nonce12+tag16+ct) formatini AADvaryasyonlariyla dener."""
    if not payload.startswith(b'ZBX4.'):
        return None
    try:
        raw = base64.b64decode(payload[5:])
    except Exception:
        return None
    if len(raw) < 12 + 16 + 1:
        return None
    nonce, tag, ct = raw[:12], raw[12:28], raw[28:]
    for aad, ad in ((None, 'AAD=yok'), (b'ZBX4', 'AAD=ZBX4'),
                    (b'ZBX4.', 'AAD=ZBX4.'), (SES.encode(), 'AAD=session')):
        try:
            c = AES.new(KEY, AES.MODE_GCM, nonce=nonce)
            if aad is not None:
                c.update(aad)
            pt = c.decrypt_and_verify(ct, tag)
            return pt.decode('utf-8', 'replace'), ad
        except Exception:
            continue
    return None

def on_connect(cl, ud, fl, rc, props=None):
    print(f"[mqtt] baglandi rc={rc}", flush=True)
    cl.subscribe(f"zbx4/{SES}/presence")
    cl.subscribe(f"zbx4/{SES}/pc_evt")
    cl.subscribe(f"zbx4/{SES}/pc_cmd")

def on_message(cl, ud, msg):
    t = time.strftime('%H:%M:%S')
    sonuc = dene_decrypt(msg.payload)
    if sonuc:
        pt, ad = sonuc
        print(f"[{t}] {msg.topic} ({ad}) -> {pt[:400]}", flush=True)
    else:
        print(f"[{t}] {msg.topic} HAM({len(msg.payload)}B): {msg.payload[:80]!r}", flush=True)
    yakalandi.append((msg.topic, msg.payload))
    if len(yakalandi) >= 4:
        cl.disconnect()

cl = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"ai-dinle-{int(time.time())}")
cl.on_connect = on_connect
cl.on_message = on_message
cl.connect(BR, PORT, 60)
cl.loop_start()
t0 = time.time()
while time.time() - t0 < 40 and len(yakalandi) < 4:
    time.sleep(0.5)
cl.loop_stop()
print(f"--- {len(yakalandi)} mesaj ---")

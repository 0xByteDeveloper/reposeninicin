#!/usr/bin/env python3
"""ZBX v4 koprü dinleyici — hedef session'in topic'lerini dinler.
Kullanim: python3 zbx_dinle.py [saniye] [session_id]
Anahtar zbx4/zbx_config.json'dan okunur (koda gomulmez)."""
import sys, json, time, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paho.mqtt.client as mqtt

SURE = int(sys.argv[1]) if len(sys.argv) > 1 else 20
CFG_YOL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'zbx4', 'zbx_config.json')
cfg = json.load(open(CFG_YOL))
SESSION = sys.argv[2] if len(sys.argv) > 2 else cfg['session_id']

kayit = []

def on_connect(client, userdata, flags, rc, props=None):
    print(f"[mqtt] baglandi rc={rc}", flush=True)
    client.subscribe(f"zbx4/{SESSION}/#", qos=1)
    print(f"[mqtt] subscribe: zbx4/{SESSION}/#", flush=True)

def on_message(client, userdata, msg):
    topic = msg.topic
    payload = msg.payload
    kayit.append({'topic': topic, 'uzunluk': len(payload), 'payload': payload})
    print(f"\n[{time.strftime('%H:%M:%S')}] topic={topic} len={len(payload)}", flush=True)
    # ilk 64 bayt hex
    print("  hex :", payload[:64].hex(), flush=True)
    try:
        print("  utf8:", payload[:200].decode('utf-8'), flush=True)
    except Exception:
        pass

c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"zbx-dinle-{int(time.time())}")
c.on_connect = on_connect
c.on_message = on_message
c.connect(cfg['broker'], cfg['port'], keepalive=30)
c.loop_start()
time.sleep(SURE)
c.loop_stop()
c.disconnect()

# kaydet
cikti = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'zbx_dinleme.json')
with open(cikti, 'w') as f:
    json.dump([{'topic': k['topic'], 'uzunluk': k['uzunluk'], 'hex': k['payload'].hex()} for k in kayit], f, indent=1)
print(f"\n[toplam] {len(kayit)} mesaj -> {cikti}")


import time
import random
import threading
import paho.mqtt.client as mqtt

# ================= KONFIGURASI =================
MQTT_BROKER = "localhost"
MQTT_PORT = 1883

MQTT_CLIENT_ID = "PythonDevice-001"

TOPIC_SUHU = "iot/2410010312/sensor/suhu"
TOPIC_RELAY = "iot/2410010312/aktuator/relay"
TOPIC_PWM = "iot/2410010312/aktuator/pwm"
TOPIC_STATUS = "iot/2410010312/status/relay"

INTERVAL_PUBLISH = 3  # detik

# ================= STATE GLOBAL =================
relay_state = "OFF"
pwm_value = 0


# ================= CALLBACK MQTT =================
def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("[MQTT] Terhubung ke broker")

        client.subscribe(TOPIC_RELAY, qos=0)
        client.subscribe(TOPIC_PWM, qos=0)

        print(f"[MQTT] Subscribe: {TOPIC_RELAY}")
        print(f"[MQTT] Subscribe: {TOPIC_PWM}")

    else:
        print(f"[MQTT] Gagal terhubung, kode: {rc}")


def on_message(client, userdata, msg):
    """Menerima perintah relay dan PWM dari Node-RED."""
    global relay_state, pwm_value

    payload = msg.payload.decode("utf-8").strip()

    print(f"[MQTT] Pesan masuk [{msg.topic}]: {payload}")

    # Kontrol Relay GPIO 26
    if msg.topic == TOPIC_RELAY:

        if payload == "ON":
            relay_state = "ON"
            print("[GPIO 26] RELAY MENYALA")

        elif payload == "OFF":
            relay_state = "OFF"
            print("[GPIO 26] RELAY MATI")

        else:
            print("[RELAY] Perintah tidak dikenal")
            return

        client.publish(TOPIC_STATUS, relay_state, qos=0)

    # Kontrol PWM GPIO 2
    elif msg.topic == TOPIC_PWM:

        try:
            nilai = int(payload)

            if 0 <= nilai <= 255:
                pwm_value = nilai

                print(
                    f"[GPIO 2] PWM: {pwm_value}/255"
                )

                print(
                    f"[LED] Kecerahan: "
                    f"{pwm_value / 255 * 100:.1f}%"
                )

            else:
                print("[PWM] Nilai harus antara 0-255")

        except ValueError:
            print("[PWM] Nilai harus berupa angka")


def on_disconnect(client, userdata, rc):
    print(f"[MQTT] Terputus (kode: {rc})")


# ================= PEMBACAAN SENSOR =================
def baca_suhu():
    """
    Simulasi pembacaan sensor DHT22.
    """

    base = 27.0
    noise = random.uniform(-1.5, 1.5)

    return round(base + noise, 2)


# ================= THREAD PUBLISH SENSOR =================
def publish_loop(client):
    """
    Mengirim data suhu setiap 3 detik.
    """

    while True:
        suhu = baca_suhu()

        if suhu is not None:
            client.publish(TOPIC_SUHU, str(suhu), qos=0)

            print(
                f"[SENSOR] Publish suhu: "
                f"{TOPIC_SUHU} -> {suhu} °C"
            )

        time.sleep(INTERVAL_PUBLISH)


# ================= MAIN =================
def main():

    client = mqtt.Client(
        client_id=MQTT_CLIENT_ID,
        protocol=mqtt.MQTTv311
    )

    client.on_connect = on_connect
    client.on_message = on_message
    client.on_disconnect = on_disconnect

    print(
        f"[MQTT] Menghubungkan ke "
        f"{MQTT_BROKER}:{MQTT_PORT}..."
    )

    client.connect(
        MQTT_BROKER,
        MQTT_PORT,
        keepalive=60
    )

    client.loop_start()

    time.sleep(1)

    publisher = threading.Thread(
        target=publish_loop,
        args=(client,),
        daemon=True
    )

    publisher.start()

    try:
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        print("\n[MAIN] Menghentikan program...")

        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()

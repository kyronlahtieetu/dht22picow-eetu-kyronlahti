# Eetu Kyrönlahti
# 07.12.2026
# 6. Harjoitus: FoCarin etäohjaus

# Lisätään tarvittavat moduulit ja tiedostot
import machine
import time
import network
import dht
import socket
import focar

from umqtt.simple import MQTTClient
from hktiedot import SSID, PASSWORD, OPISKELIJATUNNUS


# Otetaan DHT22-anturi käyttöön
sensor = dht.DHT22(machine.Pin(21))

# MQTT broker
client = MQTTClient(
    ("picow-" + OPISKELIJATUNNUS).encode(),
    "iot.research.hamk.fi",
    keepalive=60
)

# MQTT-aiheet
TOPIC_LAMPOTILA = ("HAMK/Fo/DHT22/" + OPISKELIJATUNNUS + "/lampotila").encode()
TOPIC_KOSTEUS = ("HAMK/Fo/DHT22/" + OPISKELIJATUNNUS + "/kosteus").encode()

# Yhdistetään WiFi-verkkoon
wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.connect(SSID, PASSWORD)

print("Yhdistetään verkkoon...")

while not wlan.isconnected():
    time.sleep(1)


ip = wlan.ifconfig()[0]
print("Verkkoon yhdistetty! IP:", ip)


# Avataan palvelin
addr = socket.getaddrinfo("0.0.0.0", 80)[0][-1]
server = socket.socket()
server.bind(addr)
server.listen(5)

print("HTTP palvelin päällä")


# Luodaan HTTP-palvelin, arvojen mittaus sekä lähetys ledin kanssa ja focarin liikkumisfunktiot
while True:
    conn, addr = server.accept()
    request = conn.recv(1024).decode()

    if "GET /lahetatiedot" in request:
        led.on()
        time.sleep(1)
        led.off()

        # Mitataan lämpötila ja kosteus
        sensor.measure()
        lampotila = sensor.temperature()
        kosteus = sensor.humidity()

        print("Lämpötila:", lampotila, "°C")
        print("Kosteus:", kosteus, "%")

        # Yhdistetään MQTT-brokeriin
        client.connect()

        # Lähetetään mittaustulokset
        client.publish(TOPIC_LAMPOTILA, str(lampotila).encode())
        client.publish(TOPIC_KOSTEUS, str(kosteus).encode())

        print("MQTT: Lämpötila lähetetty")
        print("MQTT: Kosteus lähetetty")

        # Katkaistaan MQTT yhteys
        client.disconnect()

    # Focarin ajo funktiot
    if "GET /eteenpain" in request:
        focar.eteenpain()

    if "GET /taaksepain" in request:
        focar.taaksepain()

    if "GET /vasemmalle" in request:
        focar.vasemmalle()

    if "GET /oikealle" in request:
        focar.oikealle()

    html = """
<html>
  <body>
    <h1>Pico W</h1>
    <p>IP address: """ + ip + """</p>
    <p><a href="/lahetatiedot"><button>Laheta tiedot</button></a></p>
    <p><a href="/eteenpain"><button>Eteenpain</button></a></p>
    <p><a href="/taaksepain"><button>Taaksepain</button></a></p>
    <p><a href="/vasemmalle"><button>Vasemmalle</button></a></p>
    <p><a href="/oikealle"><button>Oikealle</button></a></p>
  </body>
</html>
"""
    conn.send("HTTP/1.1 200 OK\r\n")
    conn.send("Content-Type: text/html\r\n\r\n")
    conn.send(html)
    conn.close()

# Перед прошивкою по Wi-Fi (env:ota):
#  1) якщо ім'я плати *.local не резолвиться (на ПК нема avahi / nss-mdns) — питаємо плату напряму
#     mDNS-запитом і підставляємо її IP;
#  2) передаємо espota адресу ПК, з якої видно плату (--host_ip). Без цього на ПК з кількома мережами
#     (Tailscale, Docker, VPN) плата отримує не ту адресу, не може підключитися назад
#     і завантаження обривається: "Waiting for device... timed out".
import socket
import struct
import time

Import("env")  # noqa: F821  (дає PlatformIO)


def mdns_lookup(name, timeout=2.5):
    """IPv4 для name.local одним мультикаст-запитом (RFC 6762), без сторонніх бібліотек."""
    q = b"".join(bytes([len(p)]) + p.encode() for p in name.rstrip(".").split(".")) + b"\0"
    pkt = struct.pack(">HHHHHH", 0, 0, 1, 0, 0, 0) + q + struct.pack(">HH", 1, 0x8001)   # A, «відповідь напряму»
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 255)
    s.settimeout(0.5)
    end = time.time() + timeout
    try:
        s.sendto(pkt, ("224.0.0.251", 5353))
        while time.time() < end:
            try:
                data, addr = s.recvfrom(2048)
            except socket.timeout:
                continue
            # у відповіді шукаємо запис типу A (клас IN, з бітом cache-flush чи без) з 4-байтовою адресою
            for sig in (b"\x00\x01\x00\x01", b"\x00\x01\x80\x01"):
                i = data.find(sig, 12)
                while i != -1:
                    if data[i + 8:i + 10] == b"\x00\x04":
                        return socket.inet_ntoa(data[i + 10:i + 14])
                    i = data.find(sig, i + 1)
            if data[2] & 0x80:            # це відповідь, але без A — беремо відправника
                return addr[0]
    finally:
        s.close()
    return None


port = env.subst("$UPLOAD_PORT") or env.GetProjectOption("upload_port", "")  # noqa: F821
if port and "upload" in COMMAND_LINE_TARGETS:  # noqa: F821  (лише при прошивці, не на кожній збірці)
    ip = None
    try:
        ip = socket.gethostbyname(port)
    except OSError:
        if port.endswith(".local"):
            ip = mdns_lookup(port)
            if ip:
                print("OTA: %s -> %s (mDNS)" % (port, ip))
                env.Replace(UPLOAD_PORT=ip)  # noqa: F821
            else:
                print("OTA: плату %s не знайдено. Впиши IP: pio run -t upload --upload-port 192.168.x.x" % port)
    if ip:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect((ip, 3232))                  # пакетів не шле — лише обирає маршрут
            host = s.getsockname()[0]
            s.close()
            env.Append(UPLOAD_FLAGS=["--host_ip=%s" % host])  # noqa: F821
            print("OTA: адреса ПК для плати — %s" % host)
        except OSError as e:
            print("OTA: не вдалося визначити адресу ПК: %s" % e)

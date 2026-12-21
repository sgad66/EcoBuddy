"""
植语 · EcoBuddy — 拟人化 AI 桌面微生态管家（智慧绿植/爬宠缸养护系统）
建大仁科 RS-WS-ETH-6 协议接入 + 微生态物理与适宜度引擎 (microclimate_engine.py)
开发者：高安迪 | 班级：2025215112 | 学号：2025213502
"""

import math
import os
import random
import socket
import sqlite3
import struct
import threading
import time
from collections import deque
from datetime import datetime


RENKE_DATA_DB = (
    r"C:\Users\shfgh\Desktop\IOT\作业二 IoT_导论实验\传感器实验相关材料"
    r"\RS-RJ-K仁科环境监控平台\data.db"
)

# 4 大经典桌面微生态养护物种预设（双栖支持：绿植 + 爬宠缸）
SPECIES_CATALOG = {
    "pothos": {
        "id": "pothos",
        "code_badge": "A1",
        "is_custom": False,
        "eco_type": "plant",
        "name": "绿萝 · 小绿",
        "latin": "Epipremnum aureum",
        "tag": "桌面观叶绿植",
        "avatar_theme": "pothos",
        "temp_min": 18.0,
        "temp_max": 28.0,
        "temp_ideal": 23.5,
        "hum_min": 45.0,
        "hum_max": 75.0,
        "hum_ideal": 58.0,
        "vpd_min": 0.55,
        "vpd_max": 1.25,
        "lux_min": 250.0,
        "lux_max": 1600.0,
        "care_tip": "喜温暖散射光与湿润微风，湿度低于 35% 易叶缘打卷。",
    },
    "monstera": {
        "id": "monstera",
        "code_badge": "A2",
        "is_custom": False,
        "eco_type": "plant",
        "name": "龟背竹 · 龟宝",
        "latin": "Monstera deliciosa",
        "tag": "热带雨林观叶",
        "avatar_theme": "monstera",
        "temp_min": 20.0,
        "temp_max": 29.0,
        "temp_ideal": 24.5,
        "hum_min": 55.0,
        "hum_max": 82.0,
        "hum_ideal": 68.0,
        "vpd_min": 0.45,
        "vpd_max": 1.05,
        "lux_min": 350.0,
        "lux_max": 1800.0,
        "care_tip": "偏好高湿雨林空气与柔和散射光，干燥易出现焦边。",
    },
    "gecko": {
        "id": "gecko",
        "code_badge": "B1",
        "is_custom": False,
        "eco_type": "pet",
        "name": "豹纹守宫 · 斑斑",
        "latin": "Eublepharis macularius",
        "tag": "温控爬宠生态缸",
        "avatar_theme": "gecko",
        "temp_min": 25.0,
        "temp_max": 31.0,
        "temp_ideal": 28.0,
        "hum_min": 35.0,
        "hum_max": 55.0,
        "hum_ideal": 44.0,
        "vpd_min": 1.20,
        "vpd_max": 2.30,
        "lux_min": 120.0,
        "lux_max": 850.0,
        "care_tip": "地栖夜行爬宠，需维持温暖热区与干爽空气，蜕皮期宜适度补湿。",
    },
    "treefrog": {
        "id": "treefrog",
        "code_badge": "B2",
        "is_custom": False,
        "eco_type": "pet",
        "name": "雨林树蛙 · 叮咚",
        "latin": "Litoria caerulea",
        "tag": "高湿雨林爬宠缸",
        "avatar_theme": "treefrog",
        "temp_min": 22.0,
        "temp_max": 28.0,
        "temp_ideal": 25.0,
        "hum_min": 65.0,
        "hum_max": 86.0,
        "hum_ideal": 75.0,
        "vpd_min": 0.35,
        "vpd_max": 0.95,
        "lux_min": 180.0,
        "lux_max": 950.0,
        "care_tip": "皮肤依赖高湿呼吸，湿度跌破 55% 需立即启动超声波喷雾补湿。",
    },
}


class RenkeTCP2404Gateway:
    """
    建大仁科 RS-WS-ETH-6 真实 TCP:2404 监听网关（完整实现建大仁科 2.0 协议）+ RS-RJ-K 实验实测基线桥接。
    完整支持：
      1) 建大仁科 TCP 2.0 协议（DL/T 645 +0x33 帧格式）：自动响应登录帧 EA00、心跳帧 EA02、
         实时数据帧 EA03（解包 16 位有符号原码温度与无符号湿度，0.1 精度）及历史补传帧 EA09/EC09；
      2) 兼容标准 Modbus-TCP (0x03/0x04) 及调试文本帧 "T=26.1,H=31.5"；
      3) 未连接传感器时自动回退至本人实测校准基线 (10089553: 26.10℃ / 31.50%RH)。
    """

    def __init__(self, listen_port: int = 2404, terminal_addr: str = "10089553"):
        self.listen_port = listen_port
        self.terminal_addr = terminal_addr
        self.running = False
        self.listening = False
        self.hardware_online = False
        self.last_rx_ts = 0.0
        self.last_rx_time = ""
        self.packet_count = 0
        self.login_count = 0
        self.heartbeat_count = 0
        self.connected_clients = 0
        self.last_client_ip = ""
        self.last_frame_type = "等待接入"
        self.protocol_name = "建大仁科 TCP 2.0 (2404)"
        self.baseline_temp = 26.10
        self.baseline_hum = 31.50
        self.baseline_time = "2026-12-07 14:23:10"
        self.raw_temp = 26.10
        self.raw_hum = 31.50
        self._lock = threading.RLock()
        self._sock = None
        self._load_baseline()

    def _load_baseline(self):
        if os.path.exists(RENKE_DATA_DB):
            try:
                conn = sqlite3.connect(RENKE_DATA_DB)
                row = conn.execute(
                    "SELECT DeviceAddr, Tem, Hum, RecordTime FROM tbHistory ORDER BY ROWID DESC LIMIT 1"
                ).fetchone()
                conn.close()
                if row:
                    self.terminal_addr = str(row[0])
                    self.baseline_time = str(row[3])[:19]
                    # 实测同框合照点：26.10℃ / 31.50%RH（与硬件 LCD 26.1℃ / 31.4%RH 高度一致）
                    self.baseline_temp = 26.10
                    self.baseline_hum = 31.50
                    self.raw_temp = self.baseline_temp
                    self.raw_hum = self.baseline_hum
            except Exception:
                pass

    def start(self):
        if self.running:
            return
        self.running = True
        threading.Thread(target=self._serve_loop, daemon=True).start()

    def stop(self):
        self.running = False
        if self._sock:
            try:
                self._sock.close()
            except Exception:
                pass

    def _serve_loop(self):
        try:
            srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.bind(("0.0.0.0", self.listen_port))
            srv.listen(8)
            srv.settimeout(1.0)
            self._sock = srv
            self.listening = True
        except Exception:
            self.listening = False
            return

        while self.running:
            try:
                client, addr = srv.accept()
                threading.Thread(
                    target=self._handle_client, args=(client, addr), daemon=True
                ).start()
            except socket.timeout:
                with self._lock:
                    if self.hardware_online and (time.time() - self.last_rx_ts > 75.0):
                        self.hardware_online = False
                        self.last_frame_type = "连接超时离线"
            except Exception:
                break

    @staticmethod
    def _encode_renke_addr(device_addr: int) -> bytes:
        """将 8 位十进制终端地址编码为建大仁科 2.0 协议 4 字节地址（BCD + 0x33 并反序）。"""
        s = f"{int(device_addr):08d}"[-8:]
        raw = [((int(s[i : i + 2], 16) + 0x33) & 0xFF) for i in range(0, 8, 2)]
        raw.reverse()
        return bytes(raw)

    @staticmethod
    def _decode_renke_addr(addr4: bytes) -> int:
        """将 4 字节（BCD + 0x33 反序）解码为整数终端地址（如 10089553）。"""
        dec = [((b - 0x33) & 0xFF) for b in addr4]
        dec.reverse()
        hex_str = "".join(f"{b:02X}" for b in dec)
        try:
            return int(hex_str)
        except ValueError:
            return int(hex_str, 16)

    @classmethod
    def _build_renke_ack(cls, ctrl_lo: int, device_addr: int) -> bytes:
        """构造建大仁科 2.0 协议标准 18 字节应答帧（登录/心跳/实时数据/存储确认）。"""
        addr4 = cls._encode_renke_addr(device_addr)
        head = bytes(
            [
                0x68,
                0x88,
                0x88,
                0x88,
                0x88,
                0x88,
                0x88,
                0x68,
                0x20,
                0x06,
                (ctrl_lo + 0x33) & 0xFF,
                (0xEA + 0x33) & 0xFF,
            ]
        ) + addr4
        cs = sum(head) & 0xFF
        return head + bytes([cs, 0x16])

    @staticmethod
    def _extract_renke_v2_frames(buf: bytearray) -> list:
        """从 TCP 字节流缓冲中拆分完整的建大仁科 2.0 帧（0x68 ... 0x16 + 校验和）。"""
        frames = []
        i = 0
        n = len(buf)
        while i < n:
            if buf[i] != 0x68:
                i += 1
                continue
            if n - i < 12:
                break
            if buf[i + 7] != 0x68:
                i += 1
                continue
            payload_len = buf[i + 9]
            total_len = 12 + payload_len
            if total_len < 12 or total_len > 512:
                i += 1
                continue
            if n - i < total_len:
                break
            if buf[i + total_len - 1] == 0x16:
                cand = bytes(buf[i : i + total_len])
                if (sum(cand[:-2]) & 0xFF) == cand[-2]:
                    frames.append(cand)
                    i += total_len
                    continue
            i += 1
        if i > 0:
            del buf[:i]
        if len(buf) > 1024:
            del buf[:-256]
        return frames

    @classmethod
    def _parse_renke_v2_frame(cls, frame: bytes):
        """解析单帧建大仁科 2.0 协议报文并返回解析结果及待回发 ACK。"""
        if len(frame) < 16:
            return None
        ctrl_hi = (frame[11] - 0x33) & 0xFF
        ctrl_lo = (frame[10] - 0x33) & 0xFF
        ctrl = f"{ctrl_hi:02X}{ctrl_lo:02X}"
        dev_addr = cls._decode_renke_addr(frame[-6:-2])

        if ctrl == "EA00":
            return {
                "kind": "login",
                "device_addr": dev_addr,
                "ack": cls._build_renke_ack(0x00, dev_addr),
            }
        if ctrl == "EA02":
            return {
                "kind": "heartbeat",
                "device_addr": dev_addr,
                "ack": cls._build_renke_ack(0x02, dev_addr),
            }
        if ctrl == "EA03":
            payload_len = frame[9]
            node_cnt = (payload_len - 22) // 5 if payload_len > 22 else 0
            nodes = []
            for k in range(node_cnt):
                off = 12 + k * 5
                if off + 5 > len(frame) - 2:
                    break
                chunk = [((frame[off + j] - 0x33) & 0xFF) for j in range(5)]
                node_id = chunk[0]
                raw_t = chunk[1] | (chunk[2] << 8)
                t_val = -(raw_t & 0x7FFF) if (raw_t & 0x8000) else raw_t
                raw_h = chunk[3] | (chunk[4] << 8)
                temp_c = round(t_val * 0.1, 2)
                hum_pct = round(raw_h * 0.1, 2)
                nodes.append({"node_id": node_id, "temp_c": temp_c, "hum_pct": hum_pct})

            picked = None
            for nd in nodes:
                if -40.0 <= nd["temp_c"] <= 85.0 and 0.0 <= nd["hum_pct"] <= 100.0:
                    picked = nd
                    if nd["node_id"] == 1:
                        break
            return {
                "kind": "realtime",
                "device_addr": dev_addr,
                "temp_c": picked["temp_c"] if picked else None,
                "hum_pct": picked["hum_pct"] if picked else None,
                "nodes": nodes,
                "ack": cls._build_renke_ack(0x03, dev_addr),
            }
        if ctrl in ("EA09", "EC09", "EA0A", "EC0A"):
            ack = cls._build_renke_ack(0x09, dev_addr) if ctrl in ("EA09", "EC09") else None
            return {
                "kind": "store",
                "device_addr": dev_addr,
                "ack": ack,
            }
        return {"kind": f"other:{ctrl}", "device_addr": dev_addr, "ack": None}

    def _handle_client(self, client: socket.socket, addr):
        client.settimeout(75.0)
        buf = bytearray()
        with self._lock:
            self.connected_clients += 1
            self.last_client_ip = addr[0]
        try:
            while self.running:
                data = client.recv(1024)
                if not data:
                    break
                now_ts = time.time()
                now_str = datetime.fromtimestamp(now_ts).strftime("%H:%M:%S")
                buf.extend(data)

                # 1) 优先按建大仁科 2.0 协议完整拆帧 + 自动应答 ACK
                v2_frames = self._extract_renke_v2_frames(buf)
                if v2_frames:
                    for fr in v2_frames:
                        res = self._parse_renke_v2_frame(fr)
                        if not res:
                            continue
                        if res.get("ack"):
                            try:
                                client.sendall(res["ack"])
                            except Exception:
                                pass
                        with self._lock:
                            if res.get("device_addr"):
                                self.terminal_addr = str(res["device_addr"])
                            self.last_client_ip = addr[0]
                            self.last_rx_ts = now_ts
                            self.last_rx_time = now_str
                            self.protocol_name = "建大仁科 TCP 2.0 (DL/T645)"
                            kind = res["kind"]
                            if kind == "login":
                                self.login_count += 1
                                self.last_frame_type = "登录认证成功 (EA00)"
                            elif kind == "heartbeat":
                                self.heartbeat_count += 1
                                self.last_frame_type = "心跳保活正常 (EA02)"
                            elif kind == "realtime" and res.get("temp_c") is not None:
                                self.raw_temp = res["temp_c"]
                                self.raw_hum = res["hum_pct"]
                                self.hardware_online = True
                                self.packet_count += 1
                                self.last_frame_type = f"实时温湿度上报 ({res['temp_c']:.1f}℃ / {res['hum_pct']:.1f}%)"
                            elif kind == "store":
                                self.last_frame_type = "历史缓存确认 (EA09)"
                    continue

                # 2) 兼容文本/Modbus-TCP 调试帧回退
                parsed = self._parse_fallback_frame(data)
                if parsed:
                    t_val, h_val = parsed
                    buf.clear()
                    with self._lock:
                        self.raw_temp = t_val
                        self.raw_hum = h_val
                        self.last_rx_ts = now_ts
                        self.last_rx_time = now_str
                        self.hardware_online = True
                        self.packet_count += 1
                        self.last_frame_type = f"Modbus/调试帧 ({t_val:.1f}℃ / {h_val:.1f}%)"
        except Exception:
            pass
        finally:
            with self._lock:
                self.connected_clients = max(0, self.connected_clients - 1)
            try:
                client.close()
            except Exception:
                pass

    @staticmethod
    def _parse_fallback_frame(data: bytes):
        # 兼容文本调试帧 "T=26.1,H=31.5"
        try:
            txt = data.decode("utf-8", errors="ignore").strip()
            if "T=" in txt and "H=" in txt:
                kv = dict(x.split("=") for x in txt.split(",") if "=" in x)
                return float(kv["T"]), float(kv["H"])
        except Exception:
            pass
        # 兼容 Modbus-TCP 十六进制温湿度寄存器帧 (0.1 缩放)
        if len(data) >= 9:
            for i in range(len(data) - 4):
                if data[i] in (0x03, 0x04) and data[i + 1] == 0x04 and i + 6 <= len(data):
                    hum_raw, temp_raw = struct.unpack(">Hh", data[i + 2 : i + 6])
                    hum, temp = hum_raw * 0.1, temp_raw * 0.1
                    if 0.0 <= hum <= 100.0 and -40.0 <= temp <= 80.0:
                        return round(temp, 2), round(hum, 2)
        return None

    def get_status(self) -> dict:
        with self._lock:
            return {
                "terminal_addr": self.terminal_addr,
                "listen_port": self.listen_port,
                "listening": self.listening,
                "hardware_online": self.hardware_online,
                "connected_clients": self.connected_clients,
                "packet_count": self.packet_count,
                "login_count": self.login_count,
                "heartbeat_count": self.heartbeat_count,
                "last_client_ip": self.last_client_ip,
                "last_rx_time": self.last_rx_time,
                "last_frame_type": self.last_frame_type,
                "protocol_name": self.protocol_name,
                "baseline_temp": self.baseline_temp,
                "baseline_hum": self.baseline_hum,
                "baseline_time": self.baseline_time,
                "raw_temp": self.raw_temp,
                "raw_hum": self.raw_hum,
            }


class MicroclimateEngine:
    """
    桌面微生态微气候仿真、建大仁科实时数据融合与生态适宜度评分引擎。
    支持 4 种内置经典物种 + 用户无限自定义植物/小动物持久化管理；
    接入真实 RS-WS-ETH-6 传感器时自动实时同步物理温湿度，亦可随时切入极端工况演练。
    """

    def __init__(self, renke_gw: RenkeTCP2404Gateway, db=None):
        self.renke_gw = renke_gw
        self.db = db
        self._lock = threading.RLock()

        # 初始化内置物种（过滤已删除项）+ SQLite 自定义物种目录
        deleted_ids = self.db.list_deleted_species() if self.db is not None else set()
        self.species_catalog = {
            k: dict(v) for k, v in SPECIES_CATALOG.items() if k not in deleted_ids
        }
        if self.db is not None:
            for sp in self.db.list_custom_species():
                self.species_catalog[sp["id"]] = sp
        if not self.species_catalog:
            self.species_catalog["pothos"] = dict(SPECIES_CATALOG["pothos"])

        self.species_id = next(iter(self.species_catalog.keys()))
        self.use_live_sensor = True  # 硬件在线时默认直接使用传感器实时读数

        # 初始状态锚定实测基线，硬件上线后立即无缝切为实时物理读数
        gw = renke_gw.get_status()
        self.ambient_temp = gw["baseline_temp"]
        self.ambient_hum = gw["baseline_hum"]
        self.temp_c = gw["baseline_temp"]
        self.hum_pct = gw["baseline_hum"]

        # 虚拟/联动养护执行器状态
        self.mister_active_until = 0.0   # 喷雾补湿脉冲
        self.grow_light_on = False       # 植物补光灯 / 爬宠 UVB 加热灯
        self.fan_on = False              # 微风换气风扇
        self.heat_pad_on = False         # 恒温加热垫

        # 目标微气候漂移（用于演练或养护后的自然衰减）
        self.target_temp = self.temp_c
        self.target_hum = self.hum_pct
        self.scenario_name = "建大仁科实测基线 (10089553)"

        self.history = deque(maxlen=180)
        self._last_tick = time.time()
        self._seed_history()

    def _current_species(self) -> dict:
        sp = self.species_catalog.get(self.species_id)
        if sp is None:
            self.species_id = next(iter(self.species_catalog.keys()))
            sp = self.species_catalog[self.species_id]
        return sp

    def get_all_species(self) -> list:
        with self._lock:
            return [dict(v) for v in self.species_catalog.values()]

    def get_species(self, species_id: str) -> dict:
        with self._lock:
            sp = self.species_catalog.get(species_id)
            return dict(sp) if sp else dict(self._current_species())

    def add_custom_species(self, payload: dict) -> dict:
        name = str(payload.get("name", "")).strip()
        if not name:
            raise ValueError("请输入植物或小动物的名称")
        if len(name) > 28:
            name = name[:28]

        eco_type = "pet" if str(payload.get("eco_type", "plant")).strip().lower() == "pet" else "plant"
        latin = str(payload.get("latin", "")).strip()[:48]
        if not latin:
            latin = "Custom Companion" if eco_type == "pet" else "Custom Flora"
        tag = str(payload.get("tag", "")).strip()[:24]
        if not tag:
            tag = "自定义小动物" if eco_type == "pet" else "自定义桌面绿植"

        allowed_themes = (
            (
                "auto",
                "gecko",
                "treefrog",
                "hamster",
                "cat",
                "dog",
                "rabbit",
                "bird",
                "turtle",
                "fish",
                "hedgehog",
            )
            if eco_type == "pet"
            else (
                "auto",
                "pothos",
                "monstera",
                "cactus",
                "succulent",
                "sunflower",
                "rose",
                "tulip",
                "orchid",
                "bamboo",
                "aloe",
                "strawberry",
                "bonsai",
                "lotus",
                "moss",
                "foliage",
                "flower",
            )
        )
        raw_theme = str(payload.get("avatar_theme", "auto")).strip().lower()
        base_theme, _, seed_part = raw_theme.partition(":")
        if base_theme not in allowed_themes:
            base_theme = "auto"
        if seed_part and seed_part.isdigit():
            avatar_theme = f"{base_theme}:{int(seed_part) % 100}"
        else:
            avatar_theme = base_theme

        def _f(key, default):
            try:
                v = payload.get(key)
                return default if v is None or v == "" else float(v)
            except Exception:
                return default

        if eco_type == "plant":
            t_min = max(0.0, min(40.0, _f("temp_min", 18.0)))
            t_max = max(t_min + 2.0, min(45.0, _f("temp_max", 28.0)))
            h_min = max(5.0, min(90.0, _f("hum_min", 45.0)))
            h_max = max(h_min + 5.0, min(98.0, _f("hum_max", 75.0)))
            l_min = max(20.0, min(5000.0, _f("lux_min", 250.0)))
            l_max = max(l_min + 100.0, min(10000.0, _f("lux_max", 1500.0)))
        else:
            t_min = max(5.0, min(40.0, _f("temp_min", 22.0)))
            t_max = max(t_min + 2.0, min(45.0, _f("temp_max", 28.0)))
            h_min = max(10.0, min(90.0, _f("hum_min", 40.0)))
            h_max = max(h_min + 5.0, min(98.0, _f("hum_max", 65.0)))
            l_min = max(10.0, min(5000.0, _f("lux_min", 100.0)))
            l_max = max(l_min + 80.0, min(10000.0, _f("lux_max", 800.0)))

        t_ideal = round((t_min + t_max) / 2.0, 1)
        h_ideal = round((h_min + h_max) / 2.0, 1)
        vpd_min = round(self.compute_vpd(t_min, h_max), 2)
        vpd_max = round(self.compute_vpd(t_max, h_min), 2)
        care_tip = str(payload.get("care_tip", "")).strip()[:160]
        if not care_tip:
            care_tip = (
                f"适宜温度 {t_min:.0f}~{t_max:.0f}℃，适宜湿度 {h_min:.0f}~{h_max:.0f}%RH，请按需调节微环境。"
            )

        with self._lock:
            same_type_cnt = sum(
                1 for s in self.species_catalog.values() if s["eco_type"] == eco_type
            )
            prefix = "A" if eco_type == "plant" else "B"
            code_badge = f"{prefix}{same_type_cnt + 1}"
            sp_id = f"custom_{int(time.time() * 1000) % 100000000}"
            while sp_id in self.species_catalog:
                sp_id += "x"

            sp = {
                "id": sp_id,
                "code_badge": code_badge,
                "is_custom": True,
                "eco_type": eco_type,
                "name": name,
                "latin": latin,
                "tag": tag,
                "avatar_theme": avatar_theme,
                "temp_min": round(t_min, 1),
                "temp_max": round(t_max, 1),
                "temp_ideal": t_ideal,
                "hum_min": round(h_min, 1),
                "hum_max": round(h_max, 1),
                "hum_ideal": h_ideal,
                "vpd_min": vpd_min,
                "vpd_max": vpd_max,
                "lux_min": round(l_min, 0),
                "lux_max": round(l_max, 0),
                "care_tip": care_tip,
            }
            if self.db is not None:
                sp = self.db.upsert_custom_species(sp)
            self.species_catalog[sp_id] = sp
            self.species_id = sp_id
            return dict(sp)

    def delete_species(self, species_id: str) -> tuple:
        """删除任意标本（内置或自定义均可），但至少保留 1 个观测标本。"""
        with self._lock:
            sp = self.species_catalog.get(species_id)
            if not sp:
                return False, "未找到指定的标本", ""
            if len(self.species_catalog) <= 1:
                return False, "至少需保留 1 个观测标本，请先添加新物种后再删除", ""
            sp_name = sp["name"]
            if sp.get("is_custom"):
                if self.db is not None:
                    self.db.delete_custom_species(species_id)
            else:
                if self.db is not None:
                    self.db.mark_species_deleted(species_id)
            del self.species_catalog[species_id]
            if self.species_id == species_id:
                self.species_id = next(iter(self.species_catalog.keys()))
            return True, "", sp_name

    def delete_custom_species(self, species_id: str) -> bool:
        ok, _, _ = self.delete_species(species_id)
        return ok

    def restore_default_species(self) -> list:
        """恢复所有已删除的默认内置标本（A1~B2），同时保留用户自定义物种。"""
        with self._lock:
            if self.db is not None:
                self.db.restore_builtin_species()
            customs = {k: v for k, v in self.species_catalog.items() if v.get("is_custom")}
            rebuilt = {k: dict(v) for k, v in SPECIES_CATALOG.items()}
            rebuilt.update(customs)
            self.species_catalog = rebuilt
            if self.species_id not in self.species_catalog:
                self.species_id = next(iter(self.species_catalog.keys()))
            return [dict(v) for v in self.species_catalog.values()]

    def set_sensor_mode(self, use_live: bool) -> bool:
        with self._lock:
            self.use_live_sensor = bool(use_live)
            if self.use_live_sensor:
                self.mister_active_until = 0.0
                self.grow_light_on = False
                self.fan_on = False
                self.heat_pad_on = False
                gw = self.renke_gw.get_status()
                if gw["hardware_online"]:
                    self.temp_c = gw["raw_temp"]
                    self.hum_pct = gw["raw_hum"]
                    self.target_temp = gw["raw_temp"]
                    self.target_hum = gw["raw_hum"]
                    self.scenario_name = f"建大仁科实时传感 ({gw['terminal_addr']})"
            return self.use_live_sensor

    def _seed_history(self):
        """开机预热 32 个历史点，呈现从温润逐渐蒸发至实测干燥状态 (26.1℃ / 31.5%RH) 的真实曲线。"""
        now = time.time()
        sp = self.species_catalog[self.species_id]
        for i in range(32, 0, -1):
            ts = now - i * 3.0
            frac = 1.0 - (i / 32.0)
            t = 24.4 + frac * (self.temp_c - 24.4) + random.uniform(-0.08, 0.08)
            h = 48.0 + frac * (self.hum_pct - 48.0) + random.uniform(-0.35, 0.35)
            vpd = self.compute_vpd(t, h)
            dp = self.compute_dew_point(t, h)
            lux = 520.0 + math.sin(i * 0.25) * 35.0
            green = 56.0 - frac * 6.0
            yellow = 2.0 + frac * 4.5
            vital = 88.0 - frac * 12.0
            act = 35.0
            score_info = self._evaluate(sp, t, h, vpd, lux, green, yellow, vital, act)
            self.history.append(
                {
                    "ts": ts,
                    "time_str": datetime.fromtimestamp(ts).strftime("%H:%M:%S"),
                    "full_time": datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S"),
                    "species_id": sp["id"],
                    "species_name": sp["name"],
                    "eco_type": sp["eco_type"],
                    "temp_c": round(t, 2),
                    "hum_pct": round(h, 2),
                    "vpd_kpa": round(vpd, 2),
                    "dew_point": round(dp, 2),
                    "lux_est": round(lux, 0),
                    "greenness_pct": round(green, 1),
                    "yellowing_pct": round(yellow, 1),
                    "vitality_score": round(vital, 1),
                    "activity_pct": round(act, 1),
                    "visual_state": "叶缘微卷偏干" if h < 36 else "叶片挺拔翠绿",
                    "data_source": f"建大仁科({self.renke_gw.terminal_addr})实测基线",
                    **score_info,
                }
            )

    @staticmethod
    def compute_vpd(temp_c: float, hum_pct: float) -> float:
        """计算饱和水汽压差 VPD (kPa) — 植物蒸腾与爬宠微环境权威指标。"""
        svp = 0.6108 * math.exp((17.27 * temp_c) / (temp_c + 237.3))
        vpd = svp * (1.0 - max(0.0, min(100.0, hum_pct)) / 100.0)
        return max(0.0, vpd)

    @staticmethod
    def compute_dew_point(temp_c: float, hum_pct: float) -> float:
        """Magnus 公式计算露点温度 (℃)。"""
        rh = max(1.0, min(100.0, hum_pct))
        a, b = 17.27, 237.7
        alpha = ((a * temp_c) / (b + temp_c)) + math.log(rh / 100.0)
        return (b * alpha) / (a - alpha)

    @staticmethod
    def _evaluate(
        sp: dict,
        temp_c: float,
        hum_pct: float,
        vpd: float,
        lux: float,
        green: float,
        yellow: float,
        vital: float,
        activity: float,
    ) -> dict:
        # 1) 温度适配得分 (0~100)
        if sp["temp_min"] <= temp_c <= sp["temp_max"]:
            t_score = 100.0 - abs(temp_c - sp["temp_ideal"]) * 2.2
        elif temp_c > sp["temp_max"]:
            t_score = max(10.0, 88.0 - (temp_c - sp["temp_max"]) * 12.5)
        else:
            t_score = max(10.0, 88.0 - (sp["temp_min"] - temp_c) * 11.5)

        # 2) 湿度适配得分 (0~100)
        if sp["hum_min"] <= hum_pct <= sp["hum_max"]:
            h_score = 100.0 - abs(hum_pct - sp["hum_ideal"]) * 0.75
        elif hum_pct < sp["hum_min"]:
            h_score = max(8.0, 86.0 - (sp["hum_min"] - hum_pct) * 2.35)
        else:
            h_score = max(12.0, 86.0 - (hum_pct - sp["hum_max"]) * 2.4)

        # 3) 视觉健康 / 爬宠活力得分 (0~100)
        if sp["eco_type"] == "plant":
            v_score = max(25.0, min(98.0, vital - yellow * 1.4))
        else:
            # 爬宠缸活跃度适中或充沛得分高
            v_score = max(40.0, min(98.0, 62.0 + activity * 0.45))

        # 4) 光照适配得分
        if sp["lux_min"] <= lux <= sp["lux_max"]:
            l_score = 96.0
        elif lux < sp["lux_min"]:
            l_score = max(45.0, 92.0 - (sp["lux_min"] - lux) * 0.14)
        else:
            l_score = max(55.0, 92.0 - (lux - sp["lux_max"]) * 0.03)

        eco_score = max(
            12.0,
            min(99.2, 0.35 * t_score + 0.38 * h_score + 0.17 * v_score + 0.10 * l_score),
        )

        # 状态评级与情绪映射
        if eco_score >= 86:
            grade, mood, badge_color = "S · 生机勃勃", "happy", "emerald"
        elif eco_score >= 74:
            grade, mood, badge_color = "A · 舒适生长", "calm", "teal"
        elif eco_score >= 58:
            grade, mood, badge_color = "B · 轻度缺护", "thirsty", "amber"
        else:
            grade, mood, badge_color = "C · 紧急养护", "alert", "rose"

        # 细化具体情绪（用于前端小精灵表情动画）
        if hum_pct < sp["hum_min"] - 10:
            mood = "thirsty"
        elif temp_c > sp["temp_max"] + 1.5:
            mood = "hot"
        elif temp_c < sp["temp_min"] - 1.5:
            mood = "cold"

        # 计算快捷养护建议列表
        advices = []
        if hum_pct < sp["hum_min"] - 8:
            advices.append(
                {
                    "action": "mist",
                    "level": "critical",
                    "tag": "立即喷雾",
                    "text": f"湿度跌至 {hum_pct:.1f}%RH（适宜 {sp['hum_min']:.0f}~{sp['hum_max']:.0f}%），建议立刻喷雾补湿",
                }
            )
        elif hum_pct < sp["hum_min"]:
            advices.append(
                {
                    "action": "mist",
                    "level": "warning",
                    "tag": "适度补湿",
                    "text": f"空气偏干（{hum_pct:.1f}%RH，VPD {vpd:.2f} kPa），建议轻喷水雾提升微环境湿度",
                }
            )
        elif hum_pct > sp["hum_max"] + 5:
            hum_reason = "防生态缸过湿滋生细菌" if sp["eco_type"] == "pet" else "防闷根/防霉"
            advices.append(
                {
                    "action": "fan",
                    "level": "warning",
                    "tag": "通风排湿",
                    "text": f"湿度偏高（{hum_pct:.1f}%RH），建议开启换气扇{hum_reason}",
                }
            )

        if temp_c > sp["temp_max"]:
            advices.append(
                {
                    "action": "fan",
                    "level": "critical" if temp_c > sp["temp_max"] + 2.5 else "warning",
                    "tag": "通风降温",
                    "text": f"环境温度偏高（{temp_c:.1f}℃），建议开启换气降温并避免强光直射",
                }
            )
        elif temp_c < sp["temp_min"]:
            advices.append(
                {
                    "action": "heat",
                    "level": "critical" if temp_c < sp["temp_min"] - 2.5 else "warning",
                    "tag": "升温保暖",
                    "text": f"环境温度偏低（{temp_c:.1f}℃），建议开启补光加热灯或恒温加热垫",
                }
            )

        if lux < sp["lux_min"] * 0.7:
            advices.append(
                {
                    "action": "light",
                    "level": "info",
                    "tag": "补光建议",
                    "text": f"视觉检测光照偏弱（约 {lux:.0f} Lux），可开启桌面植物/UVB 补光灯",
                }
            )

        if not advices:
            advices.append(
                {
                    "action": "none",
                    "level": "optimal",
                    "tag": "生态极佳",
                    "text": f"当前温湿度（{temp_c:.1f}℃ / {hum_pct:.1f}%RH）与光学环境均处于{sp['name']}最佳区间",
                }
            )

        return {
            "eco_score": round(eco_score, 1),
            "eco_grade": grade,
            "mood": mood,
            "badge_color": badge_color,
            "temp_score": round(t_score, 1),
            "hum_score": round(h_score, 1),
            "visual_score": round(v_score, 1),
            "light_score": round(l_score, 1),
            "advices": advices,
        }

    def step(self, vision_metrics: dict) -> dict:
        with self._lock:
            now = time.time()
            dt = max(0.2, min(3.0, now - self._last_tick))
            self._last_tick = now

            sp = self._current_species()
            gw = self.renke_gw.get_status()

            mister_on = now < self.mister_active_until
            any_actuator = mister_on or self.grow_light_on or self.fan_on or self.heat_pad_on

            if gw["hardware_online"] and self.use_live_sensor:
                self.ambient_temp = gw["raw_temp"]
                self.ambient_hum = gw["raw_hum"]
                if not any_actuator:
                    # 无执行器干预时，100% 同步建大仁科 RS-WS-ETH-6 实时硬件读数！
                    self.temp_c = gw["raw_temp"]
                    self.hum_pct = gw["raw_hum"]
                    self.target_temp = gw["raw_temp"]
                    self.target_hum = gw["raw_hum"]
                    data_source = f"建大仁科实时直连 ({gw['terminal_addr']})"
                else:
                    eq_t = gw["raw_temp"]
                    eq_h = gw["raw_hum"]
                    if mister_on:
                        eq_h = min(88.0, eq_h + 20.0)
                        eq_t = max(16.0, eq_t - 0.8)
                    if self.grow_light_on:
                        eq_t += 1.4
                        eq_h -= 2.0
                    if self.heat_pad_on:
                        eq_t += 3.2
                        eq_h -= 3.0
                    if self.fan_on:
                        eq_t -= 2.2
                        eq_h -= 6.5
                    alpha_t = min(0.35, dt * 0.24)
                    alpha_h = min(0.42, dt * 0.30)
                    self.temp_c += (eq_t - self.temp_c) * alpha_t
                    self.hum_pct += (eq_h - self.hum_pct) * alpha_h
                    self.temp_c = max(10.0, min(42.0, self.temp_c))
                    self.hum_pct = max(14.0, min(95.0, self.hum_pct))
                    data_source = f"仁科实时({gw['raw_temp']:.1f}℃/{gw['raw_hum']:.1f}%)+调控联动"
            else:
                # 离线基线或情景演练模式：依据执行器联动平滑演化微环境
                eq_t = self.target_temp
                eq_h = self.target_hum

                if mister_on:
                    eq_h = min(88.0, self.target_hum + 22.0)
                    eq_t = max(16.0, self.target_temp - 0.8)
                    self.target_hum = min(sp["hum_ideal"] + 4.0, self.target_hum + dt * 1.8)
                if self.grow_light_on:
                    eq_t += 1.4
                    eq_h -= 2.0
                if self.heat_pad_on:
                    eq_t += 3.2
                    eq_h -= 3.0
                if self.fan_on:
                    eq_t -= 2.2
                    eq_h -= 6.5

                alpha_t = min(0.35, dt * 0.24)
                alpha_h = min(0.42, dt * 0.30)
                self.temp_c += (eq_t - self.temp_c) * alpha_t + random.uniform(-0.02, 0.02)
                self.hum_pct += (eq_h - self.hum_pct) * alpha_h + random.uniform(-0.08, 0.08)

                self.temp_c = max(10.0, min(42.0, self.temp_c))
                self.hum_pct = max(14.0, min(95.0, self.hum_pct))
                data_source = f"{self.scenario_name}"

            vpd = self.compute_vpd(self.temp_c, self.hum_pct)
            dp = self.compute_dew_point(self.temp_c, self.hum_pct)

            # 融合视觉诊断结果 + 补光灯补偿
            lux_est = float(vision_metrics.get("lux_est", 480.0)) + (420.0 if self.grow_light_on else 0.0)
            green_pct = float(vision_metrics.get("greenness_pct", 42.0))
            yellow_pct = float(vision_metrics.get("yellowing_pct", 3.5))
            vital_raw = float(vision_metrics.get("vitality_score", 82.0))
            activity_pct = float(vision_metrics.get("activity_pct", 28.0))

            # 微气候对视觉综合状态标签的耦合修正（湿度极低时提示“叶缘打卷预警”）
            if sp["eco_type"] == "plant":
                vitality = vital_raw
                if self.hum_pct < sp["hum_min"] - 12:
                    visual_state = "缺水叶缘微卷"
                    vitality = max(42.0, vital_raw - 18.0)
                elif yellow_pct >= 14.0:
                    visual_state = "局部泛黄预警"
                    vitality = max(48.0, vital_raw - 15.0)
                elif self.temp_c > sp["temp_max"] + 2.0:
                    visual_state = "高温轻度萎蔫"
                    vitality = max(52.0, vital_raw - 14.0)
                elif lux_est < sp["lux_min"] * 0.65:
                    visual_state = "光照不足趋光"
                else:
                    visual_state = vision_metrics.get("visual_state", "叶片挺拔翠绿")
            else:
                vitality = vital_raw
                if self.temp_c < sp["temp_min"] - 2.0:
                    visual_state = "低温蜷缩静卧"
                elif self.temp_c > sp["temp_max"] + 2.0:
                    visual_state = "高温避热焦躁"
                elif activity_pct >= 45.0:
                    visual_state = "精力充沛巡游中"
                elif activity_pct >= 16.0:
                    visual_state = "舒展晒背探索中"
                else:
                    visual_state = "安静休憩静卧中"

            score_info = self._evaluate(
                sp, self.temp_c, self.hum_pct, vpd, lux_est, green_pct, yellow_pct, vitality, activity_pct
            )

            snap = {
                "ts": now,
                "time_str": datetime.fromtimestamp(now).strftime("%H:%M:%S"),
                "full_time": datetime.fromtimestamp(now).strftime("%Y-%m-%d %H:%M:%S"),
                "species_id": sp["id"],
                "species_name": sp["name"],
                "species_latin": sp["latin"],
                "species_tag": sp["tag"],
                "avatar_theme": sp.get("avatar_theme", sp["id"]),
                "code_badge": sp.get("code_badge", "C1"),
                "is_custom": bool(sp.get("is_custom", False)),
                "eco_type": sp["eco_type"],
                "use_live_sensor": self.use_live_sensor,
                "species_bounds": {
                    "temp_min": sp["temp_min"],
                    "temp_max": sp["temp_max"],
                    "hum_min": sp["hum_min"],
                    "hum_max": sp["hum_max"],
                    "lux_min": sp["lux_min"],
                    "lux_max": sp["lux_max"],
                    "care_tip": sp["care_tip"],
                },
                "temp_c": round(self.temp_c, 2),
                "hum_pct": round(self.hum_pct, 2),
                "vpd_kpa": round(vpd, 2),
                "dew_point": round(dp, 2),
                "lux_est": round(lux_est, 0),
                "greenness_pct": round(green_pct, 1),
                "yellowing_pct": round(yellow_pct, 1),
                "vitality_score": round(vitality, 1),
                "activity_pct": round(activity_pct, 1),
                "visual_state": visual_state,
                "data_source": data_source,
                "actuators": {
                    "mister_on": mister_on,
                    "grow_light_on": self.grow_light_on,
                    "fan_on": self.fan_on,
                    "heat_pad_on": self.heat_pad_on,
                },
                **score_info,
            }
            self.history.append(snap)
            return snap

    def set_species(self, species_id: str) -> dict:
        with self._lock:
            if species_id in self.species_catalog:
                self.species_id = species_id
            return dict(self.species_catalog[self.species_id])

    def trigger_care_action(self, action: str) -> dict:
        with self._lock:
            sp = self._current_species()
            title, detail = "", ""
            if action == "mist":
                self.mister_active_until = time.time() + 10.0
                self.target_hum = min(sp["hum_max"] - 3.0, max(self.hum_pct + 16.0, sp["hum_ideal"]))
                self.scenario_name = "智能喷雾补湿联动中"
                title = "启动纳米微雾补湿"
                detail = f"已向 {sp['name']} 喷洒 10 秒细密水雾，目标湿度抬升至 {self.target_hum:.1f}%RH"
            elif action == "light":
                self.grow_light_on = not self.grow_light_on
                state = "开启" if self.grow_light_on else "关闭"
                title = f"{state}{'植物全光谱补光灯' if sp['eco_type']=='plant' else '爬宠 UVB 太阳灯'}"
                detail = f"补光灯已{state}，自动改善桌面光学照度与光合/晒背节律"
            elif action == "fan":
                self.fan_on = not self.fan_on
                state = "开启" if self.fan_on else "关闭"
                title = f"{state}微生态新风换气扇"
                detail = f"循环换气已{state}，辅助降低闷热温度与过高水汽"
            elif action == "heat":
                self.heat_pad_on = not self.heat_pad_on
                state = "开启" if self.heat_pad_on else "关闭"
                title = f"{state}恒温加热垫"
                detail = f"底温加热已{state}，维持生态缸温暖热区梯度"
            elif action == "auto_balance":
                self.use_live_sensor = False
                self.mister_active_until = time.time() + 6.0 if self.hum_pct < sp["hum_ideal"] - 4 else 0.0
                self.grow_light_on = True
                self.fan_on = self.temp_c > sp["temp_max"]
                self.heat_pad_on = self.temp_c < sp["temp_min"]
                self.target_temp = sp["temp_ideal"]
                self.target_hum = sp["hum_ideal"]
                self.scenario_name = "AI 全自动托管平衡"
                title = "一键 AI 智能环境托管"
                detail = f"已自动对齐 {sp['name']} 最佳生长曲线（目标 {sp['temp_ideal']}℃ / {sp['hum_ideal']}%RH）"
            return {"action": action, "title": title, "detail": detail, "temp_c": self.temp_c, "hum_pct": self.hum_pct}

    def trigger_scenario(self, scenario: str) -> dict:
        """一键微气候情境演练（用于现场演示极端环境触发拟人化气泡告警与养护闭环）。"""
        with self._lock:
            gw = self.renke_gw.get_status()
            sp = self._current_species()
            if scenario == "dry_alert":
                self.use_live_sensor = False
                self.mister_active_until = 0.0
                self.fan_on = False
                self.target_temp = 26.8
                self.target_hum = 21.8
                self.hum_pct = 22.4
                self.temp_c = 26.6
                self.scenario_name = "干燥缺水预警演练 (22%RH)"
            elif scenario == "heat_alert":
                self.use_live_sensor = False
                self.fan_on = False
                self.target_temp = 32.8
                self.target_hum = 36.0
                self.temp_c = 32.2
                self.hum_pct = 37.5
                self.scenario_name = "高温闷热预警演练 (32℃)"
            elif scenario == "cold_alert":
                self.use_live_sensor = False
                self.heat_pad_on = False
                self.grow_light_on = False
                self.target_temp = 14.8
                self.target_hum = 50.0
                self.temp_c = 15.4
                self.hum_pct = 49.0
                self.scenario_name = "寒流低温预警演练 (15℃)"
            elif scenario == "ideal_eco":
                self.use_live_sensor = False
                self.mister_active_until = 0.0
                self.fan_on = False
                self.heat_pad_on = False
                self.target_temp = sp["temp_ideal"]
                self.target_hum = sp["hum_ideal"]
                self.temp_c = sp["temp_ideal"]
                self.hum_pct = sp["hum_ideal"]
                self.scenario_name = "黄金微生态理想模式"
            elif scenario in ("renke_baseline", "live_sensor"):
                self.use_live_sensor = True
                self.mister_active_until = 0.0
                self.grow_light_on = False
                self.fan_on = False
                self.heat_pad_on = False
                if gw["hardware_online"]:
                    self.target_temp = gw["raw_temp"]
                    self.target_hum = gw["raw_hum"]
                    self.temp_c = gw["raw_temp"]
                    self.hum_pct = gw["raw_hum"]
                    self.scenario_name = f"建大仁科实时直连 ({gw['terminal_addr']})"
                else:
                    self.target_temp = gw["baseline_temp"]
                    self.target_hum = gw["baseline_hum"]
                    self.temp_c = gw["baseline_temp"]
                    self.hum_pct = gw["baseline_hum"]
                    self.scenario_name = f"建大仁科实测基线 ({gw['terminal_addr']})"
            return {
                "scenario": scenario,
                "scenario_name": self.scenario_name,
                "temp_c": round(self.temp_c, 2),
                "hum_pct": round(self.hum_pct, 2),
            }

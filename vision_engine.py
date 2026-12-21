"""
植语 · EcoBuddy — 拟人化 AI 桌面微生态管家（智慧绿植/爬宠缸养护系统）
海康威视 RTSP/ISAPI 视觉采集 + OpenCV 叶片/爬宠状态诊断 + 水印抽帧与延时 GIF 合成引擎 (vision_engine.py)
开发者：高安迪 | 班级：2025215112 | 学号：2025213502
"""

import base64
import io
import math
import os
import re
import socket
import threading
import time
import urllib.request
from datetime import datetime

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def _load_cn_font(size: int):
    candidates = [
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\simsun.ttc",
    ]
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


class HikvisionISAPIClient:
    """海康威视网络摄像机 ISAPI 双向控制与硬件健康遥测客户端。"""

    def __init__(self, ip: str = "192.168.1.64", user: str = "admin", pwd: str = "BUPT2026"):
        self.ip = ip
        self.user = user
        self.pwd = pwd
        pm = urllib.request.HTTPPasswordMgrWithDefaultRealm()
        pm.add_password(None, f"http://{ip}/", user, pwd)
        self.opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            urllib.request.HTTPDigestAuthHandler(pm),
        )

    def _get_xml(self, path: str, timeout: float = 2.5) -> str:
        req = urllib.request.Request(f"http://{self.ip}{path}", method="GET")
        with self.opener.open(req, timeout=timeout) as r:
            return r.read().decode("utf-8", errors="replace")

    def _put_xml(self, path: str, xml_body: str, timeout: float = 3.0) -> bool:
        req = urllib.request.Request(
            f"http://{self.ip}{path}",
            data=xml_body.encode("utf-8"),
            headers={"Content-Type": "application/xml"},
            method="PUT",
        )
        with self.opener.open(req, timeout=timeout) as r:
            return 200 <= r.status < 300

    @staticmethod
    def _tag(xml_str: str, tag: str, default: str = "") -> str:
        m = re.search(rf"<{tag}>([^<]*)</{tag}>", xml_str)
        return m.group(1).strip() if m else default

    def fetch_device_info(self) -> dict:
        try:
            xml = self._get_xml("/ISAPI/System/deviceInfo")
            return {
                "online": True,
                "ip": self.ip,
                "model": self._tag(xml, "model", "DS-2CD2225CV6-I"),
                "serial": self._tag(xml, "serialNumber", "FG9592853"),
                "mac": self._tag(xml, "macAddress", "74:3f:c2:e4:d9:6a"),
                "firmware": self._tag(xml, "firmwareVersion", "V5.8.4"),
                "encoder": self._tag(xml, "encoderVersion", "V7.3"),
            }
        except Exception as e:
            return {
                "online": False,
                "ip": self.ip,
                "model": "DS-2CD2225CV6-I (离线回退)",
                "serial": "FG9592853",
                "mac": "74:3f:c2:e4:d9:6a",
                "firmware": "V5.8.4",
                "encoder": "V7.3",
                "error": str(e),
            }

    def fetch_status(self) -> dict:
        try:
            t0 = time.time()
            xml = self._get_xml("/ISAPI/System/status")
            rtt_ms = (time.time() - t0) * 1000.0
            mem_used = float(self._tag(xml, "memoryUsage", "94"))
            mem_avail = float(self._tag(xml, "memoryAvailable", "2380"))
            mem_pct = round(mem_used / max(1.0, mem_used + mem_avail) * 100.0, 1)
            return {
                "online": True,
                "rtt_ms": round(rtt_ms, 1),
                "cpu_pct": int(self._tag(xml, "cpuUtilization", "20")),
                "mem_used_mb": round(mem_used, 1),
                "mem_avail_mb": round(mem_avail, 1),
                "mem_pct": mem_pct,
                "uptime_sec": int(self._tag(xml, "deviceUpTime", "0")),
                "device_time": self._tag(xml, "currentDeviceTime", ""),
            }
        except Exception:
            return {
                "online": False,
                "rtt_ms": 0.0,
                "cpu_pct": 0,
                "mem_used_mb": 0,
                "mem_avail_mb": 0,
                "mem_pct": 0.0,
                "uptime_sec": 0,
                "device_time": "",
            }

    def get_image_color(self) -> dict:
        try:
            xml = self._get_xml("/ISAPI/Image/channels/1/color")
            return {
                "brightness": int(self._tag(xml, "brightnessLevel", "50")),
                "contrast": int(self._tag(xml, "contrastLevel", "50")),
                "saturation": int(self._tag(xml, "saturationLevel", "50")),
            }
        except Exception:
            return {"brightness": 50, "contrast": 50, "saturation": 50}

    def set_image_color(self, brightness: int, contrast: int, saturation: int) -> bool:
        b = max(1, min(100, int(brightness)))
        c = max(1, min(100, int(contrast)))
        s = max(1, min(100, int(saturation)))
        xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Color version="2.0" xmlns="http://www.hikvision.com/ver20/XMLSchema">'
            f"<brightnessLevel>{b}</brightnessLevel>"
            f"<contrastLevel>{c}</contrastLevel>"
            f"<saturationLevel>{s}</saturationLevel>"
            "</Color>"
        )
        try:
            return self._put_xml("/ISAPI/Image/channels/1/color", xml)
        except Exception:
            return False

    def set_ircut_mode(self, mode: str) -> bool:
        if mode not in ("day", "night", "auto"):
            return False
        xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<IrcutFilter version="2.0" xmlns="http://www.hikvision.com/ver20/XMLSchema">'
            f"<IrcutFilterType>{mode}</IrcutFilterType>"
            "<nightToDayFilterLevel>4</nightToDayFilterLevel>"
            "<nightToDayFilterTime>5</nightToDayFilterTime>"
            "</IrcutFilter>"
        )
        try:
            return self._put_xml("/ISAPI/Image/channels/1/ircutFilter", xml)
        except Exception:
            return False

    def sync_time(self) -> bool:
        now_str = datetime.now().strftime("%Y-%m-%dT%H:%M:%S+08:00")
        xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Time version="2.0" xmlns="http://www.hikvision.com/ver20/XMLSchema">'
            "<timeMode>manual</timeMode>"
            f"<localTime>{now_str}</localTime>"
            "<timeZone>CST-8:00:00</timeZone>"
            "</Time>"
        )
        try:
            return self._put_xml("/ISAPI/System/time", xml)
        except Exception:
            return False

    def fetch_snapshot_bgr(self, channel: str = "102"):
        try:
            with self.opener.open(
                f"http://{self.ip}/ISAPI/Streaming/channels/{channel}/picture", timeout=2.5
            ) as r:
                raw = r.read()
            arr = np.frombuffer(raw, dtype=np.uint8)
            return cv2.imdecode(arr, cv2.IMREAD_COLOR)
        except Exception:
            return None


class EcoVisionEngine:
    """
    核心视觉引擎：
    1) 海康威视 RTSP (TCP) 实时低延迟解码 + ISAPI 快照容灾 + 离线生态演示画布兜底；
    2) OpenCV 叶片 HSV 绿意/黄化/挺拔度与光照 Lux 视觉诊断 + 爬宠帧差活跃度轨迹分析；
    3) 实时带高安迪姓名与温湿度水印的 MJPEG 视频流渲染；
    4) 定时水印抽帧保存 & 一键合成生长变化延时摄影 GIF。
    """

    def __init__(self, data_dir: str, cam_ip: str = "192.168.1.64", user: str = "admin", pwd: str = "BUPT2026"):
        self.data_dir = data_dir
        self.frames_dir = os.path.join(data_dir, "frames")
        self.gifs_dir = os.path.join(data_dir, "timelapse")
        os.makedirs(self.frames_dir, exist_ok=True)
        os.makedirs(self.gifs_dir, exist_ok=True)

        self.cam_ip = cam_ip
        self.user = user
        self.pwd = pwd
        self.isapi = HikvisionISAPIClient(cam_ip, user, pwd)

        self.stream_channel = "102"  # '102'=流畅子码流(640x360), '101'=高清1080P主码流
        self.show_cv_overlay = True
        self.show_hud_watermark = True
        self.eco_type = "plant"      # 'plant' or 'pet'
        self.force_demo_video = False

        self._lock = threading.RLock()
        self._running = False
        self._latest_raw_bgr = None
        self._latest_jpeg = None
        self._prev_gray = None
        self._motion_boxes = []
        self._plant_boxes = []

        self.stream_mode = "初始化中..."
        self.actual_fps = 0.0
        self.resolution = "640×360"
        self.camera_connected = False

        # 实时视觉诊断特征
        self.metrics = {
            "lux_est": 520.0,
            "color_temp_k": 5400,
            "greenness_pct": 46.5,
            "yellowing_pct": 3.2,
            "vitality_score": 86.0,
            "activity_pct": 24.0,
            "visual_state": "叶片挺拔翠绿",
            "leaf_region_count": 0,
            "motion_region_count": 0,
        }

        # 最新微气候上下文（供视频 HUD 水印叠加）
        self.overlay_ctx = {
            "species_name": "绿萝 · 小绿",
            "temp_c": 26.10,
            "hum_pct": 31.50,
            "vpd_kpa": 2.31,
            "eco_score": 76.0,
            "visual_state": "叶片挺拔翠绿",
        }

        # 硬件状态缓存（默认初值，由后台线程异步探测以免阻塞启动）
        self.device_info = {
            "online": False,
            "ip": cam_ip,
            "model": "DS-2CD2225CV6-I",
            "serial": "FG9592853",
            "mac": "74:3f:c2:e4:d9:6a",
            "firmware": "V5.8.4",
            "encoder": "V7.3",
        }
        self.device_status = {
            "online": False,
            "rtt_ms": 0.0,
            "cpu_pct": 0,
            "mem_used_mb": 0,
            "mem_avail_mb": 0,
            "mem_pct": 0.0,
            "uptime_sec": 0,
            "device_time": "",
        }
        self.color_cfg = {"brightness": 50, "contrast": 50, "saturation": 50}

        self._font_sm = _load_cn_font(15)
        self._font_md = _load_cn_font(18)
        self._font_xs = _load_cn_font(13)

    def start(self):
        if self._running:
            return
        self._running = True
        threading.Thread(target=self._capture_loop, daemon=True).start()
        threading.Thread(target=self._telemetry_poll_loop, daemon=True).start()

    def stop(self):
        self._running = False

    def update_overlay_context(self, ctx: dict):
        with self._lock:
            self.overlay_ctx.update(ctx)
            if "eco_type" in ctx:
                self.eco_type = ctx["eco_type"]

    def set_options(self, opts: dict):
        need_reopen = False
        with self._lock:
            if "stream_channel" in opts and opts["stream_channel"] in ("101", "102"):
                if opts["stream_channel"] != self.stream_channel:
                    self.stream_channel = opts["stream_channel"]
                    need_reopen = True
            if "show_cv_overlay" in opts:
                self.show_cv_overlay = bool(opts["show_cv_overlay"])
            if "show_hud_watermark" in opts:
                self.show_hud_watermark = bool(opts["show_hud_watermark"])
            if "force_demo_video" in opts:
                self.force_demo_video = bool(opts["force_demo_video"])
        if need_reopen:
            self._reopen_flag = True

    def _telemetry_poll_loop(self):
        info = self.isapi.fetch_device_info()
        color = self.isapi.get_image_color()
        with self._lock:
            self.device_info = info
            self.color_cfg = color
        while self._running:
            st = self.isapi.fetch_status()
            with self._lock:
                self.device_status = st
            time.sleep(5.0)

    def _render_demo_frame(self, t: float) -> np.ndarray:
        """离线无摄像头时的精致动态生态温室模拟画布（确保在任何电脑展示都不黑屏）。"""
        w, h = 640, 360
        img = np.zeros((h, w, 3), dtype=np.uint8)
        # 温暖玻璃房柔和背景渐变
        y_grid = np.linspace(0, 1, h).reshape(h, 1)
        img[:, :, 0] = (232 - 22 * y_grid).astype(np.uint8)
        img[:, :, 1] = (242 - 14 * y_grid).astype(np.uint8)
        img[:, :, 2] = (234 - 16 * y_grid).astype(np.uint8)

        # 绘制桌台与花盆
        cv2.rectangle(img, (0, 275), (w, h), (200, 212, 218), -1)
        pts_pot = np.array([[265, 295], [375, 295], [358, 225], [282, 225]], np.int32)
        cv2.fillPoly(img, [pts_pot], (120, 152, 186))
        cv2.ellipse(img, (320, 225), (38, 10), 0, 0, 360, (82, 108, 128), -1)

        # 摇曳的动态叶片（绿意盎然，OpenCV HSV 算法可直接识别！）
        sway = int(math.sin(t * 1.6) * 10)
        leaves = [
            ((320, 220), (265 + sway, 150), (46, 138, 72)),
            ((320, 220), (375 + sway, 148), (54, 154, 82)),
            ((320, 215), (318 + sway // 2, 118), (62, 168, 92)),
            ((320, 222), (240 + sway, 185), (42, 128, 68)),
            ((320, 222), (398 + sway, 182), (48, 142, 76)),
        ]
        for p0, p1, col in leaves:
            cv2.line(img, p0, p1, (45, 118, 60), 4, cv2.LINE_AA)
            cv2.ellipse(img, p1, (34, 18), int(math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))), 0, 360, col, -1, cv2.LINE_AA)
        return img

    def _analyze_frame(self, bgr: np.ndarray):
        """
        核心 OpenCV 实时视觉状态诊断算法：
        - 光学照度估算 (Lux) & 色温估算 (K)
        - 植物模式：HSV 绿色叶绿素分割 + 黄化区域占比 + Laplacian 清晰挺拔度
        - 爬宠模式：自适应帧间差分 + 运动连通域追踪 + 实时活跃度评分
        """
        small = cv2.resize(bgr, (320, 180))
        hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)

        # 1) 相对光照与色温估算
        v_mean = float(np.mean(hsv[:, :, 2]))
        lux_est = round(max(35.0, (v_mean / 255.0) ** 1.35 * 1450.0), 1)
        b_m, g_m, r_m = [float(np.mean(small[:, :, c])) for c in range(3)]
        rb_ratio = (r_m + 1.0) / (b_m + 1.0)
        color_temp_k = int(max(2800, min(7600, 6600 - (rb_ratio - 1.0) * 1800)))

        # 2) HSV 绿色健康叶片 vs 泛黄/枯萎区域分割
        green_mask = cv2.inRange(hsv, np.array([30, 38, 36]), np.array([95, 255, 255]))
        yellow_mask = cv2.inRange(hsv, np.array([13, 55, 55]), np.array([29, 255, 255]))
        kernel = np.ones((3, 3), np.uint8)
        green_mask = cv2.morphologyEx(green_mask, cv2.MORPH_OPEN, kernel)
        yellow_mask = cv2.morphologyEx(yellow_mask, cv2.MORPH_OPEN, kernel)

        total_px = float(small.shape[0] * small.shape[1])
        green_px = float(np.count_nonzero(green_mask))
        yellow_px = float(np.count_nonzero(yellow_mask))

        # 归一化绿意覆盖率（桌面远景盆栽占比 5%~35% 即对应健康绿意显示，映射到易读 0~100%）
        raw_green_ratio = (green_px / total_px) * 100.0
        greenness_pct = round(min(98.0, max(12.0, raw_green_ratio * 3.8 + 26.0)), 1)
        yellowing_pct = round(min(45.0, (yellow_px / max(green_px + yellow_px + 600.0, 1.0)) * 100.0), 1)

        # 提取最大叶片连通区域框（用于视频画面可视化叠加）
        cnts_g, _ = cv2.findContours(green_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        plant_boxes = []
        sx, sy = bgr.shape[1] / 320.0, bgr.shape[0] / 180.0
        for c in sorted(cnts_g, key=cv2.contourArea, reverse=True)[:3]:
            if cv2.contourArea(c) > 90:
                x, y, w, h = cv2.boundingRect(c)
                plant_boxes.append((int(x * sx), int(y * sy), int(w * sx), int(h * sy)))

        # 3) 纹理锐度/挺拔度评分
        lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        sharp_norm = min(100.0, 58.0 + math.log1p(lap_var) * 7.2)
        vitality = round(max(45.0, min(97.0, 0.55 * sharp_norm + 0.45 * greenness_pct - yellowing_pct * 0.8)), 1)

        # 4) 帧间差分运动检测（爬宠活跃度 & 画面动态感知）
        motion_boxes = []
        activity_pct = self.metrics.get("activity_pct", 20.0)
        if self._prev_gray is not None:
            diff = cv2.absdiff(self._prev_gray, gray)
            _, th = cv2.threshold(diff, 22, 255, cv2.THRESH_BINARY)
            th = cv2.dilate(th, kernel, iterations=2)
            m_ratio = float(np.count_nonzero(th)) / total_px * 100.0
            inst_act = min(100.0, m_ratio * 18.0)
            activity_pct = round(activity_pct * 0.72 + inst_act * 0.28, 1)

            cnts_m, _ = cv2.findContours(th, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for c in sorted(cnts_m, key=cv2.contourArea, reverse=True)[:3]:
                if cv2.contourArea(c) > 80:
                    x, y, w, h = cv2.boundingRect(c)
                    motion_boxes.append((int(x * sx), int(y * sy), int(w * sx), int(h * sy)))
        self._prev_gray = gray

        # 综合视觉状态初步标签
        if self.eco_type == "plant":
            if lux_est < 160:
                v_state = "光线偏暗待补光"
            elif yellowing_pct >= 16:
                v_state = "局部泛黄预警"
            elif greenness_pct >= 45:
                v_state = "叶片挺拔翠绿"
            else:
                v_state = "桌面环境稳定"
        else:
            if activity_pct >= 45:
                v_state = "精力充沛巡游中"
            elif activity_pct >= 14:
                v_state = "温和探索活动"
            else:
                v_state = "静卧晒背休憩"

        with self._lock:
            self._plant_boxes = plant_boxes
            self._motion_boxes = motion_boxes
            self.metrics = {
                "lux_est": lux_est,
                "color_temp_k": color_temp_k,
                "greenness_pct": greenness_pct,
                "yellowing_pct": yellowing_pct,
                "vitality_score": vitality,
                "activity_pct": activity_pct,
                "visual_state": v_state,
                "leaf_region_count": len(plant_boxes),
                "motion_region_count": len(motion_boxes),
            }

    def _annotate_frame(self, bgr: np.ndarray, for_timelapse: bool = False) -> np.ndarray:
        """在视频流或延时抽帧画面上绘制高颜值生态 HUD 水印与 CV 识别框（含高安迪 2025213502）。"""
        # 统一渲染到 960x540（清晰锐利且流量流畅）
        h0, w0 = bgr.shape[:2]
        target_w = 960 if w0 >= 960 else 768
        target_h = int(h0 * target_w / max(1, w0))
        canvas = cv2.resize(bgr, (target_w, target_h), interpolation=cv2.INTER_AREA)

        with self._lock:
            ctx = dict(self.overlay_ctx)
            m = dict(self.metrics)
            p_boxes = list(self._plant_boxes)
            m_boxes = list(self._motion_boxes)
            show_cv = self.show_cv_overlay
            show_hud = self.show_hud_watermark or for_timelapse
            eco_type = self.eco_type

        sx = target_w / max(1, w0)
        sy = target_h / max(1, h0)

        # 绘制 CV 诊断框（角标风格，干净高级）
        if show_cv and not for_timelapse:
            boxes = p_boxes if eco_type == "plant" else m_boxes
            box_color = (129, 185, 16) if eco_type == "plant" else (36, 158, 245)  # BGR Emerald / Amber
            for idx, (x, y, bw, bh) in enumerate(boxes):
                x1, y1 = int(x * sx), int(y * sy)
                x2, y2 = int((x + bw) * sx), int((y + bh) * sy)
                clen = max(10, min(22, (x2 - x1) // 4, (y2 - y1) // 4))
                # 四角精致折线
                for (px, py, dx, dy) in [
                    (x1, y1, 1, 1),
                    (x2, y1, -1, 1),
                    (x1, y2, 1, -1),
                    (x2, y2, -1, -1),
                ]:
                    cv2.line(canvas, (px, py), (px + dx * clen, py), box_color, 2, cv2.LINE_AA)
                    cv2.line(canvas, (px, py), (px, py + dy * clen), box_color, 2, cv2.LINE_AA)
                cv2.rectangle(canvas, (x1, y1), (x2, y2), box_color, 1, cv2.LINE_AA)

        if not show_hud:
            return canvas

        # 用 PIL 叠加清晰锐利的中文半透明玻璃条水印
        rgb = cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(rgb).convert("RGBA")
        overlay = Image.new("RGBA", pil_img.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)

        # 顶部精致身份条（满足指导书“感知画面子窗口展示高安迪姓名”）
        top_bar_h = 34
        draw.rounded_rectangle(
            [12, 10, target_w - 12, 10 + top_bar_h],
            radius=10,
            fill=(17, 38, 30, 178),
            outline=(110, 231, 183, 120),
            width=1,
        )
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        left_txt = f"植语·EcoBuddy | 高安迪 (2025213502) · {ctx.get('species_name', '')}"
        right_txt = f"LIVE · {now_str}"
        draw.text((24, 17), left_txt, font=self._font_sm, fill=(240, 253, 244, 255))
        bbox_r = draw.textbbox((0, 0), right_txt, font=self._font_xs)
        rw = bbox_r[2] - bbox_r[0]
        draw.text((target_w - 24 - rw, 19), right_txt, font=self._font_xs, fill=(167, 243, 208, 255))

        # 底部温湿度 + 视觉诊断微生态水印条（同时也是延时摄影核心数据水印！）
        bot_h = 38
        draw.rounded_rectangle(
            [12, target_h - bot_h - 10, target_w - 12, target_h - 10],
            radius=10,
            fill=(15, 23, 20, 185),
            outline=(255, 255, 255, 50),
            width=1,
        )
        t_val = ctx.get("temp_c", 26.1)
        h_val = ctx.get("hum_pct", 31.5)
        vpd = ctx.get("vpd_kpa", 2.3)
        score = ctx.get("eco_score", 78.0)
        v_state = ctx.get("visual_state", m["visual_state"])
        if eco_type == "plant":
            bot_txt = f"温度 {t_val:.1f}℃  |  湿度 {h_val:.1f}%RH  |  VPD {vpd:.2f} kPa  |  绿意 {m['greenness_pct']:.0f}%  |  {v_state}  |  适宜度 {score:.0f}"
        else:
            bot_txt = f"温度 {t_val:.1f}℃  |  湿度 {h_val:.1f}%RH  |  光照 {m['lux_est']:.0f}Lux  |  活跃度 {m['activity_pct']:.0f}%  |  {v_state}  |  适宜度 {score:.0f}"
        draw.text((24, target_h - bot_h - 1), bot_txt, font=self._font_sm, fill=(255, 255, 255, 245))

        composed = Image.alpha_composite(pil_img, overlay).convert("RGB")
        return cv2.cvtColor(np.array(composed), cv2.COLOR_RGB2BGR)

    def _probe_camera_port(self, port: int = 554, timeout: float = 0.35) -> bool:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(timeout)
        try:
            return s.connect_ex((self.cam_ip, port)) == 0
        except Exception:
            return False
        finally:
            try:
                s.close()
            except Exception:
                pass

    def _capture_loop(self):
        os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp|fflags;nobuffer|flags;low_delay"
        os.environ["OPENCV_FFMPEG_LOGLEVEL"] = "quiet"
        os.environ["OPENCV_LOG_LEVEL"] = "SILENT"
        cap = None
        self._reopen_flag = False
        last_analyze = 0.0
        last_render = 0.0
        last_probe_fail = 0.0
        fps_cnt = 0
        fps_t0 = time.time()

        while self._running:
            frame = None

            if not self.force_demo_video:
                now_c = time.time()
                if (cap is None or self._reopen_flag) and (self._reopen_flag or now_c - last_probe_fail >= 6.0):
                    if cap is not None:
                        cap.release()
                        cap = None
                    self._reopen_flag = False
                    if self._probe_camera_port(554, timeout=0.35):
                        ch = self.stream_channel
                        rtsp_url = f"rtsp://{self.user}:{self.pwd}@{self.cam_ip}:554/Streaming/Channels/{ch}"
                        c = cv2.VideoCapture(rtsp_url, cv2.CAP_FFMPEG)
                        c.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                        if c.isOpened():
                            ok, f0 = c.read()
                            if ok and f0 is not None:
                                cap = c
                                frame = f0
                                self.camera_connected = True
                                self.stream_mode = f"海康 RTSP 实时流 (CH{ch})"
                            else:
                                c.release()
                                last_probe_fail = time.time()
                        else:
                            last_probe_fail = time.time()
                    else:
                        last_probe_fail = time.time()

                if cap is not None and frame is None:
                    # 持续高速 grab() 排空解码缓冲，防止 H.265 参考帧积压丢包与 POC 报错
                    ok_g = cap.grab()
                    if not ok_g:
                        cap.release()
                        cap = None
                        last_probe_fail = time.time()
                    else:
                        now_g = time.time()
                        if now_g - last_render < 0.075:
                            continue
                        ok_r, f = cap.retrieve()
                        if ok_r and f is not None:
                            frame = f
                        else:
                            cap.release()
                            cap = None
                            last_probe_fail = time.time()

                # RTSP 不可用时，仅当 80 端口可达才尝试 ISAPI HTTP 快照容灾（避免单网口接传感器时阻塞）
                if frame is None and (time.time() - last_probe_fail >= 6.0):
                    if self._probe_camera_port(80, timeout=0.35):
                        snap = self.isapi.fetch_snapshot_bgr(self.stream_channel)
                        if snap is not None:
                            frame = snap
                            self.camera_connected = True
                            self.stream_mode = "海康 ISAPI 快照容灾流"
                            time.sleep(0.08)
                        else:
                            last_probe_fail = time.time()
                    else:
                        last_probe_fail = time.time()

            # 仍无真实硬件画面时，自动回退至平滑模拟生态画布
            if frame is None:
                self.camera_connected = False
                self.stream_mode = "离线桌面生态演示画布"
                frame = self._render_demo_frame(time.time())
                time.sleep(0.08)

            h0, w0 = frame.shape[:2]
            self.resolution = f"{w0}×{h0}"
            now = time.time()
            last_render = now

            # 每 0.5 秒做一次 OpenCV 视觉状态诊断（极低 CPU 占用）
            if now - last_analyze >= 0.5:
                self._analyze_frame(frame)
                last_analyze = now

            annotated = self._annotate_frame(frame, for_timelapse=False)
            ok_enc, buf = cv2.imencode(".jpg", annotated, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
            if ok_enc:
                with self._lock:
                    self._latest_raw_bgr = frame.copy()
                    self._latest_jpeg = buf.tobytes()

            fps_cnt += 1
            if now - fps_t0 >= 1.5:
                self.actual_fps = round(fps_cnt / (now - fps_t0), 1)
                fps_cnt = 0
                fps_t0 = now

        if cap is not None:
            cap.release()

    def get_latest_jpeg(self) -> bytes:
        with self._lock:
            if self._latest_jpeg is not None:
                return self._latest_jpeg
        demo = self._annotate_frame(self._render_demo_frame(time.time()))
        _, buf = cv2.imencode(".jpg", demo, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
        return buf.tobytes()

    def get_latest_base64_jpeg(self) -> str:
        """返回用于多模态大模型 VLM 分析的紧凑 Base64 图像。"""
        with self._lock:
            raw = self._latest_raw_bgr.copy() if self._latest_raw_bgr is not None else None
        if raw is None:
            raw = self._render_demo_frame(time.time())
        resized = cv2.resize(raw, (512, int(512 * raw.shape[0] / max(1, raw.shape[1]))))
        _, buf = cv2.imencode(".jpg", resized, [int(cv2.IMWRITE_JPEG_QUALITY), 75])
        return base64.b64encode(buf.tobytes()).decode("ascii")

    def capture_watermarked_frame(self, ctx: dict) -> str:
        """抽取当前实时画面并烧录温湿度与高安迪身份水印，保存至 frames 目录。"""
        self.update_overlay_context(ctx)
        with self._lock:
            raw = self._latest_raw_bgr.copy() if self._latest_raw_bgr is not None else None
        if raw is None:
            raw = self._render_demo_frame(time.time())
        watermarked = self._annotate_frame(raw, for_timelapse=True)
        fname = f"frame_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')[:19]}.jpg"
        out_path = os.path.join(self.frames_dir, fname)
        ok, enc = cv2.imencode(".jpg", watermarked, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
        if ok:
            with open(out_path, "wb") as f:
                f.write(enc.tobytes())
        return fname

    def synthesize_timelapse_gif(self, frame_records: list, fps: float = 3.0) -> dict:
        """
        将按时间顺序排列的水印抽帧一键合成为流畅的生长变化延时摄影 GIF！
        """
        if not frame_records:
            raise ValueError("暂无可用抽帧，请先采集至少 2 帧画面")

        # 按时间正序合成
        ordered = sorted(frame_records, key=lambda r: r["ts"])
        pil_frames = []
        temps, hums, scores = [], [], []

        for r in ordered:
            fp = os.path.join(self.frames_dir, r["filename"])
            if not os.path.exists(fp):
                continue
            im = Image.open(fp).convert("RGB")
            # 统一尺寸 640px 宽，既高清又控制 GIF 体积轻巧丝滑
            w, h = im.size
            nw = 640
            nh = int(h * nw / max(1, w))
            im = im.resize((nw, nh), Image.LANCZOS)
            # 转为自适应 256 色调色板以保证画质清晰、色彩还原佳
            pil_frames.append(im.convert("P", palette=Image.ADAPTIVE, colors=256))
            temps.append(r["temp_c"])
            hums.append(r["hum_pct"])
            scores.append(r["eco_score"])

        if len(pil_frames) < 2:
            raise ValueError("有效帧数不足 2 帧，请点击“立即抽帧”或等待定时抽帧累积")

        fps = max(1.0, min(12.0, float(fps)))
        duration_ms = int(round(1000.0 / fps))
        gif_name = f"growth_timelapse_{datetime.now().strftime('%Y%m%d_%H%M%S')}.gif"
        out_path = os.path.join(self.gifs_dir, gif_name)

        pil_frames[0].save(
            out_path,
            save_all=True,
            append_images=pil_frames[1:],
            duration=duration_ms,
            loop=0,
            optimize=True,
        )

        return {
            "filename": gif_name,
            "frame_count": len(pil_frames),
            "fps": fps,
            "duration_sec": round(len(pil_frames) / fps, 1),
            "temp_range": f"{min(temps):.1f}~{max(temps):.1f}℃",
            "hum_range": f"{min(hums):.1f}~{max(hums):.1f}%RH",
            "avg_score": round(sum(scores) / len(scores), 1),
        }

    def get_vision_state(self) -> dict:
        with self._lock:
            return {
                "camera_connected": self.camera_connected,
                "stream_mode": self.stream_mode,
                "stream_channel": self.stream_channel,
                "actual_fps": self.actual_fps,
                "resolution": self.resolution,
                "show_cv_overlay": self.show_cv_overlay,
                "show_hud_watermark": self.show_hud_watermark,
                "force_demo_video": self.force_demo_video,
                "metrics": dict(self.metrics),
                "device_info": dict(self.device_info),
                "device_status": dict(self.device_status),
                "color_cfg": dict(self.color_cfg),
            }

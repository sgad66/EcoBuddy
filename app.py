"""
植语 · EcoBuddy — 拟人化 AI 桌面微生态管家（智慧绿植/爬宠缸养护系统）
主服务入口 (app.py)：多线程 HTTP + MJPEG 视频流 + SSE 实时数据推送 + RESTful API
开发者：高安迪 | 班级：2025215112 | 学号：2025213502
"""

import json
import mimetypes
import os
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from ai_persona_engine import PERSONA_STYLES, EcoPersonaAIEngine
from database import EcoBuddyDB
from microclimate_engine import SPECIES_CATALOG, MicroclimateEngine, RenkeTCP2404Gateway
from vision_engine import EcoVisionEngine

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)


class EcoBuddyApp:
    def __init__(self):
        self.db = EcoBuddyDB(os.path.join(DATA_DIR, "ecobuddy.db"))
        self.renke_gw = RenkeTCP2404Gateway(listen_port=2404, terminal_addr="10089553")
        self.climate = MicroclimateEngine(self.renke_gw, db=self.db)
        self.vision = EcoVisionEngine(DATA_DIR, cam_ip="192.168.1.64", user="admin", pwd="BUPT2026")
        self.ai = EcoPersonaAIEngine()

        self._lock = threading.RLock()
        self.latest_snap = None
        self.latest_bubble = None
        self.auto_capture_enabled = True
        self.auto_capture_interval = 12  # 默认每 12 秒自动抽帧并烧录温湿度水印（便于演示延时摄影！）
        self._frame_count_cache = len(self.db.get_frames(limit=60))
        self._last_capture_ts = 0.0
        self._last_mood_bubble_ts = 0.0
        self._last_mood_key = ""
        self._running = False

    def start(self):
        self.renke_gw.start()
        self.vision.start()
        self._running = True

        # 初始执行一次采样与首条欢迎气泡
        time.sleep(0.4)
        self._tick_once(force_bubble=True)

        # 后台主控循环（每秒更新微气候、视觉融合、定时抽帧与情绪气泡监测）
        threading.Thread(target=self._main_loop, daemon=True).start()

    def _tick_once(self, force_bubble: bool = False):
        v_state = self.vision.get_vision_state()
        snap = self.climate.step(v_state["metrics"])
        self.vision.update_overlay_context(
            {
                "species_name": snap["species_name"],
                "eco_type": snap["eco_type"],
                "temp_c": snap["temp_c"],
                "hum_pct": snap["hum_pct"],
                "vpd_kpa": snap["vpd_kpa"],
                "eco_score": snap["eco_score"],
                "visual_state": snap["visual_state"],
            }
        )
        self.db.insert_telemetry(snap)

        now = time.time()
        mood_key = f"{snap['species_id']}:{snap['mood']}:{snap['visual_state']}"
        if force_bubble or (mood_key != self._last_mood_key and now - self._last_mood_bubble_ts > 8.0):
            bubble = self.ai.generate_status_bubble(snap, trigger="auto")
            dlg = self.db.insert_dialogue(
                role="buddy",
                species_name=snap["species_name"],
                persona_style=bubble["persona_style"],
                mood=bubble["mood"],
                message=bubble["message"],
                engine_type=bubble["engine_type"],
                temp_c=snap["temp_c"],
                hum_pct=snap["hum_pct"],
                visual_state=snap["visual_state"],
            )
            with self._lock:
                self.latest_bubble = dlg
            self._last_mood_key = mood_key
            self._last_mood_bubble_ts = now

        # 定时水印抽帧（自动积累延时摄影素材）
        if self.auto_capture_enabled and (now - self._last_capture_ts >= self.auto_capture_interval):
            # 最多自动保留 24 帧活跃轮转，避免磁盘无限膨胀
            existing = self.db.get_frames(limit=60)
            if len(existing) < 24:
                self.capture_frame(capture_type="auto", snap=snap)
            self._last_capture_ts = now

        with self._lock:
            self.latest_snap = snap

    def _main_loop(self):
        while self._running:
            try:
                self._tick_once(force_bubble=False)
            except Exception as e:
                print("[MainLoop Error]", e)
            time.sleep(1.2)

    def capture_frame(self, capture_type: str = "manual", snap: dict = None) -> dict:
        if snap is None:
            with self._lock:
                snap = self.latest_snap
        if snap is None:
            snap = self.climate.step(self.vision.get_vision_state()["metrics"])
        fname = self.vision.capture_watermarked_frame(snap)
        rec = self.db.insert_frame(
            filename=fname,
            species_id=snap["species_id"],
            species_name=snap["species_name"],
            temp_c=snap["temp_c"],
            hum_pct=snap["hum_pct"],
            vpd_kpa=snap["vpd_kpa"],
            eco_score=snap["eco_score"],
            visual_state=snap["visual_state"],
            capture_type=capture_type,
        )
        self._frame_count_cache = len(self.db.get_frames(limit=60))
        return rec

    def get_full_state(self) -> dict:
        with self._lock:
            snap = self.latest_snap
            bubble = self.latest_bubble
        return {
            "telemetry": snap,
            "bubble": bubble,
            "vision": self.vision.get_vision_state(),
            "renke": self.renke_gw.get_status(),
            "ai": self.ai.get_config(),
            "species_list": self.climate.get_all_species(),
            "auto_capture": {
                "enabled": self.auto_capture_enabled,
                "interval_sec": self.auto_capture_interval,
                "frame_count": self._frame_count_cache,
            },
            "meta": {
                "app_name": "植语 · EcoBuddy",
                "subtitle": "拟人化 AI 桌面微生态管家",
                "student_name": "高安迪",
                "student_id": "2025213502",
                "class_id": "2025215112",
            },
        }


APP = EcoBuddyApp()


class RobustHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False


class RequestHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def setup(self):
        super().setup()
        self.request.settimeout(12.0)

    def log_message(self, format, *args):
        pass  # 保持控制台简洁

    def _send_json(self, obj: dict, status: int = 200):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {}

    def _serve_file(self, path: str, download_name: str = ""):
        if not os.path.isfile(path):
            self.send_error(404, "File not found")
            return
        ctype, _ = mimetypes.guess_type(path)
        if not ctype:
            ctype = "application/octet-stream"
        with open(path, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        if path.endswith((".html", ".js", ".css")):
            self.send_header("Cache-Control", "no-cache, must-revalidate")
        if download_name:
            encoded = urllib.parse.quote(download_name)
            self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{encoded}")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        # 实时 MJPEG 视频流
        if path == "/api/video_feed":
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
            self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
            self.send_header("Connection", "close")
            self.end_headers()
            try:
                while APP._running:
                    jpg = APP.vision.get_latest_jpeg()
                    header = (
                        b"--frame\r\n"
                        b"Content-Type: image/jpeg\r\n"
                        b"Content-Length: " + str(len(jpg)).encode() + b"\r\n\r\n"
                    )
                    self.wfile.write(header + jpg + b"\r\n")
                    self.wfile.flush()
                    time.sleep(0.08)
            except Exception:
                pass
            return

        # 实时 SSE 推送流
        if path == "/api/stream":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "keep-alive")
            self.end_headers()
            try:
                while APP._running:
                    payload = json.dumps(APP.get_full_state(), ensure_ascii=False)
                    msg = f"data: {payload}\n\n".encode("utf-8")
                    self.wfile.write(msg)
                    self.wfile.flush()
                    time.sleep(1.0)
            except Exception:
                pass
            return

        if path == "/api/state":
            return self._send_json(APP.get_full_state())

        if path == "/api/catalog":
            return self._send_json(
                {
                    "species": APP.climate.get_all_species(),
                    "personas": list(PERSONA_STYLES.values()),
                }
            )

        if path == "/api/history":
            limit = int(qs.get("limit", ["90"])[0])
            return self._send_json(
                {
                    "records": APP.db.get_recent_telemetry(limit=limit),
                    "summary": APP.db.get_telemetry_summary(),
                }
            )

        if path == "/api/dialogues":
            return self._send_json({"dialogues": APP.db.get_dialogues(limit=30)})

        if path == "/api/care_logs":
            return self._send_json({"logs": APP.db.get_care_logs(limit=40)})

        if path == "/api/timelapse":
            return self._send_json(
                {
                    "frames": APP.db.get_frames(limit=60),
                    "gifs": APP.db.get_gifs(limit=20),
                    "auto_capture": {
                        "enabled": APP.auto_capture_enabled,
                        "interval_sec": APP.auto_capture_interval,
                    },
                }
            )

        if path == "/api/reports":
            return self._send_json({"reports": APP.db.get_reports(limit=10)})

        if path == "/api/export/csv":
            csv_txt = APP.db.export_telemetry_csv(limit=2000).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            fname = urllib.parse.quote("植语EcoBuddy_高安迪_微生态时序数据.csv")
            self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{fname}")
            self.send_header("Content-Length", str(len(csv_txt)))
            self.end_headers()
            self.wfile.write(csv_txt)
            return

        if path == "/api/export/report_md":
            reports = APP.db.get_reports(limit=1)
            if not reports:
                return self._send_json({"error": "暂无已生成的生长周报"}, 404)
            md_bytes = reports[0]["markdown_text"].encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/markdown; charset=utf-8")
            fname = urllib.parse.quote("植语EcoBuddy_高安迪_AI生长周报.md")
            self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{fname}")
            self.send_header("Content-Length", str(len(md_bytes)))
            self.end_headers()
            self.wfile.write(md_bytes)
            return

        # 媒体文件访问（抽帧 JPG / 合成 GIF）
        if path.startswith("/media/frames/"):
            fn = os.path.basename(path)
            return self._serve_file(os.path.join(DATA_DIR, "frames", fn))

        if path.startswith("/media/timelapse/"):
            fn = os.path.basename(path)
            dl = fn if qs.get("download", ["0"])[0] == "1" else ""
            return self._serve_file(os.path.join(DATA_DIR, "timelapse", fn), download_name=dl)

        # 静态资源路由
        if path == "/" or path == "/index.html":
            return self._serve_file(os.path.join(STATIC_DIR, "index.html"))
        rel = path.lstrip("/")
        safe = os.path.normpath(os.path.join(STATIC_DIR, rel))
        if safe.startswith(STATIC_DIR) and os.path.isfile(safe):
            return self._serve_file(safe)

        self.send_error(404, "Not Found")

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        body = self._read_json()

        # 切换物种（内置 + 用户自定义植物/小动物）
        if path == "/api/species":
            sp = APP.climate.set_species(body.get("species_id", ""))
            APP._tick_once(force_bubble=True)
            return self._send_json({"ok": True, "species": sp, "state": APP.get_full_state()})

        # 添加自定义植物或小动物（持久化到 SQLite 并立即切换）
        if path == "/api/species/custom":
            try:
                sp = APP.climate.add_custom_species(body)
                APP._tick_once(force_bubble=True)
                return self._send_json(
                    {
                        "ok": True,
                        "species": sp,
                        "species_list": APP.climate.get_all_species(),
                        "state": APP.get_full_state(),
                    }
                )
            except ValueError as e:
                return self._send_json({"ok": False, "error": str(e)}, 400)
            except Exception as e:
                return self._send_json({"ok": False, "error": f"创建失败：{e}"}, 500)

        # 删除指定标本（支持删除任意内置或自定义标本，至少保留 1 个）
        if path == "/api/species/delete":
            sid = str(body.get("species_id", "")).strip()
            ok, err, deleted_name = APP.climate.delete_species(sid)
            if not ok:
                return self._send_json({"ok": False, "error": err}, 400)
            APP._tick_once(force_bubble=True)
            return self._send_json(
                {
                    "ok": True,
                    "deleted_name": deleted_name,
                    "species_list": APP.climate.get_all_species(),
                    "state": APP.get_full_state(),
                }
            )

        # 恢复默认内置标本（A1~B2）
        if path == "/api/species/restore_defaults":
            sp_list = APP.climate.restore_default_species()
            APP._tick_once(force_bubble=True)
            return self._send_json(
                {
                    "ok": True,
                    "species_list": sp_list,
                    "state": APP.get_full_state(),
                }
            )

        # 切换传感器实时模式 / 情景演练模式
        if path == "/api/sensor/mode":
            use_live = APP.climate.set_sensor_mode(bool(body.get("use_live_sensor", True)))
            APP._tick_once(force_bubble=True)
            return self._send_json({"ok": True, "use_live_sensor": use_live, "state": APP.get_full_state()})

        # 一键养护互动动作（喷雾 / 补光灯 / 换气风扇 / 加热垫 / AI 全自动托管）
        if path == "/api/care":
            action = body.get("action", "mist")
            res = APP.climate.trigger_care_action(action)
            APP._tick_once(force_bubble=False)
            snap = APP.latest_snap
            APP.db.insert_care_log(action, res["title"], res["detail"], snap["temp_c"], snap["hum_pct"])
            bubble = APP.ai.generate_status_bubble(snap, trigger="care", care_action=action)
            dlg = APP.db.insert_dialogue(
                role="buddy",
                species_name=snap["species_name"],
                persona_style=bubble["persona_style"],
                mood=bubble["mood"],
                message=bubble["message"],
                engine_type=bubble["engine_type"],
                temp_c=snap["temp_c"],
                hum_pct=snap["hum_pct"],
                visual_state=snap["visual_state"],
            )
            with APP._lock:
                APP.latest_bubble = dlg
            return self._send_json({"ok": True, "care": res, "bubble": dlg, "state": APP.get_full_state()})

        # 微气候情境演练（模拟干燥 22%RH / 高温 / 低温 / 理想 / 仁科实测基线）
        if path == "/api/scenario":
            sc = body.get("scenario", "dry_alert")
            res = APP.climate.trigger_scenario(sc)
            APP._tick_once(force_bubble=True)
            return self._send_json({"ok": True, "scenario": res, "state": APP.get_full_state()})

        # 一键 AI 视觉体检（主动抓拍 + 多模态诊断 + 生成最新第一人称气泡）
        if path == "/api/diagnose":
            snap = APP.latest_snap
            b64 = APP.vision.get_latest_base64_jpeg()
            frame_rec = APP.capture_frame(capture_type="diagnose", snap=snap)
            bubble = APP.ai.generate_status_bubble(snap, b64_jpeg=b64, trigger="diagnose")
            dlg = APP.db.insert_dialogue(
                role="buddy",
                species_name=snap["species_name"],
                persona_style=bubble["persona_style"],
                mood=bubble["mood"],
                message=bubble["message"],
                engine_type=bubble["engine_type"],
                temp_c=snap["temp_c"],
                hum_pct=snap["hum_pct"],
                visual_state=snap["visual_state"],
            )
            with APP._lock:
                APP.latest_bubble = dlg
            return self._send_json({"ok": True, "bubble": dlg, "frame": frame_rec, "state": APP.get_full_state()})

        # 与植物/爬宠互动聊天
        if path == "/api/chat":
            user_msg = str(body.get("message", "")).strip()
            if not user_msg:
                return self._send_json({"ok": False, "error": "消息不能为空"}, 400)
            snap = APP.latest_snap
            APP.db.insert_dialogue(
                role="user",
                species_name=snap["species_name"],
                persona_style=APP.ai.persona_style,
                mood="normal",
                message=user_msg,
                engine_type="主人对话",
                temp_c=snap["temp_c"],
                hum_pct=snap["hum_pct"],
                visual_state=snap["visual_state"],
            )
            b64 = APP.vision.get_latest_base64_jpeg() if APP.ai.vlm_enabled else ""
            reply = APP.ai.reply_user_chat(user_msg, snap, b64_jpeg=b64)
            dlg = APP.db.insert_dialogue(
                role="buddy",
                species_name=snap["species_name"],
                persona_style=APP.ai.persona_style,
                mood=reply["mood"],
                message=reply["message"],
                engine_type=reply["engine_type"],
                temp_c=snap["temp_c"],
                hum_pct=snap["hum_pct"],
                visual_state=snap["visual_state"],
            )
            with APP._lock:
                APP.latest_bubble = dlg
            return self._send_json({"ok": True, "reply": dlg, "dialogues": APP.db.get_dialogues(limit=30)})

        # 立即手动抽帧（带温湿度与高安迪水印）
        if path == "/api/timelapse/capture":
            rec = APP.capture_frame(capture_type="manual")
            return self._send_json({"ok": True, "frame": rec, "frames": APP.db.get_frames(limit=60)})

        # 配置定时自动抽帧间隔
        if path == "/api/timelapse/config":
            if "enabled" in body:
                APP.auto_capture_enabled = bool(body["enabled"])
            if "interval_sec" in body:
                APP.auto_capture_interval = max(3, min(300, int(body["interval_sec"])))
            return self._send_json(
                {
                    "ok": True,
                    "enabled": APP.auto_capture_enabled,
                    "interval_sec": APP.auto_capture_interval,
                }
            )

        # 一键合成生长变化延时摄影 GIF
        if path == "/api/timelapse/synthesize":
            fps = float(body.get("fps", 3.0))
            max_frames = int(body.get("max_frames", 16))
            frames = APP.db.get_frames(limit=max_frames)
            # 若不足 3 帧，自动快速连拍补足至 4 帧确保一键合成必定成功流畅！
            while len(frames) < 4:
                APP.capture_frame(capture_type="auto")
                time.sleep(0.25)
                frames = APP.db.get_frames(limit=max_frames)
            try:
                gif_info = APP.vision.synthesize_timelapse_gif(frames, fps=fps)
                saved = APP.db.insert_gif(
                    filename=gif_info["filename"],
                    species_name=APP.latest_snap["species_name"],
                    frame_count=gif_info["frame_count"],
                    fps=gif_info["fps"],
                    duration_sec=gif_info["duration_sec"],
                    temp_range=gif_info["temp_range"],
                    hum_range=gif_info["hum_range"],
                    avg_score=gif_info["avg_score"],
                )
                return self._send_json({"ok": True, "gif": saved, "gifs": APP.db.get_gifs(limit=20)})
            except Exception as e:
                return self._send_json({"ok": False, "error": str(e)}, 400)

        # 一键生成 AI 生态生长周报
        if path == "/api/reports/generate":
            summary = APP.db.get_telemetry_summary()
            care_logs = APP.db.get_care_logs(limit=40)
            gifs = APP.db.get_gifs(limit=10)
            gen = APP.ai.generate_weekly_report(summary, APP.latest_snap, care_logs, gifs)
            saved = APP.db.insert_report(
                title=gen["title"],
                species_name=APP.latest_snap["species_name"],
                avg_score=gen["avg_score"],
                engine_type=gen["engine_type"],
                report_obj=gen["report"],
                markdown_text=gen["markdown"],
            )
            return self._send_json({"ok": True, "report": saved, "reports": APP.db.get_reports(limit=10)})

        # 配置 AI 人格 / 云端 VLM 大模型接口
        if path == "/api/ai/config":
            cfg = APP.ai.configure(body)
            APP._tick_once(force_bubble=True)
            return self._send_json({"ok": True, "ai": cfg, "state": APP.get_full_state()})

        # 配置视频选项（主/子码流、CV 识别框、水印开关、演示画布切换）
        if path == "/api/vision/options":
            APP.vision.set_options(body)
            return self._send_json({"ok": True, "vision": APP.vision.get_vision_state()})

        # 海康摄像机 ISAPI 硬件控制（亮度/对比度/饱和度、IR-Cut 日夜切换、一键校时）
        if path == "/api/camera/control":
            cmd = body.get("cmd", "")
            ok = False
            if cmd == "color":
                b = int(body.get("brightness", 50))
                c = int(body.get("contrast", 50))
                s = int(body.get("saturation", 50))
                ok = APP.vision.isapi.set_image_color(b, c, s)
                if ok:
                    APP.vision.color_cfg = {"brightness": b, "contrast": c, "saturation": s}
            elif cmd == "ircut":
                ok = APP.vision.isapi.set_ircut_mode(body.get("mode", "auto"))
            elif cmd == "sync_time":
                ok = APP.vision.isapi.sync_time()
            return self._send_json({"ok": ok, "vision": APP.vision.get_vision_state()})

        self.send_error(404, "API Not Found")


def main():
    port = int(os.environ.get("ECOBUDDY_PORT", "8088"))
    APP.start()
    server = RobustHTTPServer(("0.0.0.0", port), RequestHandler)
    print("=" * 64)
    print("  植语 · EcoBuddy — 拟人化 AI 桌面微生态管家已启动")
    print("  开发者：高安迪 | 班级：2025215112 | 学号：2025213502")
    print(f"  本地访问地址：http://127.0.0.1:{port}")
    print(f"  建大仁科 TCP 网关端口：2404（监听状态：{APP.renke_gw.listening}）")
    print(f"  海康摄像机地址：192.168.1.64（{APP.vision.device_info.get('model')}）")
    print("=" * 64)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n正在优雅退出植语 · EcoBuddy ...")
        APP._running = False
        APP.vision.stop()
        APP.renke_gw.stop()
        server.server_close()


if __name__ == "__main__":
    main()

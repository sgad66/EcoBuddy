"""
植语 · EcoBuddy — 拟人化 AI 桌面微生态管家（智慧绿植/爬宠缸养护系统）
数据持久层模块 (database.py)
开发者：高安迪 | 班级：2025215112 | 学号：2025213502
"""

import csv
import io
import json
import os
import sqlite3
import threading
import time
from datetime import datetime


class EcoBuddyDB:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._lock = threading.RLock()
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._init_schema()

    def _connect(self):
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self):
        with self._lock:
            conn = self._connect()
            try:
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS telemetry (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        ts REAL NOT NULL,
                        time_str TEXT NOT NULL,
                        species_id TEXT NOT NULL,
                        species_name TEXT NOT NULL,
                        eco_type TEXT NOT NULL,
                        temp_c REAL NOT NULL,
                        hum_pct REAL NOT NULL,
                        vpd_kpa REAL NOT NULL,
                        dew_point REAL NOT NULL,
                        lux_est REAL NOT NULL,
                        greenness_pct REAL NOT NULL,
                        yellowing_pct REAL NOT NULL,
                        vitality_score REAL NOT NULL,
                        activity_pct REAL NOT NULL,
                        eco_score REAL NOT NULL,
                        eco_grade TEXT NOT NULL,
                        visual_state TEXT NOT NULL,
                        data_source TEXT NOT NULL
                    );
                    CREATE INDEX IF NOT EXISTS idx_tel_ts ON telemetry(ts);

                    CREATE TABLE IF NOT EXISTS timelapse_frames (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        ts REAL NOT NULL,
                        time_str TEXT NOT NULL,
                        filename TEXT NOT NULL,
                        species_id TEXT NOT NULL,
                        species_name TEXT NOT NULL,
                        temp_c REAL NOT NULL,
                        hum_pct REAL NOT NULL,
                        vpd_kpa REAL NOT NULL,
                        eco_score REAL NOT NULL,
                        visual_state TEXT NOT NULL,
                        capture_type TEXT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS timelapse_gifs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        ts REAL NOT NULL,
                        time_str TEXT NOT NULL,
                        filename TEXT NOT NULL,
                        species_name TEXT NOT NULL,
                        frame_count INTEGER NOT NULL,
                        fps REAL NOT NULL,
                        duration_sec REAL NOT NULL,
                        temp_range TEXT NOT NULL,
                        hum_range TEXT NOT NULL,
                        avg_score REAL NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS dialogues (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        ts REAL NOT NULL,
                        time_str TEXT NOT NULL,
                        role TEXT NOT NULL,
                        species_name TEXT NOT NULL,
                        persona_style TEXT NOT NULL,
                        mood TEXT NOT NULL,
                        message TEXT NOT NULL,
                        engine_type TEXT NOT NULL,
                        temp_c REAL DEFAULT 0,
                        hum_pct REAL DEFAULT 0,
                        visual_state TEXT DEFAULT ''
                    );

                    CREATE TABLE IF NOT EXISTS care_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        ts REAL NOT NULL,
                        time_str TEXT NOT NULL,
                        action_type TEXT NOT NULL,
                        title TEXT NOT NULL,
                        detail TEXT NOT NULL,
                        temp_c REAL DEFAULT 0,
                        hum_pct REAL DEFAULT 0
                    );

                    CREATE TABLE IF NOT EXISTS weekly_reports (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        ts REAL NOT NULL,
                        time_str TEXT NOT NULL,
                        title TEXT NOT NULL,
                        species_name TEXT NOT NULL,
                        avg_score REAL NOT NULL,
                        engine_type TEXT NOT NULL,
                        report_json TEXT NOT NULL,
                        markdown_text TEXT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS custom_species (
                        id TEXT PRIMARY KEY,
                        eco_type TEXT NOT NULL,
                        name TEXT NOT NULL,
                        latin TEXT DEFAULT '',
                        tag TEXT DEFAULT '',
                        avatar_theme TEXT DEFAULT 'foliage',
                        code_badge TEXT DEFAULT 'C1',
                        temp_min REAL NOT NULL,
                        temp_max REAL NOT NULL,
                        temp_ideal REAL NOT NULL,
                        hum_min REAL NOT NULL,
                        hum_max REAL NOT NULL,
                        hum_ideal REAL NOT NULL,
                        vpd_min REAL NOT NULL,
                        vpd_max REAL NOT NULL,
                        lux_min REAL NOT NULL,
                        lux_max REAL NOT NULL,
                        care_tip TEXT DEFAULT '',
                        created_at TEXT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS deleted_species (
                        id TEXT PRIMARY KEY,
                        deleted_at TEXT NOT NULL
                    );
                    """
                )
                conn.commit()
            finally:
                conn.close()

    def insert_telemetry(self, rec: dict):
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    INSERT INTO telemetry (
                        ts, time_str, species_id, species_name, eco_type,
                        temp_c, hum_pct, vpd_kpa, dew_point, lux_est,
                        greenness_pct, yellowing_pct, vitality_score, activity_pct,
                        eco_score, eco_grade, visual_state, data_source
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        rec["ts"],
                        rec["full_time"],
                        rec["species_id"],
                        rec["species_name"],
                        rec["eco_type"],
                        rec["temp_c"],
                        rec["hum_pct"],
                        rec["vpd_kpa"],
                        rec["dew_point"],
                        rec["lux_est"],
                        rec["greenness_pct"],
                        rec["yellowing_pct"],
                        rec["vitality_score"],
                        rec["activity_pct"],
                        rec["eco_score"],
                        rec["eco_grade"],
                        rec["visual_state"],
                        rec["data_source"],
                    ),
                )
                conn.execute(
                    "DELETE FROM telemetry WHERE id NOT IN (SELECT id FROM telemetry ORDER BY id DESC LIMIT 5000)"
                )
                conn.commit()
            finally:
                conn.close()

    def get_recent_telemetry(self, limit: int = 120) -> list:
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT * FROM telemetry ORDER BY id DESC LIMIT ?", (limit,)
                ).fetchall()
                return [dict(r) for r in reversed(rows)]
            finally:
                conn.close()

    def get_telemetry_summary(self) -> dict:
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    """
                    SELECT
                        COUNT(*) AS total_points,
                        COALESCE(AVG(temp_c), 25.0) AS avg_temp,
                        COALESCE(MAX(temp_c), 25.0) AS max_temp,
                        COALESCE(MIN(temp_c), 25.0) AS min_temp,
                        COALESCE(AVG(hum_pct), 45.0) AS avg_hum,
                        COALESCE(MAX(hum_pct), 45.0) AS max_hum,
                        COALESCE(MIN(hum_pct), 45.0) AS min_hum,
                        COALESCE(AVG(vpd_kpa), 1.0) AS avg_vpd,
                        COALESCE(AVG(lux_est), 500.0) AS avg_lux,
                        COALESCE(AVG(greenness_pct), 45.0) AS avg_greenness,
                        COALESCE(AVG(vitality_score), 80.0) AS avg_vitality,
                        COALESCE(AVG(activity_pct), 30.0) AS avg_activity,
                        COALESCE(AVG(eco_score), 80.0) AS avg_score,
                        COALESCE(MIN(eco_score), 60.0) AS min_score,
                        COALESCE(MAX(eco_score), 95.0) AS max_score,
                        SUM(CASE WHEN eco_score >= 75 THEN 1 ELSE 0 END) AS optimal_points,
                        SUM(CASE WHEN eco_score < 58 THEN 1 ELSE 0 END) AS warn_points
                    FROM telemetry
                    """
                ).fetchone()
                frames_cnt = conn.execute("SELECT COUNT(*) FROM timelapse_frames").fetchone()[0]
                gifs_cnt = conn.execute("SELECT COUNT(*) FROM timelapse_gifs").fetchone()[0]
                care_cnt = conn.execute("SELECT COUNT(*) FROM care_logs").fetchone()[0]
                d = dict(row) if row else {}
                d["frame_count"] = frames_cnt
                d["gif_count"] = gifs_cnt
                d["care_count"] = care_cnt
                return d
            finally:
                conn.close()

    def insert_frame(
        self,
        filename: str,
        species_id: str,
        species_name: str,
        temp_c: float,
        hum_pct: float,
        vpd_kpa: float,
        eco_score: float,
        visual_state: str,
        capture_type: str = "auto",
    ) -> dict:
        ts = time.time()
        tstr = datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute(
                    """
                    INSERT INTO timelapse_frames (
                        ts, time_str, filename, species_id, species_name,
                        temp_c, hum_pct, vpd_kpa, eco_score, visual_state, capture_type
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        ts,
                        tstr,
                        filename,
                        species_id,
                        species_name,
                        round(temp_c, 2),
                        round(hum_pct, 2),
                        round(vpd_kpa, 2),
                        round(eco_score, 1),
                        visual_state,
                        capture_type,
                    ),
                )
                conn.commit()
                return {
                    "id": cur.lastrowid,
                    "ts": ts,
                    "time_str": tstr,
                    "filename": filename,
                    "species_name": species_name,
                    "temp_c": round(temp_c, 2),
                    "hum_pct": round(hum_pct, 2),
                    "vpd_kpa": round(vpd_kpa, 2),
                    "eco_score": round(eco_score, 1),
                    "visual_state": visual_state,
                    "capture_type": capture_type,
                }
            finally:
                conn.close()

    def get_frames(self, limit: int = 60) -> list:
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT * FROM timelapse_frames ORDER BY id DESC LIMIT ?", (limit,)
                ).fetchall()
                return [dict(r) for r in rows]
            finally:
                conn.close()

    def insert_gif(
        self,
        filename: str,
        species_name: str,
        frame_count: int,
        fps: float,
        duration_sec: float,
        temp_range: str,
        hum_range: str,
        avg_score: float,
    ) -> dict:
        ts = time.time()
        tstr = datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute(
                    """
                    INSERT INTO timelapse_gifs (
                        ts, time_str, filename, species_name, frame_count,
                        fps, duration_sec, temp_range, hum_range, avg_score
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        ts,
                        tstr,
                        filename,
                        species_name,
                        frame_count,
                        round(fps, 1),
                        round(duration_sec, 1),
                        temp_range,
                        hum_range,
                        round(avg_score, 1),
                    ),
                )
                conn.commit()
                return {
                    "id": cur.lastrowid,
                    "ts": ts,
                    "time_str": tstr,
                    "filename": filename,
                    "species_name": species_name,
                    "frame_count": frame_count,
                    "fps": round(fps, 1),
                    "duration_sec": round(duration_sec, 1),
                    "temp_range": temp_range,
                    "hum_range": hum_range,
                    "avg_score": round(avg_score, 1),
                }
            finally:
                conn.close()

    def get_gifs(self, limit: int = 20) -> list:
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT * FROM timelapse_gifs ORDER BY id DESC LIMIT ?", (limit,)
                ).fetchall()
                return [dict(r) for r in rows]
            finally:
                conn.close()

    def insert_dialogue(
        self,
        role: str,
        species_name: str,
        persona_style: str,
        mood: str,
        message: str,
        engine_type: str,
        temp_c: float = 0.0,
        hum_pct: float = 0.0,
        visual_state: str = "",
    ) -> dict:
        ts = time.time()
        tstr = datetime.fromtimestamp(ts).strftime("%H:%M:%S")
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute(
                    """
                    INSERT INTO dialogues (
                        ts, time_str, role, species_name, persona_style,
                        mood, message, engine_type, temp_c, hum_pct, visual_state
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        ts,
                        tstr,
                        role,
                        species_name,
                        persona_style,
                        mood,
                        message,
                        engine_type,
                        round(temp_c, 2),
                        round(hum_pct, 2),
                        visual_state,
                    ),
                )
                conn.commit()
                return {
                    "id": cur.lastrowid,
                    "ts": ts,
                    "time_str": tstr,
                    "role": role,
                    "species_name": species_name,
                    "persona_style": persona_style,
                    "mood": mood,
                    "message": message,
                    "engine_type": engine_type,
                    "temp_c": round(temp_c, 2),
                    "hum_pct": round(hum_pct, 2),
                    "visual_state": visual_state,
                }
            finally:
                conn.close()

    def get_dialogues(self, limit: int = 30) -> list:
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT * FROM dialogues ORDER BY id DESC LIMIT ?", (limit,)
                ).fetchall()
                return [dict(r) for r in reversed(rows)]
            finally:
                conn.close()

    def insert_care_log(
        self, action_type: str, title: str, detail: str, temp_c: float, hum_pct: float
    ) -> dict:
        ts = time.time()
        tstr = datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute(
                    """
                    INSERT INTO care_logs (ts, time_str, action_type, title, detail, temp_c, hum_pct)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (ts, tstr, action_type, title, detail, round(temp_c, 2), round(hum_pct, 2)),
                )
                conn.commit()
                return {
                    "id": cur.lastrowid,
                    "ts": ts,
                    "time_str": tstr,
                    "action_type": action_type,
                    "title": title,
                    "detail": detail,
                    "temp_c": round(temp_c, 2),
                    "hum_pct": round(hum_pct, 2),
                }
            finally:
                conn.close()

    def get_care_logs(self, limit: int = 40) -> list:
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT * FROM care_logs ORDER BY id DESC LIMIT ?", (limit,)
                ).fetchall()
                return [dict(r) for r in rows]
            finally:
                conn.close()

    def insert_report(
        self,
        title: str,
        species_name: str,
        avg_score: float,
        engine_type: str,
        report_obj: dict,
        markdown_text: str,
    ) -> dict:
        ts = time.time()
        tstr = datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute(
                    """
                    INSERT INTO weekly_reports (
                        ts, time_str, title, species_name, avg_score,
                        engine_type, report_json, markdown_text
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        ts,
                        tstr,
                        title,
                        species_name,
                        round(avg_score, 1),
                        engine_type,
                        json.dumps(report_obj, ensure_ascii=False),
                        markdown_text,
                    ),
                )
                conn.commit()
                return {
                    "id": cur.lastrowid,
                    "ts": ts,
                    "time_str": tstr,
                    "title": title,
                    "species_name": species_name,
                    "avg_score": round(avg_score, 1),
                    "engine_type": engine_type,
                    "report": report_obj,
                    "markdown_text": markdown_text,
                }
            finally:
                conn.close()

    def get_reports(self, limit: int = 10) -> list:
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT * FROM weekly_reports ORDER BY id DESC LIMIT ?", (limit,)
                ).fetchall()
                out = []
                for r in rows:
                    d = dict(r)
                    try:
                        d["report"] = json.loads(d.pop("report_json"))
                    except Exception:
                        d["report"] = {}
                    out.append(d)
                return out
            finally:
                conn.close()

    def export_telemetry_csv(self, limit: int = 2000) -> str:
        rows = self.get_recent_telemetry(limit=limit)
        buf = io.StringIO()
        buf.write("\ufeff")
        writer = csv.writer(buf)
        writer.writerow(
            [
                "记录时间",
                "养护物种",
                "生态模式",
                "温度(℃)",
                "相对湿度(%RH)",
                "VPD水汽压差(kPa)",
                "露点温度(℃)",
                "视觉光照估算(Lux)",
                "绿意指数(%)",
                "黄化占比(%)",
                "叶片挺拔度",
                "爬宠活跃度(%)",
                "综合适宜度评分",
                "适宜等级",
                "视觉诊断状态",
                "温湿度数据源",
            ]
        )
        for r in rows:
            writer.writerow(
                [
                    r["time_str"],
                    r["species_name"],
                    "智慧绿植" if r["eco_type"] == "plant" else "智慧爬宠缸",
                    round(r["temp_c"], 2),
                    round(r["hum_pct"], 2),
                    round(r["vpd_kpa"], 2),
                    round(r["dew_point"], 2),
                    round(r["lux_est"], 0),
                    round(r["greenness_pct"], 1),
                    round(r["yellowing_pct"], 1),
                    round(r["vitality_score"], 1),
                    round(r["activity_pct"], 1),
                    round(r["eco_score"], 1),
                    r["eco_grade"],
                    r["visual_state"],
                    r["data_source"],
                ]
            )
        return buf.getvalue()

    def list_custom_species(self) -> list:
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT * FROM custom_species ORDER BY created_at ASC, id ASC"
                ).fetchall()
                out = []
                for r in rows:
                    d = dict(r)
                    d["is_custom"] = True
                    out.append(d)
                return out
            finally:
                conn.close()

    def upsert_custom_species(self, sp: dict) -> dict:
        now_str = sp.get("created_at") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO custom_species (
                        id, eco_type, name, latin, tag, avatar_theme, code_badge,
                        temp_min, temp_max, temp_ideal, hum_min, hum_max, hum_ideal,
                        vpd_min, vpd_max, lux_min, lux_max, care_tip, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        sp["id"],
                        sp["eco_type"],
                        sp["name"],
                        sp.get("latin", ""),
                        sp.get("tag", ""),
                        sp.get("avatar_theme", "foliage" if sp["eco_type"] == "plant" else "hamster"),
                        sp.get("code_badge", "C1"),
                        float(sp["temp_min"]),
                        float(sp["temp_max"]),
                        float(sp["temp_ideal"]),
                        float(sp["hum_min"]),
                        float(sp["hum_max"]),
                        float(sp["hum_ideal"]),
                        float(sp["vpd_min"]),
                        float(sp["vpd_max"]),
                        float(sp["lux_min"]),
                        float(sp["lux_max"]),
                        sp.get("care_tip", ""),
                        now_str,
                    ),
                )
                conn.commit()
                saved = dict(sp)
                saved["created_at"] = now_str
                saved["is_custom"] = True
                return saved
            finally:
                conn.close()

    def delete_custom_species(self, species_id: str) -> bool:
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute("DELETE FROM custom_species WHERE id = ?", (species_id,))
                conn.commit()
                return cur.rowcount > 0
            finally:
                conn.close()

    def list_deleted_species(self) -> set:
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute("SELECT id FROM deleted_species").fetchall()
                return {r["id"] for r in rows}
            finally:
                conn.close()

    def mark_species_deleted(self, species_id: str):
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    "INSERT OR REPLACE INTO deleted_species (id, deleted_at) VALUES (?, ?)",
                    (species_id, now_str),
                )
                conn.commit()
            finally:
                conn.close()

    def restore_builtin_species(self):
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("DELETE FROM deleted_species")
                conn.commit()
            finally:
                conn.close()

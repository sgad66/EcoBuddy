"""
植语 · EcoBuddy — 拟人化 AI 桌面微生态管家（智慧绿植/爬宠缸养护系统）
多模态大模型双擎诊断 + 拟人化第一人称对话 + AI 生长周报生成引擎 (ai_persona_engine.py)
开发者：高安迪 | 班级：2025215112 | 学号：2025213502
"""

import json
import random
import threading
import time
import urllib.request
from datetime import datetime


PERSONA_STYLES = {
    "cute": {"id": "cute", "name": "萌系撒娇", "desc": "软萌粘人、爱用表情符号向主人撒娇求贴贴"},
    "tsundere": {"id": "tsundere", "name": "傲娇管家", "desc": "嘴硬心软、偶尔吐槽但超级关心主人作息"},
    "scholar": {"id": "scholar", "name": "博物学者", "desc": "温和专业、结合植物生理/爬宠生态学娓娓道来"},
}


class EcoPersonaAIEngine:
    """
    双擎多模态 AI 引擎：
    1) 云端多模态大模型 (OpenAI-Compatible Vision API: Qwen-VL / GLM-4V / GPT-4o / Gemini)：
       当用户配置 API Key 后，自动上传实时抓拍 Base64 图像 + 建大仁科温湿度 JSON，进行真实 VLM 视觉诊断与人格化回复；
    2) 本地零配置多模态融合引擎（默认开箱即用）：
       深度融合 OpenCV 视觉特征（绿意、黄化、挺拔度、光照、活跃度）+ 实测温湿度/VPD/物种生理阈值 + 三种人格模板，
       支持自动状态主动气泡、实时自然语言问答与结构化 AI 生长周报生成。
    """

    def __init__(self):
        self._lock = threading.RLock()
        self.persona_style = "cute"
        self.owner_name = "高安迪"
        self.vlm_enabled = False
        self.vlm_base_url = "https://dashscope.aliyuncs.com/compatible-mode/v1"
        self.vlm_api_key = ""
        self.vlm_model = "qwen-vl-max"
        self.last_engine_used = "本地多模态融合引擎 (CV+VPD)"

    def configure(self, cfg: dict) -> dict:
        with self._lock:
            if "persona_style" in cfg and cfg["persona_style"] in PERSONA_STYLES:
                self.persona_style = cfg["persona_style"]
            if "vlm_enabled" in cfg:
                self.vlm_enabled = bool(cfg["vlm_enabled"])
            if "vlm_base_url" in cfg and cfg["vlm_base_url"].strip():
                self.vlm_base_url = cfg["vlm_base_url"].strip().rstrip("/")
            if "vlm_api_key" in cfg:
                self.vlm_api_key = cfg["vlm_api_key"].strip()
            if "vlm_model" in cfg and cfg["vlm_model"].strip():
                self.vlm_model = cfg["vlm_model"].strip()
        return self.get_config()

    def get_config(self) -> dict:
        with self._lock:
            return {
                "persona_style": self.persona_style,
                "persona_name": PERSONA_STYLES[self.persona_style]["name"],
                "vlm_enabled": self.vlm_enabled,
                "vlm_base_url": self.vlm_base_url,
                "vlm_model": self.vlm_model,
                "vlm_key_configured": bool(self.vlm_api_key),
                "last_engine_used": self.last_engine_used,
            }

    def _call_cloud_vlm(self, prompt_text: str, b64_jpeg: str = "") -> str:
        """调用兼容 OpenAI Chat Completions 的多模态大模型接口。"""
        with self._lock:
            if not (self.vlm_enabled and self.vlm_api_key):
                return ""
            url = f"{self.vlm_base_url}/chat/completions"
            key = self.vlm_api_key
            model = self.vlm_model

        content = [{"type": "text", "text": prompt_text}]
        if b64_jpeg:
            content.append(
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{b64_jpeg}"},
                }
            )

        payload = {
            "model": model,
            "messages": [{"role": "user", "content": content}],
            "temperature": 0.7,
            "max_tokens": 320,
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=12) as resp:
                obj = json.loads(resp.read().decode("utf-8"))
                txt = obj["choices"][0]["message"]["content"].strip()
                with self._lock:
                    self.last_engine_used = f"云端多模态 VLM ({model})"
                return txt
        except Exception:
            return ""

    def generate_status_bubble(
        self, snap: dict, b64_jpeg: str = "", trigger: str = "auto", care_action: str = ""
    ) -> dict:
        """
        根据当前实时温湿度 + OpenCV 视觉诊断结果（及可选实景画面），
        以“植物/爬宠本人”第一人称生成拟人化状态气泡。
        """
        style = self.persona_style
        sp_name = snap["species_name"]
        eco_type = snap["eco_type"]
        t = snap["temp_c"]
        h = snap["hum_pct"]
        vpd = snap["vpd_kpa"]
        lux = snap["lux_est"]
        score = snap["eco_score"]
        v_state = snap["visual_state"]
        green = snap["greenness_pct"]
        yellow = snap["yellowing_pct"]
        act = snap["activity_pct"]
        bounds = snap["species_bounds"]
        mood = snap["mood"]

        # 若已配置云端 VLM 且为显式体检，优先调用真实多模态大模型
        if trigger in ("diagnose", "chat") and self.vlm_enabled and self.vlm_api_key:
            p_desc = PERSONA_STYLES[style]["desc"]
            prompt = (
                f"请你扮演{self.owner_name}桌面上的『{sp_name}』，风格为【{PERSONA_STYLES[style]['name']}：{p_desc}】。"
                f"请结合这张实时摄像头画面与当前传感器数据：温度{t:.1f}℃、湿度{h:.1f}%RH（适宜{bounds['hum_min']:.0f}~{bounds['hum_max']:.0f}%）、"
                f"VPD={vpd:.2f}kPa、光照{lux:.0f}Lux、CV初诊={v_state}、综合评分={score:.0f}分。"
                "用第一人称说一句生动自然的状态气泡（45~75字，直接输出对话内容，不要加引号或解释）。"
            )
            cloud_txt = self._call_cloud_vlm(prompt, b64_jpeg)
            if cloud_txt:
                return {
                    "message": cloud_txt,
                    "mood": mood,
                    "engine_type": self.last_engine_used,
                    "persona_style": style,
                    "visual_diagnosis": v_state,
                }

        # 本地高拟真多模态人格推理引擎
        with self._lock:
            self.last_engine_used = "本地多模态融合引擎 (OpenCV+VPD)"

        # 1) 刚刚执行了养护互动操作 → 立即给超暖心的正向反馈！
        if care_action == "mist":
            pool = {
                "cute": f"哇呀！细密的水雾落在我身上凉丝丝的好舒服～湿度正在爬升到 {h:.1f}%RH，谢谢{self.owner_name}主人救命之恩！💧✨",
                "tsundere": f"哼，总算想起给本{ '大叶' if eco_type=='plant' else '小主' }喷水啦？湿度回到 {h:.1f}%RH 勉强算你及格，叶片已经舒展多啦！",
                "scholar": f"已感知微雾加湿介入，当前湿度 {h:.1f}%RH、VPD 降至 {vpd:.2f} kPa，蒸腾失水压力正在迅速缓解，感谢{self.owner_name}及时养护。",
            }
            return {
                "message": pool[style],
                "mood": "happy",
                "engine_type": self.last_engine_used,
                "persona_style": style,
                "visual_diagnosis": "喷雾润泽恢复中",
            }
        if care_action == "light":
            is_on = snap["actuators"]["grow_light_on"]
            msg = (
                f"暖洋洋的{'全光谱补光灯' if eco_type=='plant' else 'UVB太阳灯'}亮起来啦！现在光照约 {lux:.0f} Lux，我感觉浑身充满光合能量 ☀️"
                if is_on
                else f"补光灯已关闭，当前环境光照 {lux:.0f} Lux，进入温和休眠节律啦 🌙"
            )
            return {
                "message": msg,
                "mood": "happy" if is_on else "calm",
                "engine_type": self.last_engine_used,
                "persona_style": style,
                "visual_diagnosis": v_state,
            }
        if care_action == "fan":
            is_on = snap["actuators"]["fan_on"]
            msg = (
                f"微风呼呼吹进来好清爽～当前 {t:.1f}℃ / {h:.1f}%RH，闷热感瞬间消散了一半！🌬️"
                if is_on
                else f"换气风扇已柔和停止，当前室内微气候维持在 {t:.1f}℃ / {h:.1f}%RH。"
            )
            return {
                "message": msg,
                "mood": "happy" if is_on else "calm",
                "engine_type": self.last_engine_used,
                "persona_style": style,
                "visual_diagnosis": v_state,
            }
        if care_action == "auto_balance":
            msg = f"哇！{self.owner_name}主人开启了 AI 全自动托管～温湿度正平滑回归黄金区间，当前适宜度 {score:.0f} 分，我可以安心长大啦！🌿💚"
            return {
                "message": msg,
                "mood": "happy",
                "engine_type": self.last_engine_used,
                "persona_style": style,
                "visual_diagnosis": v_state,
            }

        # 2) 按环境异常优先级生成精准第一人称状态气泡
        avatar_theme = snap.get("avatar_theme", "")
        pet_habitat = "缸里" if avatar_theme in ("gecko", "treefrog", "turtle", "fish") else "小窝里"
        if h < bounds["hum_min"] - 10:
            if eco_type == "plant":
                msgs = {
                    "cute": f"呜呜，湿度掉到 {h:.1f}%RH 了，VPD 飙到 {vpd:.2f} kPa，我叶子边缘都有点打卷啦，{self.owner_name}主人快帮我喷点水呀 💧🥺",
                    "tsundere": f"喂！{self.owner_name}，湿度都跌到 {h:.1f}%RH 了你没看见吗？我叶子快卷成脆片了，快点按一下「喷雾补湿」啦！",
                    "scholar": f"【干燥预警】当前相对湿度仅 {h:.1f}%RH（低于适宜下限 {bounds['hum_min']:.0f}%），VPD={vpd:.2f} kPa 致气孔过度蒸腾，视觉评估为「{v_state}」，请立即喷雾补湿。",
                }
            else:
                msgs = {
                    "cute": f"呜呀～{pet_habitat}湿度掉到 {h:.1f}%RH 好干呀，体感干巴巴的，{self.owner_name}主人快帮我喷点微雾嘛 💧🥺",
                    "tsundere": f"本小主快被烘干啦！湿度才 {h:.1f}%RH，距离 {bounds['hum_min']:.0f}% 还差一大截，快去启动喷雾！",
                    "scholar": f"【低湿提醒】微环境湿度 {h:.1f}%RH 偏离物种适宜域，易影响小动物体表保湿与呼吸舒适度，建议立即适度加湿。",
                }
        elif h < bounds["hum_min"]:
            msgs = {
                "cute": f"空气稍微有点干哦（当前 {t:.1f}℃ / {h:.1f}%RH），视觉状态「{v_state}」，主人有空的话给我轻喷两下水雾会更精神呢 🌿💧",
                "tsundere": f"虽然现在 {h:.1f}%RH 还能忍，但已经低于 {bounds['hum_min']:.0f}% 舒适线了哦，贴心的主人应该知道要干嘛吧？",
                "scholar": f"当前温湿度 {t:.1f}℃ / {h:.1f}%RH（VPD {vpd:.2f} kPa）略偏干燥，叶片绿意指数 {green:.0f}%，建议适度喷雾维持 50%RH 以上微环境。",
            }
        elif t > bounds["temp_max"] + 1.2:
            msgs = {
                "cute": f"好热呀好热呀！温度升到 {t:.1f}℃ 了，感觉自己快被蒸熟啦，{self.owner_name}主人快帮我开风扇透透气吧 🥵🌬️",
                "tsundere": f"都 {t:.1f}℃ 了你是想做清炒绿植吗？快开新风风扇降温，本小主抗议高温！",
                "scholar": f"【高温预警】环境温度 {t:.1f}℃ 超出上限 {bounds['temp_max']:.0f}℃，呼吸消耗加剧，请开启通风换气或移离热源。",
            }
        elif t < bounds["temp_min"] - 1.2:
            msgs = {
                "cute": f"阿嚏～温度降到 {t:.1f}℃ 有点冷飕飕的，{self.owner_name}主人快帮我打开加热垫或补光灯暖暖身子吧 🥶☀️",
                "tsundere": f"冷死啦！才 {t:.1f}℃，本小主都冻得不想动弹了，赶紧把暖灯打开！",
                "scholar": f"【低温提醒】当前温度 {t:.1f}℃ 低于适宜阈值 {bounds['temp_min']:.0f}℃，代谢速率下降，建议开启恒温加热或补光设备。",
            }
        elif eco_type == "plant" and yellow >= 14.0:
            msgs = {
                "cute": f"视觉体检发现我边缘有 {yellow:.1f}% 微微泛黄啦，主人检查下是不是盆土太干或光照不够哦 🍂💛",
                "tsundere": f"哼，摄像头都拍到我有 {yellow:.1f}% 发黄了，主人快给我做个全面检查补补水肥！",
                "scholar": f"HSV 色彩分割检出局部黄化占比 {yellow:.1f}%，建议结合当前湿度 {h:.1f}%RH 检查根系透气性与营养补给。",
            }
        elif eco_type == "pet":
            msgs = {
                "cute": f"今天{pet_habitat} {t:.1f}℃、湿度 {h:.1f}%RH 刚刚好！我刚刚活动度达到 {act:.0f}%（{v_state}），{self.owner_name}主人记得常来看我呀 ✨",
                "tsundere": f"温湿度 {t:.1f}℃ / {h:.1f}%RH 勉强很舒服，我现在处于「{v_state}」模式，评分 {score:.0f} 分，给你点个赞！",
                "scholar": f"微生态环境稳定（{t:.1f}℃ / {h:.1f}%RH），视觉帧差分析实时活跃度 {act:.0f}%，综合适宜度评分 {score:.1f} 分，体况优良。",
            }
        else:
            msgs = {
                "cute": random.choice(
                    [
                        f"今天 {t:.1f}℃、湿度 {h:.1f}%RH，光线 {lux:.0f} Lux 暖洋洋的！绿意健康度 {green:.0f}%，感觉正悄悄冒新芽呢 🌱✨",
                        f"报告{self.owner_name}主人！目前叶片状态「{v_state}」，综合适宜度高达 {score:.0f} 分，陪你高效学习的一天又开始啦 💚",
                    ]
                ),
                "tsundere": f"嗯哼，{t:.1f}℃、{h:.1f}%RH 算是被你照顾得不错啦！叶片「{v_state}」，综合 {score:.0f} 分，继续保持不许偷懒！",
                "scholar": f"视觉与微气候联合诊断正常：温度 {t:.1f}℃、湿度 {h:.1f}%RH、VPD {vpd:.2f} kPa、光照 {lux:.0f} Lux，状态「{v_state}」，综合适宜度 {score:.1f} 分。",
            }

        return {
            "message": msgs[style],
            "mood": mood,
            "engine_type": self.last_engine_used,
            "persona_style": style,
            "visual_diagnosis": v_state,
        }

    def reply_user_chat(self, user_text: str, snap: dict, b64_jpeg: str = "") -> dict:
        """响应用户在界面主动发给植物/爬宠的自由对话。"""
        txt = user_text.strip()
        style = self.persona_style
        sp_name = snap["species_name"]
        t, h, vpd, lux, score = snap["temp_c"], snap["hum_pct"], snap["vpd_kpa"], snap["lux_est"], snap["eco_score"]
        v_state = snap["visual_state"]
        bounds = snap["species_bounds"]

        if self.vlm_enabled and self.vlm_api_key:
            prompt = (
                f"你是{self.owner_name}的桌面微生态伙伴『{sp_name}』，人设：{PERSONA_STYLES[style]['name']}。"
                f"实时数据：温度{t:.1f}℃、湿度{h:.1f}%RH、VPD={vpd:.2f}kPa、光照{lux:.0f}Lux、视觉状态={v_state}、适宜度={score:.0f}分。"
                f"主人对你说：「{txt}」。请结合画面与数据，以第一人称亲切自然地回复（40~80字）。"
            )
            cloud = self._call_cloud_vlm(prompt, b64_jpeg)
            if cloud:
                return {"message": cloud, "mood": snap["mood"], "engine_type": self.last_engine_used}

        # 语义意图精准匹配 + 实时传感器注入回复
        if any(k in txt for k in ["渴", "水", "湿", "干", "喷"]):
            if h < bounds["hum_min"]:
                ans = f"有点口渴呢！现在湿度只有 {h:.1f}%RH（我最喜欢 {bounds['hum_min']:.0f}~{bounds['hum_max']:.0f}%RH），VPD={vpd:.2f} kPa，{self.owner_name}主人快点一下「喷雾补湿」帮我解渴吧 💧"
            else:
                ans = f"我现在水分很充足哦！实时湿度 {h:.1f}%RH、露点 {snap['dew_point']:.1f}℃，正舒舒服服的，暂时不用浇水啦 🌿"
        elif any(k in txt for k in ["冷", "热", "温", "暖"]):
            if t > bounds["temp_max"]:
                ans = f"稍微有点热呼呼的，温度已经 {t:.1f}℃ 啦（超过 {bounds['temp_max']:.0f}℃ 上限），主人帮我开下风扇降降温好不好？🌬️"
            elif t < bounds["temp_min"]:
                ans = f"有一点点冷哦，当前 {t:.1f}℃，帮我打开补光灯或加热垫我会更开心 ☀️"
            else:
                ans = f"当前温度 {t:.1f}℃ 刚刚好落在我的舒适区（{bounds['temp_min']:.0f}~{bounds['temp_max']:.0f}℃）里，体感非常棒！"
        elif any(k in txt for k in ["光", "暗", "亮", "晒", "灯"]):
            ans = f"海康摄像头帮我测到当前桌面光照约 {lux:.0f} Lux，{'稍微偏暗可以帮我开下补光灯呀 ☀️' if lux < bounds['lux_min'] else '光线柔和明亮，正适合慢慢生长呢 ✨'}"
        elif any(k in txt for k in ["体检", "状态", "健康", "怎样", "如何", "评分"]):
            ans = f"【实时自检报告】我现在是「{v_state}」，综合生态适宜度 {score:.1f} 分（{snap['eco_grade']}）！实测 {t:.1f}℃ / {h:.1f}%RH，{snap['advices'][0]['text']}。"
        else:
            bubble = self.generate_status_bubble(snap, trigger="auto")
            ans = f"收到{self.owner_name}主人的关心啦～{bubble['message']}"

        return {
            "message": ans,
            "mood": snap["mood"],
            "engine_type": "本地多模态融合引擎 (OpenCV+VPD)",
        }

    def generate_weekly_report(self, summary: dict, current_snap: dict, care_logs: list, gifs: list) -> dict:
        """
        根据 SQLite 历史统计数据 + 养护日志 + 延时摄影归档，自动生成结构化 AI 生长周报。
        """
        sp_name = current_snap["species_name"]
        bounds = current_snap["species_bounds"]
        avg_t = float(summary.get("avg_temp", current_snap["temp_c"]))
        min_t = float(summary.get("min_temp", current_snap["temp_c"]))
        max_t = float(summary.get("max_temp", current_snap["temp_c"]))
        avg_h = float(summary.get("avg_hum", current_snap["hum_pct"]))
        min_h = float(summary.get("min_hum", current_snap["hum_pct"]))
        max_h = float(summary.get("max_hum", current_snap["hum_pct"]))
        avg_vpd = float(summary.get("avg_vpd", current_snap["vpd_kpa"]))
        avg_lux = float(summary.get("avg_lux", current_snap["lux_est"]))
        avg_score = float(summary.get("avg_score", current_snap["eco_score"]))
        total_pts = max(1, int(summary.get("total_points", 1)))
        opt_rate = round(float(summary.get("optimal_points", 0)) / total_pts * 100.0, 1)
        warn_pts = int(summary.get("warn_points", 0))
        frame_cnt = int(summary.get("frame_count", 0))
        care_cnt = len(care_logs)

        # 评级
        if avg_score >= 85:
            overall_grade = "S 级 · 模范微生态"
        elif avg_score >= 74:
            overall_grade = "A 级 · 健康稳定"
        elif avg_score >= 60:
            overall_grade = "B 级 · 偶有波动待微调"
        else:
            overall_grade = "C 级 · 需重点改善微环境"

        # 风险与亮点洞察
        highlights = [
            f"监测周期内累计记录 {total_pts} 条微气候时序点与 {frame_cnt} 帧带水印高清视觉样本，黄金适宜区间达标率为 {opt_rate:.1f}%。",
            f"平均环境温度 {avg_t:.1f}℃（波动范围 {min_t:.1f}~{max_t:.1f}℃），平均相对湿度 {avg_h:.1f}%RH（{min_h:.1f}~{max_h:.1f}%RH），平均 VPD {avg_vpd:.2f} kPa。",
            f"视觉诊断显示当前呈现「{current_snap['visual_state']}」，平均环境照度约 {avg_lux:.0f} Lux，期间主人共执行 {care_cnt} 次主动养护联动。",
        ]

        risks = []
        if min_h < bounds["hum_min"] - 5:
            risks.append(f"周期内最低湿度曾跌至 {min_h:.1f}%RH（低于 {sp_name} 下限 {bounds['hum_min']:.0f}%RH），冬季室内暖气/干燥易导致蒸腾失水，建议配置定时微雾加湿。")
        if max_t > bounds["temp_max"]:
            risks.append(f"峰值温度曾达 {max_t:.1f}℃，超出推荐上限 {bounds['temp_max']:.0f}℃，建议午后加强室内对流散热。")
        if avg_lux < bounds["lux_min"]:
            risks.append(f"平均光照约 {avg_lux:.0f} Lux 略低于理想光区，建议每日上午 9:00–15:00 开启桌面植物/UVB 补光灯 4 小时。")
        if not risks:
            risks.append("监测周期内未出现显著温湿越界风险，整体微生态稳态控制优秀！")

        next_plan = [
            f"温湿度守卫：将日常湿度稳定在 {bounds['hum_min']:.0f}%~{bounds['hum_max']:.0f}%RH，温度保持在 {bounds['temp_min']:.0f}~{bounds['temp_max']:.0f}℃。",
            "视觉延时追踪：保持定时自动抽帧，每周合成一次生长变化 GIF，直观对比叶片舒展度或爬宠活动节律。",
            f"物种专属贴士：{bounds['care_tip']}",
        ]

        # 拟人化周报寄语（可选走云端 LLM 润色）
        closing_note = (
            f"“亲爱的{self.owner_name}主人，感谢这一阶段对我的细心守护！综合评分 {avg_score:.1f} 分的背后，"
            f"是你每一次喷雾、调光与注视。下个周期我也会继续绿意盎然地陪你写代码、做实验哦！” —— {sp_name}"
        )
        engine_used = "本地多模态融合引擎 (时序统计+生理模型)"
        if self.vlm_enabled and self.vlm_api_key:
            cloud_note = self._call_cloud_vlm(
                f"请以桌面微生态『{sp_name}』第一人称给主人{self.owner_name}写一段 60 字的温暖生长周报寄语，"
                f"本周期平均温度{avg_t:.1f}℃、湿度{avg_h:.1f}%RH、适宜度评分{avg_score:.1f}分、达标率{opt_rate:.1f}%。"
            )
            if cloud_note:
                closing_note = cloud_note
                engine_used = self.last_engine_used

        title = f"植语·EcoBuddy 微生态生长周报 · {sp_name}（{datetime.now().strftime('%Y-%m-%d')}）"
        report_obj = {
            "title": title,
            "owner": f"{self.owner_name} (2025213502)",
            "species_name": sp_name,
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "overall_grade": overall_grade,
            "avg_score": round(avg_score, 1),
            "optimal_rate": opt_rate,
            "warn_points": warn_pts,
            "stats": {
                "avg_temp": round(avg_t, 2),
                "temp_range": f"{min_t:.1f} ~ {max_t:.1f} ℃",
                "avg_hum": round(avg_h, 2),
                "hum_range": f"{min_h:.1f} ~ {max_h:.1f} %RH",
                "avg_vpd": round(avg_vpd, 2),
                "avg_lux": round(avg_lux, 0),
                "frame_count": frame_cnt,
                "gif_count": len(gifs),
                "care_count": care_cnt,
            },
            "highlights": highlights,
            "risks": risks,
            "next_plan": next_plan,
            "closing_note": closing_note,
        }

        md_lines = [
            f"# {title}",
            f"> 养护人：{self.owner_name}（学号：2025213502，班级：2025215112） | 生成时间：{report_obj['generated_at']} | 推理引擎：{engine_used}",
            "",
            f"## 一、周期总评：{overall_grade}（综合适宜度 {avg_score:.1f} / 100 分）",
            f"- 黄金适宜区间达标率：**{opt_rate:.1f}%**（告警点 {warn_pts} 次）",
            f"- 温度均值 / 极值：**{avg_t:.1f}℃**（{min_t:.1f} ~ {max_t:.1f}℃）",
            f"- 湿度均值 / 极值：**{avg_h:.1f}%RH**（{min_h:.1f} ~ {max_h:.1f}%RH）",
            f"- 平均饱和水汽压差 VPD：**{avg_vpd:.2f} kPa** | 平均光照：**{avg_lux:.0f} Lux**",
            f"- 延时抽帧 / 合成 GIF：**{frame_cnt} 帧 / {len(gifs)} 份** | 主动养护互动：**{care_cnt} 次**",
            "",
            "## 二、生态状态亮点分析",
            *[f"- {h_item}" for h_item in highlights],
            "",
            "## 三、环境风险识别",
            *[f"- {r_item}" for r_item in risks],
            "",
            "## 四、下一周期 AI 养护建议",
            *[f"- {p_item}" for p_item in next_plan],
            "",
            "## 五、来自微生态伙伴的一封信",
            f"> {closing_note}",
        ]
        return {
            "title": title,
            "avg_score": round(avg_score, 1),
            "engine_type": engine_used,
            "report": report_obj,
            "markdown": "\n".join(md_lines),
        }

/**
 * 植语 · ECOBUDDY — 博物精密仪器前端交互逻辑 (app.js)
 * 设计制作：高安迪 | 班级：2025215112 | 学号：2025213502
 */

const state = {
  full: null,
  history: [],
  speciesList: [],
  speciesSig: "",
  activeTab: "overview",
  lastBubbleId: null,
  chartHoverIdx: -1,
  modalEcoType: "plant",
  modalAvatarTheme: "auto",
  modalVariantSeed: 0,
  pendingDeleteId: "",
};

const $ = (id) => document.getElementById(id);

function escHtml(s) {
  return String(s ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function showToast(msg) {
  const box = $("toastContainer");
  const el = document.createElement("div");
  el.className = "toast";
  el.textContent = msg;
  box.appendChild(el);
  setTimeout(() => {
    el.style.opacity = "0";
    el.style.transform = "translateY(-5px)";
    el.style.transition = "all 0.22s";
    setTimeout(() => el.remove(), 230);
  }, 2600);
}

async function apiPost(url, body = {}) {
  try {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await res.json();
    if (!res.ok && !data.error) {
      return { ok: false, error: `HTTP ${res.status}` };
    }
    return data;
  } catch (err) {
    console.error("API POST error:", url, err);
    showToast("连接后端失败，请确认服务正在运行");
    return { ok: false, error: String(err) };
  }
}

const CUSTOM_PRESETS = {
  plant: [
    { name: "仙人掌 · 刺球", latin: "Cactaceae", tag: "沙漠多刺绿植", theme: "auto", tmin: 16, tmax: 34, hmin: 20, hmax: 45, lmin: 600, lmax: 3000, tip: "极耐干旱、喜充足阳光，浇水宜少不宜多，忌潮湿闷热。" },
    { name: "向日葵 · 阳阳", latin: "Helianthus annuus", tag: "桌面向阳花卉", theme: "auto", tmin: 18, tmax: 30, hmin: 40, hmax: 68, lmin: 700, lmax: 3200, tip: "喜强光与通风，光线不足时易徒长，生长期注意保持湿润。" },
    { name: "多肉 · 桃蛋", latin: "Graptopetalum amethystinum", tag: "桌面多肉", theme: "auto", tmin: 15, tmax: 28, hmin: 30, hmax: 55, lmin: 500, lmax: 2600, tip: "喜光照与干爽通风，浇水遵循见干见湿原则，忌盆土积水。" },
    { name: "玫瑰 · 绯红", latin: "Rosa chinensis", tag: "桌面观赏花卉", theme: "auto", tmin: 16, tmax: 27, hmin: 45, hmax: 70, lmin: 500, lmax: 2400, tip: "花期需柔和充足光照与良好通风，湿度过高易生白粉病。" },
    { name: "郁金香 · 小郁", latin: "Tulipa gesneriana", tag: "球根花卉", theme: "auto", tmin: 12, tmax: 22, hmin: 45, hmax: 70, lmin: 400, lmax: 1800, tip: "偏爱凉爽明亮桌面环境，温度过高易缩短花期。" },
    { name: "蝴蝶兰 · 仙子", latin: "Phalaenopsis aphrodite", tag: "桌面兰科花卉", theme: "auto", tmin: 18, tmax: 27, hmin: 55, hmax: 78, lmin: 300, lmax: 1400, tip: "喜湿润空气与柔和散射光，花期避免直吹冷风。" },
    { name: "草莓 · 甜甜", latin: "Fragaria × ananassa", tag: "桌面蔬果盆栽", theme: "auto", tmin: 15, tmax: 26, hmin: 50, hmax: 75, lmin: 500, lmax: 2200, tip: "结果期需充足光照与均衡湿度，注意通风防霉。" },
    { name: "发财树 · 招财", latin: "Pachira aquatica", tag: "桌面观叶盆景", theme: "auto", tmin: 18, tmax: 30, hmin: 45, hmax: 72, lmin: 280, lmax: 1600, tip: "喜温暖散射光，冬季注意防寒，宁干勿涝。" },
    { name: "芦荟 · 翠剑", latin: "Aloe vera", tag: "桌面肉质观叶", theme: "auto", tmin: 16, tmax: 30, hmin: 30, hmax: 55, lmin: 450, lmax: 2400, tip: "喜暖怕冷、耐旱怕涝，保持盆土疏松透气。" },
    { name: "水培碗莲 · 荷宝", latin: "Nelumbo nucifera", tag: "桌面水培莲花", theme: "auto", tmin: 20, tmax: 32, hmin: 55, hmax: 85, lmin: 600, lmax: 2800, tip: "喜温喜光，需定期换水保持水面清澈。" },
    { name: "禅意盆景 · 青松", latin: "Pinus parviflora", tag: "微型树桩盆景", theme: "auto", tmin: 14, tmax: 27, hmin: 45, hmax: 70, lmin: 450, lmax: 2200, tip: "喜通风透光环境，日常可向叶面喷雾增湿。" },
    { name: "苔藓微景观 · 翠微", latin: "Bryophyta Terrarium", tag: "微景观生态瓶", theme: "auto", tmin: 16, tmax: 25, hmin: 70, hmax: 90, lmin: 180, lmax: 900, tip: "极喜高湿与散射弱光，定期轻喷雾保持瓶内水汽。" },
  ],
  pet: [
    { name: "仓鼠 · 布丁", latin: "Phodopus campbelli", tag: "桌面毛茸小宠", theme: "auto", tmin: 20, tmax: 26, hmin: 40, hmax: 60, lmin: 60, lmax: 600, tip: "怕热怕潮，高于 28℃ 需注意降温通风，低于 16℃ 需保暖防伪冬眠。" },
    { name: "橘猫 · 蛋黄", latin: "Felis catus", tag: "居家软萌猫咪", theme: "auto", tmin: 20, tmax: 27, hmin: 40, hmax: 65, lmin: 100, lmax: 1200, tip: "喜欢温暖晒太阳与干爽空气，换季温差大时注意保暖。" },
    { name: "柯基 · 旺财", latin: "Canis lupus familiaris", tag: "居家活力萌犬", theme: "auto", tmin: 18, tmax: 26, hmin: 40, hmax: 65, lmin: 120, lmax: 1400, tip: "夏季室温超 28℃ 及时开启通风散热，保持饮水充足。" },
    { name: "垂耳兔 · 糯米", latin: "Oryctolagus cuniculus", tag: "长耳萌兔", theme: "auto", tmin: 16, tmax: 25, hmin: 40, hmax: 60, lmin: 80, lmax: 800, tip: "兔子极怕高温高湿，高于 27℃ 需立即开风扇降温。" },
    { name: "玄凤鹦鹉 · 团团", latin: "Nymphicus hollandicus", tag: "桌面团子萌鸟", theme: "auto", tmin: 20, tmax: 28, hmin: 45, hmax: 65, lmin: 180, lmax: 1200, tip: "喜明亮环境与规律作息，避免冷风直吹鸟笼。" },
    { name: "小乌龟 · 团子", latin: "Trachemys scripta", tag: "水陆两栖小龟", theme: "auto", tmin: 22, tmax: 30, hmin: 55, hmax: 80, lmin: 220, lmax: 1400, tip: "需要温暖晒背台与规律 UVB 补光，保持水质与环境温度稳定。" },
    { name: "斗鱼 · 蓝宝", latin: "Betta splendens", tag: "桌面水族生态", theme: "auto", tmin: 24, tmax: 28, hmin: 45, hmax: 75, lmin: 150, lmax: 900, tip: "热带小型观赏鱼，水温/室温偏低时请及时开启恒温加热。" },
    { name: "小刺猬 · 球球", latin: "Atelerix albiventris", tag: "迷你刺猬萌宠", theme: "auto", tmin: 23, tmax: 28, hmin: 35, hmax: 55, lmin: 50, lmax: 500, tip: "低于 21℃ 易触发伪冬眠危险，冬季需常备恒温加热垫。" },
  ],
};

// ==================== 调用智能名称匹配 Q 版博物精灵引擎 ====================
function renderMascotSVG(speciesId, mood, ecoType = "plant", avatarTheme = "auto", name = "", latin = "") {
  if (window.EcoMascot) {
    return window.EcoMascot.renderChibiSVG({ speciesId, name, latin, ecoType, avatarTheme, mood });
  }
  return { svg: "", match: { label: "FLORA", archetype: "custom_plant", matchedByName: false } };
}

function renderSpeciesRail(list, activeId) {
  if (!Array.isArray(list) || !list.length) return;
  state.speciesList = list;
  const canDelete = list.length > 1;
  const sig = `${canDelete ? 1 : 0}|` + list.map((s) => `${s.id}:${s.code_badge}:${s.name}:${s.is_custom ? 1 : 0}`).join("|");
  const wrap = $("speciesListWrap");
  if (!wrap) return;
  if (sig !== state.speciesSig) {
    state.speciesSig = sig;
    wrap.innerHTML = list
      .map((sp) => {
        const badge = escHtml(sp.code_badge || (sp.eco_type === "pet" ? "B" : "A"));
        const name = escHtml(sp.name);
        const delHtml = canDelete
          ? `<span class="plaque-del" data-del-species="${escHtml(sp.id)}" title="删除该标本">×</span>`
          : "";
        return `
          <button type="button" class="plaque-btn${sp.is_custom ? " custom" : ""}${sp.id === activeId ? " active" : ""}" data-species="${escHtml(sp.id)}">
            <span class="plaque-idx">${badge}</span>
            <span class="plaque-title">${name}</span>
            ${delHtml}
          </button>`;
      })
      .join("");
  } else {
    wrap.querySelectorAll(".plaque-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.species === activeId);
    });
  }

  const delBtn = $("btnDeleteSpecies");
  if (delBtn) {
    delBtn.disabled = !canDelete;
    delBtn.title = canDelete ? "删除当前选中的观测标本" : "至少保留 1 个观测标本";
  }

  const restoreBtn = $("btnRestoreDefaults");
  if (restoreBtn) {
    const ids = new Set(list.map((s) => s.id));
    const missingBuiltin = ["pothos", "monstera", "gecko", "treefrog"].some((id) => !ids.has(id));
    restoreBtn.classList.toggle("hidden", !missingBuiltin);
  }
}

// ==================== 全局状态刷新 ====================
function updateUI(data) {
  if (!data || !data.telemetry) return;
  state.full = data;
  const tel = data.telemetry;
  const vis = data.vision;
  const renke = data.renke;
  const bubble = data.bubble;

  // 1) 顶部硬件 LED 指示条
  const camPill = $("camStatusPill");
  camPill.innerHTML = vis.camera_connected
    ? `<span class="led-bulb green"></span><span class="led-txt">RTSP ${vis.stream_channel} · ${vis.actual_fps} FPS</span>`
    : `<span class="led-bulb amber"></span><span class="led-txt">DEMO CANVAS MODE</span>`;

  $("sensorStatusPill").innerHTML = renke.hardware_online
    ? `<span class="led-bulb green"></span><span class="led-txt">RS-WS-ETH-6 LIVE · ${renke.raw_temp.toFixed(1)}℃ / ${renke.raw_hum.toFixed(1)}%</span>`
    : `<span class="led-bulb amber"></span><span class="led-txt">RENKE ${renke.terminal_addr} · BASELINE</span>`;

  const baseBtn = $("btnScenarioBase");
  if (baseBtn) {
    baseBtn.innerHTML = renke.hardware_online
      ? `<em>05</em> 回归仁科实时`
      : `<em>05</em> 仁科实测基线`;
  }

  // 2) 物种铭牌动态渲染与高亮（含自定义植物/小动物）
  if (data.species_list) {
    renderSpeciesRail(data.species_list, tel.species_id);
  } else {
    document.querySelectorAll(".plaque-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.species === tel.species_id);
    });
  }
  $("speciesHeading").innerHTML = `${escHtml(tel.species_name)} <em>${escHtml(tel.species_latin || "")}</em>`;
  const badgeCode = tel.code_badge || "C1";

  // 3) 拟人化伴侣 Q 版智能匹配形象与表情印章
  const compCard = $("companionCard");
  const avatarKey = `${tel.species_id}:${tel.species_name}:${tel.avatar_theme || ""}:${tel.mood}`;
  if (compCard.dataset.avatarKey !== avatarKey) {
    compCard.dataset.mood = tel.mood;
    compCard.dataset.species = tel.species_id;
    compCard.dataset.avatarKey = avatarKey;
    const rendered = renderMascotSVG(
      tel.species_id,
      tel.mood,
      tel.eco_type,
      tel.avatar_theme,
      tel.species_name,
      tel.species_latin
    );
    $("mascotWrap").innerHTML = rendered.svg;
    $("plateCaption").textContent = `FIG. ${badgeCode} · ${rendered.match.label}`;
  }

  const moodMap = {
    happy: ["生机勃勃", ""],
    calm: ["舒适生长", ""],
    thirsty: ["缺湿求喷雾", "warn"],
    hot: ["偏热预警", "danger"],
    cold: ["偏冷提醒", "cold"],
    alert: ["紧急养护", "danger"],
  };
  const [mTxt, mCls] = moodMap[tel.mood] || moodMap.calm;
  const mp = $("moodPill");
  mp.textContent = mTxt;
  mp.className = `mood-stamp ${mCls}`;

  $("mistFx").classList.toggle("active", Boolean(tel.actuators.mister_on));
  $("sunFx").classList.toggle("active", Boolean(tel.actuators.grow_light_on));
  $("ledMist").classList.toggle("lit", Boolean(tel.actuators.mister_on));
  $("btnCareLight").classList.toggle("on", Boolean(tel.actuators.grow_light_on));
  $("btnCareFan").classList.toggle("on", Boolean(tel.actuators.fan_on));
  $("btnCareHeat").classList.toggle("on", Boolean(tel.actuators.heat_pad_on));

  // 4) 第一人称手账便签
  if (bubble && bubble.id !== state.lastBubbleId) {
    state.lastBubbleId = bubble.id;
    $("bubbleSpeaker").textContent = `${tel.species_name} 寄语`;
    $("bubbleEngine").textContent = bubble.engine_type || "CV + VPD";
    $("bubbleText").textContent = bubble.message;
    $("bubbleTime").textContent = bubble.time_str;
  }
  $("bubbleVisualTag").textContent = tel.visual_state;

  // 5) 取景器光学读数
  $("videoFps").textContent = `${vis.actual_fps} FPS`;
  $("videoRes").textContent = vis.resolution;
  $("btnToggleCV").classList.toggle("active", Boolean(vis.show_cv_overlay));
  $("btnToggleStream").textContent = vis.stream_channel === "101" ? "1080P 主流" : "流畅子流";

  if (tel.eco_type === "plant") {
    $("cvLbl1").textContent = "叶绿素绿意度";
    $("cvVal1").textContent = `${tel.greenness_pct.toFixed(1)}%`;
    $("cvLbl2").textContent = "叶缘黄化占比";
    $("cvVal2").textContent = `${tel.yellowing_pct.toFixed(1)}%`;
    $("cvLbl3").textContent = "叶片挺拔评分";
    $("cvVal3").textContent = `${tel.vitality_score.toFixed(0)} PT`;
  } else {
    $("cvLbl1").textContent = "爬宠实时活跃度";
    $("cvVal1").textContent = `${tel.activity_pct.toFixed(1)}%`;
    $("cvLbl2").textContent = "运动连通热区";
    $("cvVal2").textContent = `${vis.metrics.motion_region_count} ZONE`;
    $("cvLbl3").textContent = "行为状态判定";
    $("cvVal3").textContent = tel.visual_state;
  }
  $("cvVal4").textContent = `${Math.round(tel.lux_est)} Lux`;

  // 6) 物理指针适宜度仪表盘 (-90deg ~ +90deg)
  const score = tel.eco_score;
  $("kpiScore").textContent = score.toFixed(0);
  $("kpiGrade").textContent = tel.eco_grade;
  $("kpiVisualState").textContent = `视觉：${tel.visual_state}`;
  const arcLen = 220;
  const arcEl = $("scoreArcFg");
  arcEl.style.strokeDashoffset = (arcLen * (1 - score / 100)).toFixed(1);
  arcEl.style.stroke = score >= 80 ? "#366844" : score >= 60 ? "#B5822A" : "#C85A32";
  const angle = -90 + (score / 100) * 180;
  $("dialNeedle").setAttribute("transform", `rotate(${angle.toFixed(1)} 90 92)`);

  // 温度与湿度标尺
  const b = tel.species_bounds;
  $("kpiTemp").textContent = tel.temp_c.toFixed(1);
  $("kpiDewPoint").textContent = `露点 ${tel.dew_point.toFixed(1)}℃`;
  $("tempRangeText").textContent = `适宜 ${b.temp_min}~${b.temp_max}℃`;
  const tPos = Math.max(0, Math.min(100, ((tel.temp_c - 10) / 30) * 100));
  $("tempThumb").style.left = `${tPos}%`;
  const tiL = Math.max(0, ((b.temp_min - 10) / 30) * 100);
  const tiW = Math.min(100 - tiL, ((b.temp_max - b.temp_min) / 30) * 100);
  $("tempIdealBand").style.left = `${tiL}%`;
  $("tempIdealBand").style.width = `${tiW}%`;

  $("kpiHum").textContent = tel.hum_pct.toFixed(1);
  $("kpiVpd").textContent = `VPD ${tel.vpd_kpa.toFixed(2)} kPa`;
  $("humRangeText").textContent = `适宜 ${b.hum_min}~${b.hum_max}%RH`;
  $("kpiDataSource").textContent = tel.data_source;
  const hPos = Math.max(0, Math.min(100, ((tel.hum_pct - 10) / 85) * 100));
  $("humThumb").style.left = `${hPos}%`;
  const hiL = Math.max(0, ((b.hum_min - 10) / 85) * 100);
  const hiW = Math.min(100 - hiL, ((b.hum_max - b.hum_min) / 85) * 100);
  $("humIdealBand").style.left = `${hiL}%`;
  $("humIdealBand").style.width = `${hiW}%`;

  // 处方签建议
  $("adviceList").innerHTML = tel.advices
    .slice(0, 2)
    .map((a) => {
      const btn =
        a.action && a.action !== "none"
          ? `<button class="rx-stamp-btn" onclick="triggerCare('${a.action}')">${a.tag}</button>`
          : "";
      return `<div class="rx-item ${a.level}"><span>${a.text}</span>${btn}</div>`;
    })
    .join("");

  if (data.auto_capture) {
    $("navFrameCount").textContent = String(data.auto_capture.frame_count).padStart(2, "0");
  }

  // 时序曲线更新
  if (!state.history.length || state.history[state.history.length - 1].ts !== tel.ts) {
    state.history.push(tel);
    if (state.history.length > 90) state.history.shift();
    drawEcoChart();
  }

  updateDevicePanel(data);
}

function updateDevicePanel(data) {
  const di = data.vision.device_info;
  const ds = data.vision.device_status;
  const rk = data.renke;
  $("devCamBadge").textContent = di.online ? "ISAPI ONLINE" : "FALLBACK";
  $("devModel").textContent = di.model || "--";
  $("devMac").textContent = di.mac || "--";
  $("devFw").textContent = `${di.firmware || "--"} / ${di.encoder || "--"}`;
  $("devCpu").textContent = ds.online ? `${ds.cpu_pct}%` : "--";
  $("devMem").textContent = ds.online ? `${ds.mem_used_mb} MB (${ds.mem_pct}%)` : "--";
  if (ds.online) {
    const mins = Math.floor(ds.uptime_sec / 60);
    $("devUptime").textContent = `${Math.floor(mins / 60)}h ${mins % 60}m`;
    $("devRtt").textContent = `${ds.rtt_ms} ms`;
  }
  $("renkeAddr").textContent = rk.terminal_addr;
  $("renkeBase").textContent = `${rk.baseline_temp.toFixed(2)}℃ / ${rk.baseline_hum.toFixed(2)}%RH`;
  $("renkeOnline").textContent = rk.hardware_online
    ? `硬件实时直连 (${rk.last_client_ip || "LAN"})`
    : rk.connected_clients > 0
      ? `TCP已连接 (${rk.last_client_ip}) · 等待首帧`
      : "离线基线融合（等待传感器接入）";
  $("renkePkts").textContent = rk.last_rx_time
    ? `${rk.packet_count} 帧 · ${rk.last_rx_time}`
    : `${rk.packet_count} 帧`;
  if ($("renkeLiveVal")) {
    $("renkeLiveVal").textContent = rk.hardware_online
      ? `${rk.raw_temp.toFixed(1)}℃ / ${rk.raw_hum.toFixed(1)}%RH`
      : "未收到实时帧（使用基线）";
  }
  if ($("renkeFrameType")) {
    $("renkeFrameType").textContent = rk.last_frame_type || "TCP:2404 监听中";
  }
  if ($("renkeProto")) {
    $("renkeProto").textContent = rk.protocol_name || "建大仁科 TCP 2.0 (2404)";
  }
  if ($("devRenkeBadge")) {
    $("devRenkeBadge").textContent = rk.hardware_online ? "RS-WS-ETH-6 在线" : "TCP 2404 监听中";
  }
  if ($("renkeLiveModeHint") && data.telemetry) {
    $("renkeLiveModeHint").textContent = data.telemetry.use_live_sensor
      ? rk.hardware_online
        ? "当前正同步 RS-WS-ETH-6 真实温湿度"
        : "已开启自动同步（接入传感器即刻切为实测）"
      : "当前处于工况演练模式，点击左侧可恢复真实读数";
  }
  $("lblEngineUsed").textContent = `当前：${data.ai.last_engine_used}`;

  document.querySelectorAll(".seg-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.persona === data.ai.persona_style);
  });
}

// ==================== 实验室记录仪绘图纸 Canvas 2D ====================
function drawEcoChart() {
  const canvas = $("ecoChart");
  if (!canvas || !state.history.length) return;
  const rect = canvas.parentElement.getBoundingClientRect();
  if (rect.width < 40) return;

  const dpr = window.devicePixelRatio || 1;
  canvas.width = Math.round(rect.width * dpr);
  canvas.height = Math.round(rect.height * dpr);
  const ctx = canvas.getContext("2d");
  ctx.scale(dpr, dpr);

  const W = rect.width;
  const H = rect.height;
  const pad = { l: 48, r: 48, t: 18, b: 30 };
  const pw = W - pad.l - pad.r;
  const ph = H - pad.t - pad.b;

  const isDark = document.documentElement.dataset.theme === "dark";
  const gridCol = isDark ? "rgba(238,233,220,0.07)" : "rgba(26,45,35,0.08)";
  const textCol = isDark ? "#8ea095" : "#6c7b71";
  const terra = isDark ? "#DF774F" : "#C85A32";
  const cobalt = isDark ? "#5DA6C2" : "#266078";
  const moss = isDark ? "#6CA87B" : "#366844";

  ctx.clearRect(0, 0, W, H);
  const pts = state.history;
  const n = pts.length;
  const xOf = (i) => pad.l + (n > 1 ? (i / (n - 1)) * pw : pw / 2);
  const yTemp = (t) => pad.t + (1 - (Math.max(12, Math.min(38, t)) - 12) / 26) * ph;
  const yPct = (v) => pad.t + (1 - Math.max(0, Math.min(100, v)) / 100) * ph;

  // 垂直细网格线（绘图纸记录仪质感）
  ctx.strokeStyle = gridCol;
  ctx.lineWidth = 1;
  for (let gx = 0; gx <= 10; gx++) {
    const x = pad.l + (gx / 10) * pw;
    ctx.beginPath(); ctx.moveTo(x, pad.t); ctx.lineTo(x, pad.t + ph); ctx.stroke();
  }

  // 物种适宜湿度带
  const bounds = state.full?.telemetry?.species_bounds;
  if (bounds) {
    const yTop = yPct(bounds.hum_max);
    const yBot = yPct(bounds.hum_min);
    ctx.fillStyle = isDark ? "rgba(93, 166, 194, 0.09)" : "rgba(38, 96, 120, 0.085)";
    ctx.fillRect(pad.l, yTop, pw, yBot - yTop);
    ctx.strokeStyle = isDark ? "rgba(93,166,194,0.3)" : "rgba(38,96,120,0.32)";
    ctx.setLineDash([4, 4]);
    ctx.beginPath();
    ctx.moveTo(pad.l, yTop); ctx.lineTo(W - pad.r, yTop);
    ctx.moveTo(pad.l, yBot); ctx.lineTo(W - pad.r, yBot);
    ctx.stroke();
    ctx.setLineDash([]);
  }

  // 水平网格与刻度
  ctx.font = "11px Consolas, monospace";
  for (let i = 0; i <= 4; i++) {
    const y = pad.t + (i / 4) * ph;
    ctx.strokeStyle = gridCol;
    ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(W - pad.r, y); ctx.stroke();
    ctx.fillStyle = terra;
    ctx.textAlign = "right";
    ctx.fillText((38 - i * 6.5).toFixed(0) + "°", pad.l - 8, y + 4);
    ctx.fillStyle = cobalt;
    ctx.textAlign = "left";
    ctx.fillText((100 - i * 25) + "%", W - pad.r + 8, y + 4);
  }

  ctx.fillStyle = textCol;
  ctx.textAlign = "center";
  const step = Math.max(1, Math.floor(n / 6));
  for (let i = 0; i < n; i += step) {
    ctx.fillText((pts[i].time_str || "").slice(-8), xOf(i), H - 8);
  }

  function strokeLine(accessor, yFn, color, dashed = false) {
    ctx.save();
    ctx.beginPath();
    pts.forEach((p, i) => {
      const x = xOf(i), y = yFn(accessor(p));
      if (i === 0) ctx.moveTo(x, y);
      else {
        const px = xOf(i - 1), py = yFn(accessor(pts[i - 1]));
        const cx = (px + x) / 2;
        ctx.bezierCurveTo(cx, py, cx, y, x, y);
      }
    });
    ctx.strokeStyle = color;
    ctx.lineWidth = dashed ? 1.8 : 2.4;
    if (dashed) ctx.setLineDash([5, 4]);
    ctx.stroke();
    ctx.restore();
  }

  strokeLine((p) => p.hum_pct, yPct, cobalt, false);
  strokeLine((p) => p.eco_score, yPct, moss, true);
  strokeLine((p) => p.temp_c, yTemp, terra, false);

  if (state.chartHoverIdx >= 0 && state.chartHoverIdx < n) {
    const idx = state.chartHoverIdx;
    const p = pts[idx];
    const x = xOf(idx);
    ctx.strokeStyle = isDark ? "rgba(238,233,220,0.35)" : "rgba(26,45,35,0.35)";
    ctx.setLineDash([3, 3]);
    ctx.beginPath(); ctx.moveTo(x, pad.t); ctx.lineTo(x, pad.t + ph); ctx.stroke();
    ctx.setLineDash([]);
    [[yTemp(p.temp_c), terra], [yPct(p.hum_pct), cobalt], [yPct(p.eco_score), moss]].forEach(([yy, cc]) => {
      ctx.beginPath(); ctx.arc(x, yy, 4.2, 0, Math.PI * 2);
      ctx.fillStyle = cc; ctx.fill();
      ctx.strokeStyle = "#FAF8F3"; ctx.lineWidth = 1.8; ctx.stroke();
    });
  }
}

function setupChartHover() {
  const canvas = $("ecoChart");
  const tip = $("chartTooltip");
  canvas.addEventListener("mousemove", (e) => {
    const rect = canvas.getBoundingClientRect();
    const n = state.history.length;
    if (n < 2) return;
    const relX = e.clientX - rect.left - 48;
    const pw = rect.width - 96;
    const idx = Math.max(0, Math.min(n - 1, Math.round((relX / pw) * (n - 1))));
    state.chartHoverIdx = idx;
    drawEcoChart();
    const p = state.history[idx];
    tip.innerHTML = `
      <div style="font-weight:800;margin-bottom:4px;border-bottom:1px dashed rgba(255,255,255,0.2);padding-bottom:3px;">${(p.time_str || "").slice(-8)} · ${p.visual_state || ""}</div>
      <div>TEMP: ${p.temp_c.toFixed(1)} °C</div>
      <div>HUM : ${p.hum_pct.toFixed(1)} %RH (VPD ${p.vpd_kpa.toFixed(2)})</div>
      <div>ECO : ${p.eco_score.toFixed(1)} / 100</div>
    `;
    tip.style.opacity = "1";
    const left = Math.min(rect.width - 210, Math.max(12, e.clientX - rect.left + 14));
    tip.style.left = `${left}px`;
    tip.style.top = "14px";
  });
  canvas.addEventListener("mouseleave", () => {
    state.chartHoverIdx = -1;
    tip.style.opacity = "0";
    drawEcoChart();
  });
  window.addEventListener("resize", () => drawEcoChart());
}

// ==================== 延时暗房 & 周报加载 ====================
async function loadTimelapseStudio() {
  const data = await (await fetch("/api/timelapse")).json();
  $("chkAutoCapture").checked = data.auto_capture.enabled;
  $("selCaptureInterval").value = String(data.auto_capture.interval_sec);
  renderFramesGrid(data.frames || []);
  renderGifsList(data.gifs || []);
}

function renderFramesGrid(frames) {
  $("framesTotalPill").textContent = `${frames.length} 帧`;
  $("navFrameCount").textContent = String(frames.length).padStart(2, "0");
  const grid = $("framesGrid");
  if (!frames.length) {
    grid.innerHTML = `<div class="empty-note">暂无抽帧记录，点击上方「立即水印抽帧」开始拍摄</div>`;
    return;
  }
  grid.innerHTML = frames
    .map(
      (f) => `
      <div class="frame-card" onclick="openLightbox('/media/frames/${f.filename}', '${f.time_str} · ${f.species_name} · ${f.temp_c}℃ / ${f.hum_pct}%RH · ${f.visual_state}')">
        <img src="/media/frames/${f.filename}" loading="lazy" alt="水印抽帧" />
        <div class="frame-meta">
          <strong>${f.time_str.slice(5)}</strong>
          <span>${f.temp_c}℃ / ${f.hum_pct}% · ${f.eco_score}PT</span>
        </div>
      </div>`
    )
    .join("");
}

function renderGifsList(gifs) {
  const list = $("pastGifsList");
  if (!gifs.length) {
    list.innerHTML = `<div class="empty-note">暂无历史合成动图</div>`;
    return;
  }
  showGifInStage(gifs[0]);
  list.innerHTML = gifs
    .map(
      (g) => `
      <div class="past-gif-row" onclick='showGifInStage(${JSON.stringify(g).replace(/'/g, "&apos;")})'>
        <div>
          <strong>${g.species_name} · ${g.frame_count} 帧 (${g.fps} FPS)</strong>
          <div class="mono-sm">${g.time_str} · 温 ${g.temp_range} · 湿 ${g.hum_range}</div>
        </div>
        <a class="mech-btn small" href="/media/timelapse/${g.filename}?download=1" onclick="event.stopPropagation()">下载</a>
      </div>`
    )
    .join("");
}

window.showGifInStage = function (g) {
  $("gifPreviewBox").innerHTML = `<img src="/media/timelapse/${g.filename}?t=${Date.now()}" alt="生长延时摄影GIF" />`;
  const dl = $("btnDownloadGif");
  dl.href = `/media/timelapse/${g.filename}?download=1`;
  dl.classList.remove("hidden");
  const strip = $("gifMetaStrip");
  strip.classList.remove("hidden");
  strip.innerHTML = `
    <span class="gif-meta-chip">FRAMES ${g.frame_count} · ${g.fps} FPS · ${g.duration_sec}s</span>
    <span class="gif-meta-chip">TEMP ${g.temp_range}</span>
    <span class="gif-meta-chip">HUM ${g.hum_range}</span>
    <span class="gif-meta-chip">AVG ECO ${g.avg_score}</span>
  `;
};

window.openLightbox = function (src, cap) {
  $("lightboxImg").src = src;
  $("lightboxCap").textContent = cap;
  $("lightbox").classList.remove("hidden");
};

async function loadReportsTab() {
  const [repData, dlgData, logData] = await Promise.all([
    fetch("/api/reports").then((r) => r.json()),
    fetch("/api/dialogues").then((r) => r.json()),
    fetch("/api/care_logs").then((r) => r.json()),
  ]);
  if (repData.reports && repData.reports.length) renderWeeklyReport(repData.reports[0]);

  $("dialogueFeed").innerHTML =
    (dlgData.dialogues || [])
      .slice()
      .reverse()
      .map(
        (d) => `
      <div class="dlg-row ${d.role}">
        <div class="dlg-head">
          <strong>${d.role === "user" ? "高安迪 主人" : d.species_name}</strong>
          <span>${d.time_str} · ${d.temp_c}℃ / ${d.hum_pct}%</span>
        </div>
        <div>${d.message}</div>
      </div>`
      )
      .join("") || `<div class="empty-note">暂无对话记录</div>`;

  $("careLogList").innerHTML =
    (logData.logs || [])
      .map(
        (l) => `
      <div class="dlg-row">
        <div class="dlg-head">
          <strong>${l.title}</strong>
          <span>${l.time_str}</span>
        </div>
        <div class="mono-sm">${l.detail}</div>
      </div>`
      )
      .join("") || `<div class="empty-note">暂未执行主动调控记录</div>`;
}

function renderWeeklyReport(item) {
  const r = item.report || {};
  const st = r.stats || {};
  $("reportSheet").innerHTML = `
    <div class="journal-banner">
      <div>
        <div class="jb-title">${r.title || item.title}</div>
        <div class="jb-sub">KEEPER: ${r.owner || "高安迪 (2025213502)"} // DATE: ${r.generated_at || item.time_str} // ENGINE: ${item.engine_type}</div>
      </div>
      <div class="jb-seal">
        <div class="jb-score">${r.avg_score ?? item.avg_score}</div>
        <div class="jb-grade">${r.overall_grade || "综合适宜度"}</div>
      </div>
    </div>
    <div class="report-stats-grid">
      <div class="rstat"><span>黄金适宜区间达标率</span><strong>${r.optimal_rate ?? 0}%</strong></div>
      <div class="rstat"><span>平均温度 / 波动</span><strong>${st.avg_temp ?? "--"}℃ (${st.temp_range ?? "--"})</strong></div>
      <div class="rstat"><span>平均湿度 / 平均 VPD</span><strong>${st.avg_hum ?? "--"}% · ${st.avg_vpd ?? "--"} kPa</strong></div>
      <div class="rstat"><span>水印抽帧 / 主动养护</span><strong>${st.frame_count ?? 0} 帧 · ${st.care_count ?? 0} 次</strong></div>
    </div>
    <div class="report-cols">
      <div class="rbox"><h4>01 · 生态状态亮点</h4><ul>${(r.highlights || []).map((x) => `<li>${x}</li>`).join("")}</ul></div>
      <div class="rbox"><h4>02 · 环境风险诊断</h4><ul>${(r.risks || []).map((x) => `<li>${x}</li>`).join("")}</ul></div>
      <div class="rbox"><h4>03 · 下阶段养护计划</h4><ul>${(r.next_plan || []).map((x) => `<li>${x}</li>`).join("")}</ul></div>
    </div>
    <div class="report-letter"><strong>来自微生态伙伴的寄语：</strong><br/>${r.closing_note || ""}</div>
  `;
}

window.triggerCare = async function (action) {
  const res = await apiPost("/api/care", { action });
  if (res.ok) {
    updateUI(res.state);
    showToast(`已执行：${res.care.title}`);
  }
};

// ==================== 自定义植物 / 小动物登记弹窗逻辑（含实时 Q 版名称匹配预览） ====================
function updateModalPreview() {
  const name = ($("inpSpName")?.value || "").trim();
  const latin = ($("inpSpLatin")?.value || "").trim();
  const rawTheme = state.modalVariantSeed > 0
    ? `${state.modalAvatarTheme}:${state.modalVariantSeed}`
    : state.modalAvatarTheme;

  const rendered = renderMascotSVG(
    "preview",
    "happy",
    state.modalEcoType,
    rawTheme,
    name || (state.modalEcoType === "pet" ? "可爱小宠" : "桌面绿植"),
    latin
  );
  if ($("modalMascotPreview")) {
    $("modalMascotPreview").innerHTML = rendered.svg;
  }
  const m = rendered.match;
  if ($("modalMatchTitle")) {
    if (!name) {
      $("modalMatchTitle").textContent = state.modalEcoType === "pet"
        ? "输入小动物名称，自动匹配专属 Q 版形象"
        : "输入植物名称，自动匹配专属 Q 版形象";
    } else if (m.matchedByName) {
      $("modalMatchTitle").textContent = `已根据「${name}」智能匹配：${m.label} Q 版形象`;
    } else if (state.modalAvatarTheme !== "auto") {
      $("modalMatchTitle").textContent = `已选定专属 Q 版形象：${m.label}`;
    } else {
      $("modalMatchTitle").textContent = `已为「${name}」生成专属定制 Q 版形象`;
    }
  }
  if ($("modalMatchPill")) {
    $("modalMatchPill").textContent = m.matchedByName
      ? `命中物种 · ${m.label}`
      : state.modalAvatarTheme === "auto"
        ? `名称专属生成 · 款式 #${(state.modalVariantSeed % 10) + 1}`
        : `指定画风 · ${m.label}`;
  }
}

function renderModalControls(ecoType) {
  state.modalEcoType = ecoType === "pet" ? "pet" : "plant";
  document.querySelectorAll("#spTypeToggle .type-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.ecotype === state.modalEcoType);
  });

  const themes = (window.EcoMascot?.THEME_OPTIONS || { plant: [], pet: [] })[state.modalEcoType] || [];
  if (!themes.some((t) => t.id === state.modalAvatarTheme)) {
    state.modalAvatarTheme = "auto";
  }
  const sel = $("selSpTheme");
  if (sel) {
    sel.innerHTML = themes
      .map((t) => `<option value="${t.id}"${t.id === state.modalAvatarTheme ? " selected" : ""}>${t.label}</option>`)
      .join("");
  }

  const presets = CUSTOM_PRESETS[state.modalEcoType];
  $("spPresetChips").innerHTML = presets
    .map(
      (p, idx) => `<button type="button" class="preset-chip" data-preset-idx="${idx}">${escHtml(p.name)}</button>`
    )
    .join("");

  if (state.modalEcoType === "pet") {
    $("inpSpName").placeholder = "例如：橘猫 · 蛋黄 / 柯基 / 垂耳兔 / 仓鼠";
    $("inpSpLatin").placeholder = "例如：Felis catus（选填）";
    $("inpSpTag").placeholder = "例如：桌面毛茸小宠（选填）";
    $("inpSpTip").placeholder = "例如：怕热怕潮，温度偏高时注意通风降温。";
  } else {
    $("inpSpName").placeholder = "例如：仙人掌 / 向日葵 / 玫瑰 / 草莓 / 多肉桃蛋";
    $("inpSpLatin").placeholder = "例如：Cactaceae（选填）";
    $("inpSpTag").placeholder = "例如：桌面观叶绿植（选填）";
    $("inpSpTip").placeholder = "例如：喜温暖散射光，浇水见干见湿。";
  }
  updateModalPreview();
}

function applyPresetToForm(p) {
  $("inpSpName").value = p.name;
  $("inpSpLatin").value = p.latin;
  $("inpSpTag").value = p.tag;
  $("inpSpTmin").value = p.tmin;
  $("inpSpTmax").value = p.tmax;
  $("inpSpHmin").value = p.hmin;
  $("inpSpHmax").value = p.hmax;
  $("inpSpLmin").value = p.lmin;
  $("inpSpLmax").value = p.lmax;
  $("inpSpTip").value = p.tip;
  state.modalAvatarTheme = p.theme || "auto";
  state.modalVariantSeed = 0;
  if ($("selSpTheme")) $("selSpTheme").value = state.modalAvatarTheme;
  updateModalPreview();
}

function openCustomSpeciesModal() {
  $("customSpeciesForm").reset();
  state.modalAvatarTheme = "auto";
  state.modalVariantSeed = 0;
  renderModalControls("plant");
  $("inpSpTmin").value = 18;
  $("inpSpTmax").value = 28;
  $("inpSpHmin").value = 45;
  $("inpSpHmax").value = 75;
  $("inpSpLmin").value = 250;
  $("inpSpLmax").value = 1500;
  $("customSpeciesModal").classList.remove("hidden");
  updateModalPreview();
  setTimeout(() => $("inpSpName").focus(), 40);
}

function closeCustomSpeciesModal() {
  $("customSpeciesModal").classList.add("hidden");
}

function openDeleteConfirmModal(speciesId) {
  if (state.speciesList.length <= 1) {
    showToast("至少需保留 1 个观测标本，请先添加新物种后再删除");
    return;
  }
  const sp = state.speciesList.find((x) => x.id === speciesId);
  if (!sp) return;
  state.pendingDeleteId = sp.id;
  const tip = sp.is_custom
    ? `确定要删除自定义标本「${sp.name}」吗？删除后将自动切换至其他观测标本。`
    : `确定要删除标本「${sp.name}」吗？后续如需找回，可在「+ 添加物种」弹窗左下角一键恢复默认标本。`;
  $("deleteConfirmText").textContent = tip;
  $("deleteConfirmModal").classList.remove("hidden");
}

function closeDeleteConfirmModal() {
  state.pendingDeleteId = "";
  $("deleteConfirmModal").classList.add("hidden");
}

function bindEvents() {
  document.querySelectorAll(".folder-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      const tab = btn.dataset.tab;
      state.activeTab = tab;
      document.querySelectorAll(".folder-tab").forEach((b) => b.classList.toggle("active", b === btn));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.toggle("active", p.id === `tab-${tab}`));
      if (tab === "overview") setTimeout(drawEcoChart, 40);
      if (tab === "timelapse") loadTimelapseStudio();
      if (tab === "reports") loadReportsTab();
    });
  });

  // 事件委托处理所有物种铭牌点击与删除
  $("speciesListWrap").addEventListener("click", async (e) => {
    const delBtn = e.target.closest("[data-del-species]");
    if (delBtn) {
      e.stopPropagation();
      openDeleteConfirmModal(delBtn.dataset.delSpecies);
      return;
    }

    const btn = e.target.closest(".plaque-btn");
    if (!btn) return;
    const targetId = btn.dataset.species;
    $("speciesListWrap").querySelectorAll(".plaque-btn").forEach((b) => {
      b.classList.toggle("active", b === btn);
    });
    const res = await apiPost("/api/species", { species_id: targetId });
    if (res.ok) {
      updateUI(res.state);
      showToast(`切换观测标本：${res.species.name}`);
    } else if (res.error) {
      showToast(res.error);
    }
  });

  // SPECIMEN 栏「− 删除标本」按钮 & 确认删除弹窗
  if ($("btnDeleteSpecies")) {
    $("btnDeleteSpecies").addEventListener("click", () => {
      const activeId = state.full?.telemetry?.species_id || state.speciesList[0]?.id;
      if (activeId) openDeleteConfirmModal(activeId);
    });
  }
  if ($("btnCloseDeleteModal")) $("btnCloseDeleteModal").addEventListener("click", closeDeleteConfirmModal);
  if ($("btnCancelDelete")) $("btnCancelDelete").addEventListener("click", closeDeleteConfirmModal);
  if ($("deleteConfirmModal")) {
    $("deleteConfirmModal").addEventListener("click", (e) => {
      if (e.target === $("deleteConfirmModal")) closeDeleteConfirmModal();
    });
  }
  if ($("btnConfirmDelete")) {
    $("btnConfirmDelete").addEventListener("click", async () => {
      const sid = state.pendingDeleteId;
      if (!sid) return;
      const btn = $("btnConfirmDelete");
      btn.disabled = true;
      btn.textContent = "删除中...";
      try {
        const res = await apiPost("/api/species/delete", { species_id: sid });
        if (res.ok) {
          closeDeleteConfirmModal();
          updateUI(res.state);
          showToast(`已删除标本：${res.deleted_name || sid}`);
        } else {
          showToast(res.error || "删除失败");
        }
      } finally {
        btn.disabled = false;
        btn.textContent = "确认删除";
      }
    });
  }

  if ($("btnRestoreDefaults")) {
    $("btnRestoreDefaults").addEventListener("click", async () => {
      const res = await apiPost("/api/species/restore_defaults");
      if (res.ok) {
        closeCustomSpeciesModal();
        updateUI(res.state);
        showToast("已恢复全部默认内置标本");
      }
    });
  }

  // 语态切换（软萌语态 / 傲娇管家 / 博物志）
  document.querySelectorAll(".seg-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      document.querySelectorAll(".seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
      const res = await apiPost("/api/ai/config", { persona_style: btn.dataset.persona });
      if (res.ok) {
        updateUI(res.state);
        showToast(`语态切换：${btn.textContent}`);
      } else if (res.error) {
        showToast(res.error);
      }
    });
  });

  // 添加自定义植物 / 小动物弹窗
  $("btnAddSpecies").addEventListener("click", openCustomSpeciesModal);
  $("btnCloseSpeciesModal").addEventListener("click", closeCustomSpeciesModal);
  $("btnCancelSpeciesModal").addEventListener("click", closeCustomSpeciesModal);
  $("customSpeciesModal").addEventListener("click", (e) => {
    if (e.target === $("customSpeciesModal")) closeCustomSpeciesModal();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      closeCustomSpeciesModal();
      closeDeleteConfirmModal();
      $("lightbox").classList.add("hidden");
    }
  });

  $("spTypeToggle").addEventListener("click", (e) => {
    const btn = e.target.closest(".type-btn");
    if (!btn) return;
    const nextType = btn.dataset.ecotype;
    renderModalControls(nextType);
    if (nextType === "pet") {
      $("inpSpTmin").value = 22;
      $("inpSpTmax").value = 28;
      $("inpSpHmin").value = 40;
      $("inpSpHmax").value = 65;
      $("inpSpLmin").value = 100;
      $("inpSpLmax").value = 800;
    } else {
      $("inpSpTmin").value = 18;
      $("inpSpTmax").value = 28;
      $("inpSpHmin").value = 45;
      $("inpSpHmax").value = 75;
      $("inpSpLmin").value = 250;
      $("inpSpLmax").value = 1500;
    }
  });

  $("spPresetChips").addEventListener("click", (e) => {
    const chip = e.target.closest(".preset-chip");
    if (!chip) return;
    const preset = CUSTOM_PRESETS[state.modalEcoType]?.[Number(chip.dataset.presetIdx)];
    if (preset) applyPresetToForm(preset);
  });

  $("inpSpName").addEventListener("input", updateModalPreview);
  $("inpSpLatin").addEventListener("input", updateModalPreview);
  if ($("selSpTheme")) {
    $("selSpTheme").addEventListener("change", () => {
      state.modalAvatarTheme = $("selSpTheme").value || "auto";
      state.modalVariantSeed = 0;
      updateModalPreview();
    });
  }
  if ($("btnCycleVariant")) {
    $("btnCycleVariant").addEventListener("click", () => {
      const themes = (window.EcoMascot?.THEME_OPTIONS || { plant: [], pet: [] })[state.modalEcoType] || [];
      const curName = ($("inpSpName")?.value || "").trim();
      const matched = window.EcoMascot?.matchSpeciesStyle(curName, state.modalEcoType, "auto");
      if (state.modalAvatarTheme === "auto" && matched && !matched.matchedByName) {
        state.modalVariantSeed = (state.modalVariantSeed + 1) % 20;
      } else {
        // 如果已命中固定原型，则在全部 Q 版形象中顺次切换预览！
        const idx = themes.findIndex((t) => t.id === state.modalAvatarTheme);
        const next = themes[(idx + 1) % themes.length];
        state.modalAvatarTheme = next ? next.id : "auto";
        state.modalVariantSeed = 0;
        if ($("selSpTheme")) $("selSpTheme").value = state.modalAvatarTheme;
      }
      updateModalPreview();
    });
  }

  $("customSpeciesForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const tmin = Number($("inpSpTmin").value);
    const tmax = Number($("inpSpTmax").value);
    const hmin = Number($("inpSpHmin").value);
    const hmax = Number($("inpSpHmax").value);
    const lmin = Number($("inpSpLmin").value);
    const lmax = Number($("inpSpLmax").value);
    if (tmin >= tmax) return showToast("温度上限必须大于温度下限");
    if (hmin >= hmax) return showToast("湿度上限必须大于湿度下限");
    if (lmin >= lmax) return showToast("光照上限必须大于光照下限");

    const submitBtn = $("btnSubmitSpecies");
    submitBtn.disabled = true;
    submitBtn.textContent = "保存中...";
    try {
      const finalTheme = state.modalVariantSeed > 0
        ? `${state.modalAvatarTheme}:${state.modalVariantSeed}`
        : state.modalAvatarTheme;
      const res = await apiPost("/api/species/custom", {
        name: $("inpSpName").value.trim(),
        eco_type: state.modalEcoType,
        latin: $("inpSpLatin").value.trim(),
        tag: $("inpSpTag").value.trim(),
        avatar_theme: finalTheme,
        temp_min: tmin,
        temp_max: tmax,
        hum_min: hmin,
        hum_max: hmax,
        lux_min: lmin,
        lux_max: lmax,
        care_tip: $("inpSpTip").value.trim(),
      });
      if (res.ok) {
        closeCustomSpeciesModal();
        updateUI(res.state);
        showToast(`已成功登记并切换至：${res.species.name}`);
      } else {
        showToast(res.error || "保存失败");
      }
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = "保存并切换至该伙伴";
    }
  });

  if ($("btnUseLiveSensor")) {
    $("btnUseLiveSensor").addEventListener("click", async () => {
      const res = await apiPost("/api/sensor/mode", { use_live_sensor: true });
      if (res.ok) {
        updateUI(res.state);
        const online = res.state?.renke?.hardware_online;
        showToast(online ? "已切换至建大仁科传感器实时物理读数" : "已恢复实时同步模式（等待传感器上报）");
      }
    });
  }

  $("btnDiagnoseNow").addEventListener("click", async () => {
    showToast("正在执行光学采样与微气候联合体检...");
    const res = await apiPost("/api/diagnose");
    if (res.ok) {
      updateUI(res.state);
      showToast("视觉体检完毕，已更新第一人称手账便签并存档水印帧");
    }
  });

  $("chatForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const inp = $("chatInput");
    const msg = inp.value.trim();
    if (!msg) return;
    inp.value = "";
    const res = await apiPost("/api/chat", { message: msg });
    if (res.ok && res.reply) {
      state.lastBubbleId = null;
      if (state.full) {
        state.full.bubble = res.reply;
        updateUI(state.full);
      }
    }
  });

  document.querySelectorAll(".keycap-btn").forEach((btn) => {
    btn.addEventListener("click", () => triggerCare(btn.dataset.care));
  });

  document.querySelectorAll(".rig-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const res = await apiPost("/api/scenario", { scenario: btn.dataset.scenario });
      if (res.ok) {
        updateUI(res.state);
        showToast(`工况切换：${res.scenario.scenario_name}`);
      }
    });
  });

  $("btnToggleCV").addEventListener("click", async () => {
    const cur = state.full?.vision?.show_cv_overlay ?? true;
    const res = await apiPost("/api/vision/options", { show_cv_overlay: !cur });
    if (res.ok) showToast(!cur ? "已开启 OpenCV 识别框线" : "已隐藏 OpenCV 识别框线");
  });
  $("btnToggleStream").addEventListener("click", async () => {
    const cur = state.full?.vision?.stream_channel || "102";
    const next = cur === "102" ? "101" : "102";
    const res = await apiPost("/api/vision/options", { stream_channel: next });
    if (res.ok) showToast(next === "101" ? "已切换海康 1080P 主码流" : "已切换海康流畅子码流");
  });
  $("btnQuickSnap").addEventListener("click", async () => {
    const res = await apiPost("/api/timelapse/capture");
    if (res.ok) {
      $("navFrameCount").textContent = String(res.frames.length).padStart(2, "0");
      showToast(`快门已记录水印原帧 (${res.frame.temp_c}℃ / ${res.frame.hum_pct}%)`);
    }
  });

  $("chkAutoCapture").addEventListener("change", () =>
    apiPost("/api/timelapse/config", { enabled: $("chkAutoCapture").checked })
  );
  $("selCaptureInterval").addEventListener("change", () =>
    apiPost("/api/timelapse/config", { interval_sec: Number($("selCaptureInterval").value) })
  );
  $("btnManualCapture").addEventListener("click", async () => {
    const res = await apiPost("/api/timelapse/capture");
    if (res.ok) {
      renderFramesGrid(res.frames);
      showToast("水印抽帧已加入印样墙");
    }
  });
  $("btnSynthGif").addEventListener("click", async () => {
    const btn = $("btnSynthGif");
    btn.disabled = true;
    btn.textContent = "正在暗房合成...";
    try {
      const res = await apiPost("/api/timelapse/synthesize", { fps: Number($("selGifFps").value) });
      if (res.ok) {
        renderGifsList(res.gifs);
        showToast(`延时摄影 GIF 合成完毕（共 ${res.gif.frame_count} 帧）`);
      } else {
        showToast(res.error || "合成失败");
      }
    } finally {
      btn.disabled = false;
      btn.textContent = "一键合成生长 GIF";
    }
  });

  $("btnGenReport").addEventListener("click", async () => {
    const btn = $("btnGenReport");
    btn.disabled = true;
    btn.textContent = "正在汇总周报...";
    try {
      const res = await apiPost("/api/reports/generate");
      if (res.ok) {
        renderWeeklyReport(res.report);
        showToast("最新生态生长手账周报已生成");
      }
    } finally {
      btn.disabled = false;
      btn.textContent = "生成最新生长周报";
    }
  });

  ["Bright", "Contrast", "Sat"].forEach((k) => {
    $(`rng${k}`).addEventListener("input", () => {
      $(`val${k}`).textContent = $(`rng${k}`).value;
    });
  });
  $("btnApplyColor").addEventListener("click", async () => {
    const res = await apiPost("/api/camera/control", {
      cmd: "color",
      brightness: Number($("rngBright").value),
      contrast: Number($("rngContrast").value),
      saturation: Number($("rngSat").value),
    });
    showToast(res.ok ? "ISAPI 画质寄存器写入成功" : "摄像机离线或写入失败");
  });
  $("btnSyncTime").addEventListener("click", async () => {
    const res = await apiPost("/api/camera/control", { cmd: "sync_time" });
    showToast(res.ok ? "设备 OSD 时钟同步成功" : "校时失败");
  });
  document.querySelectorAll("[data-ircut]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const res = await apiPost("/api/camera/control", { cmd: "ircut", mode: btn.dataset.ircut });
      showToast(res.ok ? `IR-Cut 模式切换：${btn.textContent}` : "切换失败");
    });
  });
  $("chkDemoVideo").addEventListener("change", async () => {
    await apiPost("/api/vision/options", { force_demo_video: $("chkDemoVideo").checked });
    showToast($("chkDemoVideo").checked ? "已切换至离线演示画布" : "已切回海康 RTSP 实时流");
  });

  $("btnSaveVlm").addEventListener("click", async () => {
    const res = await apiPost("/api/ai/config", {
      vlm_enabled: $("chkVlmEnable").checked,
      vlm_base_url: $("inpVlmUrl").value,
      vlm_model: $("inpVlmModel").value,
      vlm_api_key: $("inpVlmKey").value,
    });
    if (res.ok) {
      updateUI(res.state);
      showToast("多模态引擎配置已保存");
    }
  });

  $("btnThemeToggle").addEventListener("click", () => {
    const cur = document.documentElement.dataset.theme;
    const next = cur === "light" ? "dark" : "light";
    document.documentElement.dataset.theme = next;
    $("themeLabel").textContent = next === "dark" ? "白昼" : "暗室";
    drawEcoChart();
  });

  $("lightboxClose").addEventListener("click", () => $("lightbox").classList.add("hidden"));
  $("lightbox").addEventListener("click", (e) => {
    if (e.target === $("lightbox")) $("lightbox").classList.add("hidden");
  });
}

async function bootstrap() {
  bindEvents();
  setupChartHover();
  try {
    const [histRes, stRes] = await Promise.all([
      fetch("/api/history?limit=80").then((r) => r.json()),
      fetch("/api/state").then((r) => r.json()),
    ]);
    state.history = histRes.records || [];
    updateUI(stRes);
    drawEcoChart();
  } catch (e) {
    console.error("Bootstrap error:", e);
  }
  const es = new EventSource("/api/stream");
  es.onmessage = (evt) => {
    try {
      updateUI(JSON.parse(evt.data));
    } catch (e) {}
  };
}

bootstrap();

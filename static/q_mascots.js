/**
 * 植语 · ECOBUDDY — 智能名称匹配 Q 版博物精灵插画引擎 (q_mascots.js)
 * 根据植物/小动物名称智能匹配对应物种形态，生成独一无二的 Q 版拟人化矢量插画；
 * 支持 14+ 种常见植物、10+ 种常见小动物精准形态，以及任意未收录名称的确定性专属 Q 版生成。
 * 设计制作：高安迪 | 班级：2025215112 | 学号：2025213502
 */

(function () {
  const INK = "#1A2D23";

  // 稳定哈希：让任意自定义名称都拥有固定且不撞款的专属 Q 版特征
  function hashStr(str) {
    let h = 2166136261;
    const s = String(str || "ecobuddy");
    for (let i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return h >>> 0;
  }

  // ==================== 名称 -> Q版物种原型智能匹配规则 ====================
  const PLANT_RULES = [
    { id: "monstera", label: "龟背竹", keys: ["龟背竹", "龟背", "春羽", "龟宝", "monstera"] },
    { id: "pothos", label: "绿萝藤蔓", keys: ["绿萝", "黄金葛", "常春藤", "吊竹梅", "爬藤", "藤蔓", "小绿", "pothos", "ivy"] },
    { id: "cactus", label: "仙人掌", keys: ["仙人掌", "仙人球", "仙人柱", "量天尺", "霸王树", "金琥", "cactus"] },
    { id: "succulent", label: "多肉萌球", keys: ["多肉", "桃蛋", "玉露", "熊童子", "景天", "法师", "生石花", "肉肉", "佛珠", "succulent", "graptopetalum", "echeveria"] },
    { id: "sunflower", label: "向日葵", keys: ["向日葵", "太阳花", "雏菊", "小雏菊", "菊花", "金盏", "玛格丽特", "sunflower", "daisy"] },
    { id: "rose", label: "玫瑰月季", keys: ["玫瑰", "月季", "牡丹", "芍药", "山茶", "茶花", "康乃馨", "海棠", "蔷薇", "rose", "peony"] },
    { id: "tulip", label: "郁金香", keys: ["郁金香", "百合", "风信子", "水仙", "铃兰", "洋桔梗", "鸢尾", "tulip", "lily"] },
    { id: "orchid", label: "蝴蝶兰", keys: ["蝴蝶兰", "兰花", "君子兰", "文心兰", "石斛", "茉莉", "栀子", "绣球", "薰衣草", "orchid", "lavender"] },
    { id: "bamboo", label: "翠竹发财树", keys: ["竹", "富贵竹", "文竹", "发财树", "招财", "平安树", "幸福树", "散尾葵", "琴叶榕", "天堂鸟", "鹤望兰", "bamboo", "pachira"] },
    { id: "aloe", label: "芦荟吊兰", keys: ["芦荟", "虎皮兰", "虎尾兰", "吊兰", "龙舌兰", "剑兰", "龙血树", "aloe", "sansevieria"] },
    { id: "strawberry", label: "莓果萌植", keys: ["草莓", "番茄", "小番茄", "圣女果", "辣椒", "蓝莓", "柠檬", "橘", "柑", "桔", "樱桃", "薄荷", "罗勒", "迷迭香", "strawberry", "tomato", "mint"] },
    { id: "bonsai", label: "禅意盆景", keys: ["盆景", "松", "柏", "枫", "银杏", "樱花", "梅花", "桃花", "榕树", "小叶榕", "橄榄", "bonsai", "pine", "sakura"] },
    { id: "lotus", label: "水培碗莲", keys: ["荷花", "莲花", "碗莲", "睡莲", "铜钱草", "水培", "浮萍", "lotus", "waterlily"] },
    { id: "moss", label: "苔藓生态瓶", keys: ["苔藓", "微景观", "生态瓶", "蕨", "铁线蕨", "狼尾蕨", "猪笼草", "捕蝇草", "蘑菇", "菌", "moss", "fern", "terrarium"] },
  ];

  const PET_RULES = [
    { id: "gecko", label: "豹纹守宫", keys: ["守宫", "壁虎", "蜥蜴", "鬃狮", "变色龙", "变色", "爬宠", "斑斑", "gecko", "lizard"] },
    { id: "treefrog", label: "雨林树蛙", keys: ["树蛙", "青蛙", "角蛙", "老爷树蛙", "蛙", "蟾", "叮咚", "frog", "litoria"] },
    { id: "hamster", label: "仓鼠毛球", keys: ["仓鼠", "布丁", "金丝熊", "银狐", "三线", "花枝鼠", "豚鼠", "荷兰猪", "龙猫", "松鼠", "蜜袋鼯", "hamster", "chinchilla"] },
    { id: "cat", label: "软萌小猫", keys: ["猫", "咪", "橘猫", "布偶", "英短", "美短", "狸花", "三花", "奶牛猫", "cat", "kitty"] },
    { id: "dog", label: "活力小狗", keys: ["狗", "汪", "柯基", "柴犬", "泰迪", "金毛", "萨摩耶", "比熊", "博美", "修勾", "dog", "puppy", "corgi"] },
    { id: "rabbit", label: "长耳萌兔", keys: ["兔", "垂耳兔", "侏儒兔", "白兔", "玉兔", "rabbit", "bunny"] },
    { id: "bird", label: "团子萌鸟", keys: ["鹦鹉", "玄凤", "虎皮", "牡丹", "文鸟", "金丝雀", "鸟", "雀", "鸽", "鸭", "柯尔鸭", "小鸡", "bird", "parrot", "duck"] },
    { id: "turtle", label: "萌趣小龟", keys: ["龟", "乌龟", "巴西龟", "草龟", "陆龟", "蛋龟", "麝香龟", "团子", "turtle", "tortoise"] },
    { id: "fish", label: "水族小鱼", keys: ["鱼", "斗鱼", "金鱼", "孔雀鱼", "锦鲤", "斑马鱼", "灯鱼", "热带鱼", "虾", "水母", "螺", "fish", "betta", "koi"] },
    { id: "hedgehog", label: "刺猬圆团", keys: ["刺猬", "小刺猬", "hedgehog"] },
  ];

  const THEME_OPTIONS = {
    plant: [
      { id: "auto", label: "按名称自动匹配" },
      { id: "pothos", label: "绿萝藤蔓" },
      { id: "monstera", label: "龟背竹" },
      { id: "cactus", label: "仙人掌" },
      { id: "succulent", label: "多肉" },
      { id: "sunflower", label: "向日葵" },
      { id: "rose", label: "玫瑰花卉" },
      { id: "tulip", label: "郁金香" },
      { id: "orchid", label: "蝴蝶兰" },
      { id: "bamboo", label: "竹/发财树" },
      { id: "aloe", label: "芦荟/吊兰" },
      { id: "strawberry", label: "草莓蔬果" },
      { id: "bonsai", label: "禅意盆景" },
      { id: "lotus", label: "水培碗莲" },
      { id: "moss", label: "苔藓微景观" },
    ],
    pet: [
      { id: "auto", label: "按名称自动匹配" },
      { id: "hamster", label: "仓鼠小宠" },
      { id: "cat", label: "萌系小猫" },
      { id: "dog", label: "活力小狗" },
      { id: "rabbit", label: "长耳萌兔" },
      { id: "bird", label: "玄凤萌鸟" },
      { id: "gecko", label: "豹纹守宫" },
      { id: "treefrog", label: "雨林树蛙" },
      { id: "turtle", label: "萌趣小龟" },
      { id: "fish", label: "水族小鱼" },
      { id: "hedgehog", label: "小刺猬" },
    ],
  };

  function parseThemeSpec(rawTheme) {
    const t = String(rawTheme || "auto").trim().toLowerCase();
    const parts = t.split(":");
    const base = parts[0] || "auto";
    const seedOffset = parts.length > 1 ? parseInt(parts[1], 10) || 0 : 0;
    return { base, seedOffset };
  }

  function matchSpeciesStyle(name, ecoType = "plant", rawTheme = "auto", latin = "") {
    const isPet = ecoType === "pet";
    const { base, seedOffset } = parseThemeSpec(rawTheme);
    const rules = isPet ? PET_RULES : PLANT_RULES;
    const text = `${name || ""} ${latin || ""}`.toLowerCase();
    const h = (hashStr(`${name || ""}|${latin || ""}|${ecoType}`) + seedOffset * 2654435761) >>> 0;

    // 显式指定具体原型时直接使用（但保留 legacy 'foliage'/'flower' 优先按名称细化！）
    if (base && base !== "auto" && base !== "foliage" && base !== "flower") {
      const found = rules.find((r) => r.id === base);
      if (found) {
        return { archetype: found.id, label: found.label, matchedByName: false, seed: h, isPet };
      }
    }

    // 优先按名称关键词智能匹配对应植物/动物
    for (const rule of rules) {
      if (rule.keys.some((k) => text.includes(k))) {
        return { archetype: rule.id, label: rule.label, matchedByName: true, seed: h, isPet };
      }
    }

    if (base === "flower") {
      const fPool = ["rose", "tulip", "sunflower", "orchid"];
      const picked = fPool[h % fPool.length];
      return { archetype: picked, label: "专属花卉", matchedByName: false, seed: h, isPet: false };
    }

    // 未命中预设关键词：生成基于名称哈希的专属定制 Q 版植物/小动物，确保不同名字绝不撞脸！
    return {
      archetype: isPet ? "custom_pet" : "custom_plant",
      label: isPet ? "名称专属萌宠" : "名称专属植物",
      matchedByName: false,
      seed: h,
      isPet,
    };
  }

  // ==================== 通用 Q 版表情与情绪小组件 ====================
  function chibiEyes(lx, rx, y, mood, r = 4.2) {
    if (mood === "happy") {
      return `
        <path d="M${lx - r} ${y + 1} Q${lx} ${y - r - 1} ${lx + r} ${y + 1}" stroke="${INK}" stroke-width="2.4" stroke-linecap="round" fill="none"/>
        <path d="M${rx - r} ${y + 1} Q${rx} ${y - r - 1} ${rx + r} ${y + 1}" stroke="${INK}" stroke-width="2.4" stroke-linecap="round" fill="none"/>
      `;
    }
    if (mood === "thirsty") {
      return `
        <g class="eye-blink">
          <circle cx="${lx}" cy="${y}" r="${r}" fill="${INK}"/>
          <circle cx="${rx}" cy="${y}" r="${r}" fill="${INK}"/>
          <circle cx="${lx - 1.2}" cy="${y - 1.3}" r="1.5" fill="#FFF"/>
          <circle cx="${rx - 1.2}" cy="${y - 1.3}" r="1.5" fill="#FFF"/>
          <circle cx="${lx + 1.4}" cy="${y + 1.4}" r="0.9" fill="#FFF" opacity="0.85"/>
          <circle cx="${rx + 1.4}" cy="${y + 1.4}" r="0.9" fill="#FFF" opacity="0.85"/>
        </g>
        <path d="M${lx - 4} ${y - 6} L${lx + 3} ${y - 7.5}" stroke="${INK}" stroke-width="1.4" stroke-linecap="round"/>
        <path d="M${rx + 4} ${y - 6} L${rx - 3} ${y - 7.5}" stroke="${INK}" stroke-width="1.4" stroke-linecap="round"/>
      `;
    }
    if (mood === "hot" || mood === "alert") {
      return `
        <path d="M${lx - 3.5} ${y - 3} L${lx + 3} ${y} L${lx - 3.5} ${y + 3}" stroke="${INK}" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
        <path d="M${rx + 3.5} ${y - 3} L${rx - 3} ${y} L${rx + 3.5} ${y + 3}" stroke="${INK}" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
      `;
    }
    return `
      <g class="eye-blink">
        <circle cx="${lx}" cy="${y}" r="${r}" fill="${INK}"/>
        <circle cx="${rx}" cy="${y}" r="${r}" fill="${INK}"/>
        <circle cx="${lx - 1.2}" cy="${y - 1.3}" r="1.5" fill="#FFF"/>
        <circle cx="${rx - 1.2}" cy="${y - 1.3}" r="1.5" fill="#FFF"/>
        <circle cx="${lx + 1.4}" cy="${y + 1.3}" r="0.8" fill="#FFF" opacity="0.8"/>
        <circle cx="${rx + 1.4}" cy="${y + 1.3}" r="0.8" fill="#FFF" opacity="0.8"/>
      </g>
    `;
  }

  function chibiMouth(cx, y, mood) {
    if (mood === "happy") {
      return `<path d="M${cx - 6} ${y - 1} Q${cx} ${y + 7} ${cx + 6} ${y - 1} Z" fill="#E57A66" stroke="${INK}" stroke-width="1.6" stroke-linejoin="round"/>`;
    }
    if (mood === "thirsty") {
      return `<path d="M${cx - 5.5} ${y + 3} Q${cx} ${y - 3} ${cx + 5.5} ${y + 3}" stroke="${INK}" stroke-width="2" stroke-linecap="round" fill="none"/>`;
    }
    if (mood === "hot" || mood === "alert") {
      return `<ellipse cx="${cx}" cy="${y + 1}" rx="4.2" ry="3.2" fill="#E57A66" stroke="${INK}" stroke-width="1.6"/>`;
    }
    if (mood === "cold") {
      return `<path d="M${cx - 6} ${y + 1} L${cx - 3} ${y - 1} L${cx} ${y + 1} L${cx + 3} ${y - 1} L${cx + 6} ${y + 1}" stroke="${INK}" stroke-width="1.9" stroke-linecap="round" fill="none"/>`;
    }
    return `<path d="M${cx - 5.5} ${y} Q${cx - 2.5} ${y + 4} ${cx} ${y + 0.5} Q${cx + 2.5} ${y + 4} ${cx + 5.5} ${y}" stroke="${INK}" stroke-width="1.9" stroke-linecap="round" fill="none"/>`;
  }

  function chibiCheeks(lx, rx, y, col = "#F29C8B") {
    return `
      <ellipse cx="${lx}" cy="${y}" rx="4.8" ry="2.8" fill="${col}" opacity="0.58"/>
      <ellipse cx="${rx}" cy="${y}" rx="4.8" ry="2.8" fill="${col}" opacity="0.58"/>
    `;
  }

  function statusBadge(mood, x = 122, y = 30) {
    if (mood === "thirsty") {
      return `<path d="M${x} ${y - 8} C${x} ${y - 8} ${x + 7} ${y + 2} ${x + 7} ${y + 7} A7 7 0 1 1 ${x - 7} ${y + 7} C${x - 7} ${y + 2} ${x} ${y - 8} ${x} ${y - 8}Z" fill="#4BA3C7" stroke="${INK}" stroke-width="1.5"/><circle cx="${x - 2}" cy="${y + 5}" r="1.5" fill="#FFF" opacity="0.8"/>`;
    }
    if (mood === "hot" || mood === "alert") {
      return `<rect x="${x - 9}" y="${y - 9}" width="18" height="18" rx="5" fill="#D95D39" stroke="${INK}" stroke-width="1.5"/><text x="${x}" y="${y + 4}" text-anchor="middle" font-size="12" fill="#FFF" font-family="Consolas" font-weight="900">!</text>`;
    }
    if (mood === "cold") {
      return `<circle cx="${x}" cy="${y}" r="9" fill="#DFF1F8" stroke="#266078" stroke-width="1.5"/><path d="M${x} ${y - 5}V${y + 5} M${x - 5} ${y}H${x + 5} M${x - 3.5} ${y - 3.5}L${x + 3.5} ${y + 3.5} M${x + 3.5} ${y - 3.5}L${x - 3.5} ${y + 3.5}" stroke="#266078" stroke-width="1.3" stroke-linecap="round"/>`;
    }
    if (mood === "happy") {
      return `<path d="M${x} ${y - 9} L${x + 2.5} ${y - 2.5} L${x + 9} ${y} L${x + 2.5} ${y + 2.5} L${x} ${y + 9} L${x - 2.5} ${y + 2.5} L${x - 9} ${y} L${x - 2.5} ${y - 2.5} Z" fill="#F2B93B" stroke="${INK}" stroke-width="1.2"/>`;
    }
    return `<circle cx="${x}" cy="${y}" r="3.5" fill="#90C78E" opacity="0.7"/>`;
  }

  // Q 版可爱花盆模板（不同植物配不同造型花盆，彻底告别千篇一律）
  function chibiPot(style, mood, rimCol, bodyCol, stripeCol) {
    const face = `
      ${chibiCheeks(55, 95, 125)}
      ${chibiEyes(63, 87, 118, mood, 3.6)}
      ${chibiMouth(75, 125, mood)}
    `;
    if (style === "round") {
      // 圆鼓鼓手绘釉面陶盆
      return `
        <ellipse cx="75" cy="146" rx="38" ry="5.5" fill="rgba(26,45,35,0.12)"/>
        <path d="M40 100 C35 128 46 144 75 144 C104 144 115 128 110 100 Z" fill="${bodyCol}" stroke="${INK}" stroke-width="2"/>
        <ellipse cx="75" cy="100" rx="35" ry="7" fill="${rimCol}" stroke="${INK}" stroke-width="2"/>
        <path d="M43 114 Q75 120 107 114" stroke="${stripeCol || "#FFF"}" stroke-width="2.2" opacity="0.4" fill="none"/>
        ${face}
      `;
    }
    if (style === "ceramic") {
      // 奶油条纹小瓷盆（带小圆脚）
      return `
        <ellipse cx="75" cy="147" rx="36" ry="5" fill="rgba(26,45,35,0.12)"/>
        <circle cx="53" cy="142" r="5" fill="${rimCol}" stroke="${INK}" stroke-width="1.8"/>
        <circle cx="97" cy="142" r="5" fill="${rimCol}" stroke="${INK}" stroke-width="1.8"/>
        <rect x="40" y="97" width="70" height="45" rx="14" fill="${bodyCol}" stroke="${INK}" stroke-width="2"/>
        <rect x="36" y="92" width="78" height="12" rx="6" fill="${rimCol}" stroke="${INK}" stroke-width="2"/>
        <path d="M42 132 H108" stroke="${stripeCol || INK}" stroke-width="1.6" stroke-dasharray="4 4" opacity="0.35"/>
        ${face}
      `;
    }
    if (style === "bonsai") {
      // 浅口青釉盆景盆
      return `
        <ellipse cx="75" cy="146" rx="46" ry="5.5" fill="rgba(26,45,35,0.12)"/>
        <rect x="33" y="106" width="84" height="35" rx="9" fill="${bodyCol}" stroke="${INK}" stroke-width="2"/>
        <rect x="28" y="100" width="94" height="10" rx="4" fill="${rimCol}" stroke="${INK}" stroke-width="2"/>
        <rect x="44" y="140" width="12" height="5" rx="2" fill="${rimCol}" stroke="${INK}" stroke-width="1.6"/>
        <rect x="94" y="140" width="12" height="5" rx="2" fill="${rimCol}" stroke="${INK}" stroke-width="1.6"/>
        ${chibiCheeks(55, 95, 129)}
        ${chibiEyes(63, 87, 122, mood, 3.4)}
        ${chibiMouth(75, 129, mood)}
      `;
    }
    // 经典温暖红陶花盆
    return `
      <ellipse cx="75" cy="146" rx="39" ry="5.5" fill="rgba(26,45,35,0.12)"/>
      <path d="M43 102 H107 L99 141 C98 144 95 145 92 145 H58 C55 145 52 144 51 141 L43 102Z" fill="${bodyCol}" stroke="${INK}" stroke-width="2"/>
      <rect x="36" y="90" width="78" height="14" rx="5" fill="${rimCol}" stroke="${INK}" stroke-width="2"/>
      <line x1="48" y1="135" x2="102" y2="135" stroke="${stripeCol || "#FFF"}" stroke-width="1.4" stroke-dasharray="3 3" opacity="0.45"/>
      ${face}
    `;
  }

  // ==================== 14+ 种完全不同的 Q 版植物插画 ====================
  function drawPlantByArchetype(arch, mood, seed) {
    switch (arch) {
      case "pothos":
        // 绿萝：经典心形垂坠藤蔓 + 嫩绿小新芽，垂落花盆两侧
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            ${chibiPot("terracotta", mood, "#DF865A", "#C96A3E")}
            <g class="sway-group">
              <!-- 左右垂坠绿萝藤 -->
              <path d="M54 94 Q32 82 26 106 Q23 120 29 130" stroke="#2D5A37" stroke-width="2.6" stroke-linecap="round" fill="none"/>
              <path d="M96 94 Q118 82 124 106 Q127 120 121 130" stroke="#2D5A37" stroke-width="2.6" stroke-linecap="round" fill="none"/>
              <path d="M75 94 Q74 62 75 34" stroke="#2D5A37" stroke-width="2.8" stroke-linecap="round"/>
              <path d="M75 82 Q50 66 36 44" stroke="#2D5A37" stroke-width="2.4" stroke-linecap="round"/>
              <path d="M75 82 Q100 66 114 44" stroke="#2D5A37" stroke-width="2.4" stroke-linecap="round"/>
              <!-- 心形大绿叶（绿萝标志！） -->
              <path d="M36 44 C18 38 22 18 39 22 C49 25 56 38 49 55 C41 55 38 50 36 44Z" fill="#468955" stroke="${INK}" stroke-width="1.9"/>
              <path d="M37 42 Q42 33 46 29" stroke="#C5E8C8" stroke-width="1.6" stroke-linecap="round"/>
              <path d="M114 44 C132 38 128 18 111 22 C101 25 94 38 101 55 C109 55 112 50 114 44Z" fill="#468955" stroke="${INK}" stroke-width="1.9"/>
              <path d="M113 42 Q108 33 104 29" stroke="#C5E8C8" stroke-width="1.6" stroke-linecap="round"/>
              <!-- 中心心形嫩叶 -->
              <path d="M75 18 C61 10 47 26 57 46 C64 59 75 66 75 66 C75 66 86 59 93 46 C103 26 89 10 75 18Z" fill="#67AE6E" stroke="${INK}" stroke-width="1.9"/>
              <path d="M75 24 V59 M75 38 L66 34 M75 45 L84 41" stroke="#E8F6E8" stroke-width="1.5" stroke-linecap="round"/>
              <!-- 垂坠小叶片 -->
              <path d="M26 105 C14 103 13 118 25 121 C31 118 31 110 26 105Z" fill="#5CA465" stroke="${INK}" stroke-width="1.6"/>
              <path d="M124 105 C136 103 137 118 125 121 C119 118 119 110 124 105Z" fill="#5CA465" stroke="${INK}" stroke-width="1.6"/>
              <circle cx="29" cy="131" r="4.5" fill="#7AC27C" stroke="${INK}" stroke-width="1.5"/>
              <circle cx="121" cy="131" r="4.5" fill="#7AC27C" stroke="${INK}" stroke-width="1.5"/>
              ${statusBadge(mood, 124, 24)}
            </g>
          </svg>
        `;

      case "monstera":
        // 龟背竹：超大开背裂叶（极具辨识度的锯齿裂口 + 叶孔！）+ 圆鼓手绘白瓷盆
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            <g class="sway-group">
              <path d="M75 96 Q75 68 75 42" stroke="#1E472D" stroke-width="3.2" stroke-linecap="round"/>
              <path d="M72 95 Q48 76 34 54" stroke="#1E472D" stroke-width="2.8" stroke-linecap="round"/>
              <path d="M78 95 Q102 76 116 54" stroke="#1E472D" stroke-width="2.8" stroke-linecap="round"/>
              <!-- 左裂叶 -->
              <path d="M40 66 C20 62 12 46 18 34 L31 40 L23 26 C31 18 48 20 55 34 L45 43 L58 43 C60 55 52 66 40 66Z" fill="#2B613E" stroke="${INK}" stroke-width="1.9" stroke-linejoin="round"/>
              <path d="M41 60 Q36 46 31 33" stroke="#A7D4B1" stroke-width="1.4" stroke-linecap="round"/>
              <!-- 右裂叶 -->
              <path d="M110 66 C130 62 138 46 132 34 L119 40 L127 26 C119 18 102 20 95 34 L105 43 L92 43 C90 55 98 66 110 66Z" fill="#2B613E" stroke="${INK}" stroke-width="1.9" stroke-linejoin="round"/>
              <path d="M109 60 Q114 46 119 33" stroke="#A7D4B1" stroke-width="1.4" stroke-linecap="round"/>
              <!-- 中央标志性龟背大裂叶（两侧开背裂口 + 经典镂空椭圆孔！） -->
              <path d="M75 13 C61 13 50 22 47 33 L62 37 L47 44 C48 52 52 59 58 63 L67 55 L63 68 C67 71 71 72 75 72 C79 72 83 71 87 68 L83 55 L92 63 C98 59 102 52 103 44 L88 37 L103 33 C100 22 89 13 75 13Z" fill="#3D7E52" stroke="${INK}" stroke-width="2" stroke-linejoin="round"/>
              <ellipse cx="66" cy="27" rx="3.2" ry="2.1" transform="rotate(-18 66 27)" fill="#FAF8F3" stroke="${INK}" stroke-width="1.2"/>
              <ellipse cx="84" cy="27" rx="3.2" ry="2.1" transform="rotate(18 84 27)" fill="#FAF8F3" stroke="${INK}" stroke-width="1.2"/>
              <path d="M75 18 V67" stroke="#CBE9D0" stroke-width="1.6" stroke-linecap="round"/>
              ${statusBadge(mood, 126, 20)}
            </g>
            ${chibiPot("ceramic", mood, "#E4D7C5", "#F4ECE0", "#8B6F52")}
          </svg>
        `;

      case "cactus":
        // 仙人掌：举着两只胖胖小胳膊的 Q 版仙人掌 + 头顶红粉小花苞！
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            <g class="sway-group">
              <!-- 左右胖胖举手小臂 -->
              <path d="M52 72 H36 C28 72 26 65 26 56 C26 48 31 44 37 44 C43 44 47 48 47 56 V61 H54" fill="#5EA168" stroke="${INK}" stroke-width="2" stroke-linejoin="round"/>
              <path d="M98 76 H114 C122 76 124 69 124 60 C124 52 119 48 113 48 C107 48 103 52 103 60 V65 H96" fill="#5EA168" stroke="${INK}" stroke-width="2" stroke-linejoin="round"/>
              <!-- 主柱胖身体 -->
              <rect x="52" y="28" width="46" height="72" rx="23" fill="#6BB074" stroke="${INK}" stroke-width="2.1"/>
              <!-- 竖纹 -->
              <path d="M64 33 V95 M75 29 V95 M86 33 V95" stroke="#478251" stroke-width="1.4" stroke-dasharray="5 5" opacity="0.55"/>
              <!-- 小刺 -->
              <path d="M50 48 L45 45 M50 62 L45 62 M100 45 L105 42 M100 60 L105 60 M36 42 L36 37 M114 46 L114 41" stroke="${INK}" stroke-width="1.5" stroke-linecap="round"/>
              <!-- 头顶小花 -->
              <circle cx="75" cy="24" r="6" fill="#F2856D" stroke="${INK}" stroke-width="1.6"/>
              <circle cx="68" cy="27" r="5" fill="#F6A28B" stroke="${INK}" stroke-width="1.5"/>
              <circle cx="82" cy="27" r="5" fill="#F6A28B" stroke="${INK}" stroke-width="1.5"/>
              <circle cx="75" cy="26" r="3.4" fill="#F4C752"/>
              <!-- Q版脸直接长在仙人掌胖身体上更可爱！ -->
              ${chibiCheeks(60, 90, 68)}
              ${chibiEyes(66, 84, 62, mood, 3.6)}
              ${chibiMouth(75, 69, mood)}
              ${statusBadge(mood, 125, 24)}
            </g>
            <!-- 沙漠陶盆（纯盆身不重复画脸） -->
            <ellipse cx="75" cy="146" rx="38" ry="5.5" fill="rgba(26,45,35,0.12)"/>
            <path d="M44 102 H106 L98 142 C97 144 95 145 92 145 H58 C55 145 53 144 52 142 L44 102Z" fill="#D48453" stroke="${INK}" stroke-width="2"/>
            <rect x="37" y="92" width="76" height="12" rx="4" fill="#E39D6D" stroke="${INK}" stroke-width="2"/>
            <path d="M49 120 L58 113 L66 120 L75 113 L84 120 L92 113 L101 120" stroke="#FAF2E3" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" opacity="0.75"/>
          </svg>
        `;

      case "succulent":
        // 多肉桃蛋：肥嘟嘟粉尖莲座多肉 + 奶白小瓷盆
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            <g class="sway-group">
              <ellipse cx="42" cy="80" rx="20" ry="12" transform="rotate(-18 42 80)" fill="#74AE8B" stroke="${INK}" stroke-width="1.9"/>
              <ellipse cx="108" cy="80" rx="20" ry="12" transform="rotate(18 108 80)" fill="#74AE8B" stroke="${INK}" stroke-width="1.9"/>
              <ellipse cx="52" cy="60" rx="19" ry="13" transform="rotate(-44 52 60)" fill="#8EC49F" stroke="${INK}" stroke-width="1.9"/>
              <ellipse cx="98" cy="60" rx="19" ry="13" transform="rotate(44 98 60)" fill="#8EC49F" stroke="${INK}" stroke-width="1.9"/>
              <ellipse cx="75" cy="54" rx="16" ry="22" fill="#A9D5B3" stroke="${INK}" stroke-width="1.9"/>
              <ellipse cx="62" cy="76" rx="15" ry="11" transform="rotate(-14 62 76)" fill="#B6DFBE" stroke="${INK}" stroke-width="1.8"/>
              <ellipse cx="88" cy="76" rx="15" ry="11" transform="rotate(14 88 76)" fill="#B6DFBE" stroke="${INK}" stroke-width="1.8"/>
              <!-- 粉嫩出状态桃蛋红尖！ -->
              <circle cx="75" cy="36" r="5" fill="#EB9283" opacity="0.88"/>
              <circle cx="43" cy="52" r="4" fill="#EB9283" opacity="0.75"/>
              <circle cx="107" cy="52" r="4" fill="#EB9283" opacity="0.75"/>
              <circle cx="29" cy="75" r="3.5" fill="#EB9283" opacity="0.7"/>
              <circle cx="121" cy="75" r="3.5" fill="#EB9283" opacity="0.7"/>
              ${statusBadge(mood, 124, 24)}
            </g>
            ${chibiPot("round", mood, "#EFE1CE", "#DFC6A6", "#B38A62")}
          </svg>
        `;

      case "sunflower":
        // 向日葵：灿烂金黄大花盘，花盘中心自带软萌笑脸！
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            <g class="sway-group">
              <path d="M75 95 V68" stroke="#3E7848" stroke-width="5" stroke-linecap="round"/>
              <path d="M74 84 C55 82 44 72 48 64 C59 64 69 72 74 84Z" fill="#599B62" stroke="${INK}" stroke-width="1.8"/>
              <path d="M76 84 C95 82 106 72 102 64 C91 64 81 72 76 84Z" fill="#599B62" stroke="${INK}" stroke-width="1.8"/>
              <!-- 12片圆滚滚金黄花瓣 -->
              ${Array.from({ length: 12 }, (_, i) => {
                const a = i * 30;
                return `<ellipse cx="75" cy="21" rx="8.5" ry="14" transform="rotate(${a} 75 49)" fill="${i % 2 === 0 ? "#F5BE38" : "#F9D058"}" stroke="${INK}" stroke-width="1.6"/>`;
              }).join("")}
              <!-- 巧克力色圆花盘 -->
              <circle cx="75" cy="49" r="20" fill="#7D4C2D" stroke="${INK}" stroke-width="2"/>
              <circle cx="75" cy="49" r="16.5" fill="#925C38"/>
              ${chibiCheeks(64, 86, 53, "#F29C8B")}
              ${chibiEyes(68, 82, 47, mood, 3.1)}
              ${chibiMouth(75, 53, mood)}
              ${statusBadge(mood, 125, 22)}
            </g>
            <ellipse cx="75" cy="146" rx="37" ry="5" fill="rgba(26,45,35,0.12)"/>
            <path d="M45 102 H105 L97 142 C96 144 94 145 91 145 H59 C56 145 54 144 53 142 L45 102Z" fill="#C86D40" stroke="${INK}" stroke-width="2"/>
            <rect x="38" y="92" width="74" height="12" rx="5" fill="#DF8658" stroke="${INK}" stroke-width="2"/>
            <circle cx="75" cy="124" r="7" fill="#F5BE38" stroke="${INK}" stroke-width="1.4" opacity="0.85"/>
          </svg>
        `;

      case "rose":
        // 玫瑰/月季：层叠绯红花瓣 + 两侧小花苞 + 锯齿绿叶
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            <g class="sway-group">
              <path d="M75 94 Q74 70 75 48" stroke="#2D5E3A" stroke-width="3.2" stroke-linecap="round"/>
              <path d="M75 78 Q55 68 44 54" stroke="#2D5E3A" stroke-width="2.2" stroke-linecap="round"/>
              <path d="M75 78 Q95 68 106 54" stroke="#2D5E3A" stroke-width="2.2" stroke-linecap="round"/>
              <path d="M75 84 C55 86 44 78 46 68 C58 68 68 74 75 84Z" fill="#467D52" stroke="${INK}" stroke-width="1.7"/>
              <path d="M75 84 C95 86 106 78 104 68 C92 68 82 74 75 84Z" fill="#467D52" stroke="${INK}" stroke-width="1.7"/>
              <!-- 左右小花苞 -->
              <circle cx="43" cy="51" r="9.5" fill="#E36D6D" stroke="${INK}" stroke-width="1.7"/>
              <path d="M38 51 Q43 44 48 51" stroke="#FAD0CE" stroke-width="1.4" fill="none"/>
              <circle cx="107" cy="51" r="9.5" fill="#E36D6D" stroke="${INK}" stroke-width="1.7"/>
              <path d="M102 51 Q107 44 112 51" stroke="#FAD0CE" stroke-width="1.4" fill="none"/>
              <!-- 中心大朵玫瑰花 -->
              <circle cx="75" cy="36" r="22" fill="#D94E5A" stroke="${INK}" stroke-width="2"/>
              <circle cx="75" cy="34" r="15" fill="#EA6B75" stroke="${INK}" stroke-width="1.6"/>
              <path d="M67 34 C67 27 81 26 82 34 C83 41 72 44 68 38 C66 34 73 30 76 34" stroke="${INK}" stroke-width="1.8" stroke-linecap="round" fill="none"/>
              <path d="M63 54 L75 61 L87 54 L75 56 Z" fill="#467D52" stroke="${INK}" stroke-width="1.4"/>
              ${statusBadge(mood, 125, 24)}
            </g>
            ${chibiPot("ceramic", mood, "#F5E4E1", "#FCEFED", "#D94E5A")}
          </svg>
        `;

      case "tulip":
        // 郁金香：优雅酒杯状花冠 + 飘逸细长剑叶
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            <g class="sway-group">
              <path d="M75 94 Q75 72 75 50" stroke="#367047" stroke-width="3.6" stroke-linecap="round"/>
              <!-- 郁金香宽长弧形叶 -->
              <path d="M66 94 C44 82 34 52 38 30 C52 46 62 68 72 94Z" fill="#529361" stroke="${INK}" stroke-width="1.9"/>
              <path d="M84 94 C106 82 116 52 112 30 C98 46 88 68 78 94Z" fill="#529361" stroke="${INK}" stroke-width="1.9"/>
              <!-- 郁金香杯状三瓣花冠 -->
              <path d="M75 18 C65 24 62 42 75 54 C88 42 85 24 75 18Z" fill="#F07C65" stroke="${INK}" stroke-width="1.8"/>
              <path d="M55 24 C50 44 60 58 75 58 C68 46 66 30 55 24Z" fill="#F59B7B" stroke="${INK}" stroke-width="1.9"/>
              <path d="M95 24 C100 44 90 58 75 58 C82 46 84 30 95 24Z" fill="#F59B7B" stroke="${INK}" stroke-width="1.9"/>
              <path d="M61 36 Q75 45 89 36" stroke="#FFE1D2" stroke-width="1.5" opacity="0.65" fill="none"/>
              ${statusBadge(mood, 125, 22)}
            </g>
            ${chibiPot("round", mood, "#F5E4BE", "#E8CC8C", "#C59845")}
          </svg>
        `;

      case "orchid":
        // 蝴蝶兰：优雅弯弧花箭 + 蝴蝶状兰花 + 肥厚兰叶
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            <g class="sway-group">
              <path d="M72 95 C46 92 34 80 39 70 C52 70 64 78 72 95Z" fill="#3B724A" stroke="${INK}" stroke-width="1.9"/>
              <path d="M78 95 C104 92 116 80 111 70 C98 70 86 78 78 95Z" fill="#3B724A" stroke="${INK}" stroke-width="1.9"/>
              <!-- 弯弓花箭 -->
              <path d="M75 94 C72 56 80 26 106 32" stroke="#2D5A39" stroke-width="2.6" stroke-linecap="round" fill="none"/>
              <!-- 主蝴蝶兰花朵 -->
              <g transform="translate(66, 36)">
                <ellipse cx="-12" cy="0" rx="12" ry="9" transform="rotate(-12 -12 0)" fill="#D998C8" stroke="${INK}" stroke-width="1.7"/>
                <ellipse cx="12" cy="0" rx="12" ry="9" transform="rotate(12 12 0)" fill="#D998C8" stroke="${INK}" stroke-width="1.7"/>
                <ellipse cx="0" cy="-10" rx="8" ry="10" fill="#E9B8DC" stroke="${INK}" stroke-width="1.6"/>
                <ellipse cx="-6" cy="9" rx="7" ry="8" fill="#E9B8DC" stroke="${INK}" stroke-width="1.6"/>
                <ellipse cx="6" cy="9" rx="7" ry="8" fill="#E9B8DC" stroke="${INK}" stroke-width="1.6"/>
                <circle cx="0" cy="2" r="5" fill="#F2B93B" stroke="${INK}" stroke-width="1.4"/>
              </g>
              <!-- 侧小蝴蝶兰 -->
              <g transform="translate(103, 35) scale(0.72)">
                <ellipse cx="-11" cy="0" rx="11" ry="8" fill="#E3A8D3" stroke="${INK}" stroke-width="1.8"/>
                <ellipse cx="11" cy="0" rx="11" ry="8" fill="#E3A8D3" stroke="${INK}" stroke-width="1.8"/>
                <circle cx="0" cy="1" r="5" fill="#F2B93B" stroke="${INK}" stroke-width="1.5"/>
              </g>
              ${statusBadge(mood, 30, 26)}
            </g>
            ${chibiPot("ceramic", mood, "#EDE5F2", "#F7F3FA", "#A974A4")}
          </svg>
        `;

      case "bamboo":
        // 富贵竹/发财树：节节高升翠竹节 + 红丝带 + 飘逸竹叶
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            <g class="sway-group">
              <!-- 三根竹竿 -->
              <rect x="52" y="42" width="11" height="54" rx="4" fill="#6BB36B" stroke="${INK}" stroke-width="1.8"/>
              <rect x="69" y="28" width="12" height="68" rx="4" fill="#59A35B" stroke="${INK}" stroke-width="1.9"/>
              <rect x="87" y="46" width="11" height="50" rx="4" fill="#6BB36B" stroke="${INK}" stroke-width="1.8"/>
              <!-- 竹节线 -->
              <path d="M52 58 H63 M52 76 H63 M69 48 H81 M69 68 H81 M87 64 H98 M87 80 H98" stroke="${INK}" stroke-width="1.6"/>
              <!-- 吉祥红丝带 -->
              <rect x="49" y="70" width="52" height="7" rx="3" fill="#D45042" stroke="${INK}" stroke-width="1.5"/>
              <circle cx="75" cy="73.5" r="4" fill="#F4C752" stroke="${INK}" stroke-width="1.3"/>
              <!-- 纤细竹叶 -->
              <path d="M56 44 C40 34 30 38 26 48 C40 50 50 48 56 44Z" fill="#468B4E" stroke="${INK}" stroke-width="1.6"/>
              <path d="M73 30 C56 14 44 16 42 26 C55 31 64 31 73 30Z" fill="#5CA661" stroke="${INK}" stroke-width="1.6"/>
              <path d="M77 30 C94 14 106 16 108 26 C95 31 86 31 77 30Z" fill="#5CA661" stroke="${INK}" stroke-width="1.6"/>
              <path d="M94 48 C110 38 120 42 124 52 C110 54 100 52 94 48Z" fill="#468B4E" stroke="${INK}" stroke-width="1.6"/>
              ${statusBadge(mood, 126, 22)}
            </g>
            ${chibiPot("round", mood, "#D9E8DE", "#BFD8C8", "#366844")}
          </svg>
        `;

      case "aloe":
        // 芦荟/虎皮兰/吊兰：放射状剑形锯齿叶 + 浅绿斑纹
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            <g class="sway-group">
              <path d="M62 94 C42 82 26 60 22 40 C42 48 58 66 68 94Z" fill="#4B8E62" stroke="${INK}" stroke-width="1.9"/>
              <path d="M88 94 C108 82 124 60 128 40 C108 48 92 66 82 94Z" fill="#4B8E62" stroke="${INK}" stroke-width="1.9"/>
              <path d="M66 94 C54 68 48 40 53 20 C66 36 74 62 74 94Z" fill="#63A876" stroke="${INK}" stroke-width="1.9"/>
              <path d="M84 94 C96 68 102 40 97 20 C84 36 76 62 76 94Z" fill="#63A876" stroke="${INK}" stroke-width="1.9"/>
              <path d="M75 14 C64 38 64 68 75 95 C86 68 86 38 75 14Z" fill="#82C28E" stroke="${INK}" stroke-width="2"/>
              <!-- 芦荟/虎皮兰浅色条纹斑点 -->
              <path d="M71 42 H79 M70 58 H80 M71 74 H79" stroke="#DDF2DC" stroke-width="2" stroke-linecap="round" opacity="0.8"/>
              ${statusBadge(mood, 125, 22)}
            </g>
            ${chibiPot("ceramic", mood, "#DCE8EB", "#C2D8DF", "#266078")}
          </svg>
        `;

      case "strawberry":
        // 草莓/小番茄/莓果盆栽：满枝红彤彤小草莓 + 白花
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            <g class="sway-group">
              <path d="M75 94 Q54 74 42 54 M75 94 Q96 74 108 54 M75 94 V46" stroke="#2D5F39" stroke-width="2.6" stroke-linecap="round"/>
              <!-- 蓬松三出草莓叶 -->
              <circle cx="52" cy="58" r="17" fill="#4F925C" stroke="${INK}" stroke-width="1.8"/>
              <circle cx="98" cy="58" r="17" fill="#4F925C" stroke="${INK}" stroke-width="1.8"/>
              <circle cx="75" cy="44" r="19" fill="#62A86D" stroke="${INK}" stroke-width="1.8"/>
              <!-- 两颗 Q 版大草莓 -->
              <path d="M40 72 C33 72 31 82 37 89 C40 93 43 93 46 89 C52 82 50 72 43 72Z" fill="#E34F50" stroke="${INK}" stroke-width="1.7"/>
              <circle cx="39" cy="79" r="1" fill="#FCE59B"/><circle cx="44" cy="81" r="1" fill="#FCE59B"/><circle cx="41" cy="86" r="1" fill="#FCE59B"/>
              <path d="M107 72 C100 72 98 82 104 89 C107 93 110 93 113 89 C119 82 117 72 110 72Z" fill="#E34F50" stroke="${INK}" stroke-width="1.7"/>
              <circle cx="106" cy="79" r="1" fill="#FCE59B"/><circle cx="111" cy="81" r="1" fill="#FCE59B"/><circle cx="108" cy="86" r="1" fill="#FCE59B"/>
              <!-- 小白花 -->
              <circle cx="75" cy="34" r="7.5" fill="#FFFDF8" stroke="${INK}" stroke-width="1.5"/>
              <circle cx="75" cy="34" r="3" fill="#F4C752"/>
              ${statusBadge(mood, 125, 24)}
            </g>
            ${chibiPot("terracotta", mood, "#E48D63", "#CF7246")}
          </svg>
        `;

      case "bonsai":
        // 禅意盆景：苍劲 S 形小树干 + 云朵树冠 + 浅口盆景盆
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            <g class="sway-group">
              <!-- 扭曲小树干 -->
              <path d="M72 102 C60 88 86 74 72 56" stroke="#7A5236" stroke-width="11" stroke-linecap="round" fill="none"/>
              <path d="M72 102 C60 88 86 74 72 56" stroke="${INK}" stroke-width="1.8" stroke-linecap="round" fill="none" opacity="0.35"/>
              <path d="M74 72 L102 62 M68 78 L46 66" stroke="#7A5236" stroke-width="6.5" stroke-linecap="round"/>
              <!-- 三团云朵松叶冠 -->
              <path d="M26 66 C26 54 44 50 56 58 C64 56 66 66 56 70 H32 C27 70 26 68 26 66Z" fill="#3E7A4C" stroke="${INK}" stroke-width="1.9"/>
              <path d="M84 62 C84 50 102 46 116 54 C124 54 126 64 116 68 H92 C86 68 84 65 84 62Z" fill="#3E7A4C" stroke="${INK}" stroke-width="1.9"/>
              <path d="M44 48 C44 30 62 22 76 26 C92 22 106 32 104 48 C104 54 96 56 75 56 C54 56 44 54 44 48Z" fill="#549660" stroke="${INK}" stroke-width="2"/>
              ${statusBadge(mood, 126, 22)}
            </g>
            ${chibiPot("bonsai", mood, "#517C8C", "#3B6575", "#D9ECF2")}
          </svg>
        `;

      case "lotus":
        // 水培碗莲/荷花：青瓷水碗 + 翠绿荷叶 + 粉白莲花
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            <ellipse cx="75" cy="146" rx="44" ry="5.5" fill="rgba(26,45,35,0.12)"/>
            <g class="sway-group">
              <path d="M50 96 Q44 76 42 64 M102 96 Q106 78 108 68 M75 96 V58" stroke="#367047" stroke-width="2.8" stroke-linecap="round"/>
              <!-- 荷叶 -->
              <ellipse cx="42" cy="64" rx="22" ry="9" transform="rotate(-10 42 64)" fill="#4D945C" stroke="${INK}" stroke-width="1.8"/>
              <ellipse cx="108" cy="68" rx="19" ry="8" transform="rotate(12 108 68)" fill="#4D945C" stroke="${INK}" stroke-width="1.8"/>
              <!-- 莲花花瓣 -->
              <path d="M75 22 C63 32 62 50 75 58 C88 50 87 32 75 22Z" fill="#F7B2C2" stroke="${INK}" stroke-width="1.8"/>
              <path d="M55 34 C54 48 63 58 75 58 C69 48 66 38 55 34Z" fill="#FAD0DA" stroke="${INK}" stroke-width="1.7"/>
              <path d="M95 34 C96 48 87 58 75 58 C81 48 84 38 95 34Z" fill="#FAD0DA" stroke="${INK}" stroke-width="1.7"/>
              <path d="M46 46 C50 56 62 61 75 58 C64 54 55 48 46 46Z" fill="#FCE6EC" stroke="${INK}" stroke-width="1.6"/>
              <path d="M104 46 C100 56 88 61 75 58 C86 54 95 48 104 46Z" fill="#FCE6EC" stroke="${INK}" stroke-width="1.6"/>
              ${statusBadge(mood, 126, 22)}
            </g>
            <!-- 青瓷水碗 -->
            <path d="M30 96 C30 132 48 145 75 145 C102 145 120 132 120 96 Z" fill="#9BC3BE" stroke="${INK}" stroke-width="2"/>
            <ellipse cx="75" cy="96" rx="45" ry="8" fill="#CBE6E8" stroke="${INK}" stroke-width="1.9"/>
            ${chibiCheeks(54, 96, 126)}
            ${chibiEyes(63, 87, 119, mood, 3.6)}
            ${chibiMouth(75, 126, mood)}
          </svg>
        `;

      case "moss":
        // 苔藓生态瓶：软木塞玻璃穹顶 + 苔藓丘 + 迷你小蕨叶 + 红伞小蘑菇
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            <ellipse cx="75" cy="146" rx="44" ry="5.5" fill="rgba(26,45,35,0.12)"/>
            <path d="M34 128 C27 94 36 32 75 26 C114 32 123 94 116 128 C113 139 104 144 75 144 C46 144 37 139 34 128Z" fill="#E8F4EE" stroke="${INK}" stroke-width="2.1"/>
            <rect x="60" y="15" width="30" height="13" rx="4" fill="#C4945B" stroke="${INK}" stroke-width="1.9"/>
            <path d="M37 122 Q57 96 77 109 Q96 97 113 122 L109 136 Q75 143 41 136 Z" fill="#52925B" stroke="${INK}" stroke-width="1.8"/>
            <g class="sway-group">
              <!-- 小蕨叶 -->
              <path d="M68 106 V68 M68 88 L56 79 M68 82 L80 73 M68 74 L59 66 M68 74 L77 66" stroke="#2D5E38" stroke-width="2.5" stroke-linecap="round"/>
              <!-- 可爱小红蘑菇 -->
              <rect x="91" y="96" width="8" height="14" rx="3" fill="#FAF0DC" stroke="${INK}" stroke-width="1.5"/>
              <path d="M82 98 C82 84 108 84 108 98 Z" fill="#D95D48" stroke="${INK}" stroke-width="1.6"/>
              <circle cx="91" cy="91" r="2" fill="#FFF"/><circle cx="99" cy="93" r="1.6" fill="#FFF"/>
              ${statusBadge(mood, 124, 24)}
            </g>
            ${chibiCheeks(56, 94, 127)}
            ${chibiEyes(64, 86, 121, mood, 3.2)}
            ${chibiMouth(75, 127, mood)}
          </svg>
        `;

      default: {
        // 名称专属 Q 版程序化植物：用名称哈希决定叶型、叶色、花朵/果子点缀和花盆样式，保证绝不雷同！
        const palettes = [
          { dark: "#3A7A4E", light: "#64B074", accent: "#F28B72", pot: "terracotta", rim: "#DF875C", body: "#C96A3E" },
          { dark: "#2F6F65", light: "#59A89B", accent: "#F4C752", pot: "ceramic", rim: "#E7DFD1", body: "#F5F0E6" },
          { dark: "#4F8241", light: "#83BC65", accent: "#E78BB0", pot: "round", rim: "#D5E5EC", body: "#B4D1DE" },
          { dark: "#5E7B42", light: "#95B763", accent: "#E3685B", pot: "ceramic", rim: "#F0DFC8", body: "#E3C59F" },
          { dark: "#366858", light: "#67A98E", accent: "#C594DF", pot: "round", rim: "#EEDBD8", body: "#E2BEB8" },
        ];
        const pal = palettes[seed % palettes.length];
        const leafMode = (seed >>> 3) % 4;
        const hasBloom = ((seed >>> 6) % 2) === 0;
        let foliage = "";
        if (leafMode === 0) {
          // 羽状/扇形多叶
          foliage = `
            <path d="M75 94 V34" stroke="${INK}" stroke-width="2.8" stroke-linecap="round"/>
            <ellipse cx="48" cy="70" rx="20" ry="10" transform="rotate(-24 48 70)" fill="${pal.dark}" stroke="${INK}" stroke-width="1.8"/>
            <ellipse cx="102" cy="70" rx="20" ry="10" transform="rotate(24 102 70)" fill="${pal.dark}" stroke="${INK}" stroke-width="1.8"/>
            <ellipse cx="52" cy="48" rx="18" ry="9" transform="rotate(-38 52 48)" fill="${pal.light}" stroke="${INK}" stroke-width="1.8"/>
            <ellipse cx="98" cy="48" rx="18" ry="9" transform="rotate(38 98 48)" fill="${pal.light}" stroke="${INK}" stroke-width="1.8"/>
            <ellipse cx="75" cy="30" rx="12" ry="17" fill="${pal.light}" stroke="${INK}" stroke-width="1.8"/>
          `;
        } else if (leafMode === 1) {
          // 蓬松球团灌木叶
          foliage = `
            <path d="M75 94 V56" stroke="#6B4A33" stroke-width="6" stroke-linecap="round"/>
            <circle cx="48" cy="60" r="20" fill="${pal.dark}" stroke="${INK}" stroke-width="1.9"/>
            <circle cx="102" cy="60" r="20" fill="${pal.dark}" stroke="${INK}" stroke-width="1.9"/>
            <circle cx="75" cy="42" r="24" fill="${pal.light}" stroke="${INK}" stroke-width="1.9"/>
            <circle cx="66" cy="35" r="5" fill="#FFF" opacity="0.22"/>
          `;
        } else if (leafMode === 2) {
          // 舒展双枝阔叶
          foliage = `
            <path d="M75 94 Q56 70 40 44 M75 94 Q94 70 110 44" stroke="#2D5A37" stroke-width="2.8" stroke-linecap="round"/>
            <path d="M40 44 C20 34 26 14 48 20 C62 24 65 44 54 58 C44 58 40 50 40 44Z" fill="${pal.light}" stroke="${INK}" stroke-width="1.9"/>
            <path d="M110 44 C130 34 124 14 102 20 C88 24 85 44 96 58 C106 58 110 50 110 44Z" fill="${pal.light}" stroke="${INK}" stroke-width="1.9"/>
            <path d="M75 34 C62 42 62 66 75 78 C88 66 88 42 75 34Z" fill="${pal.dark}" stroke="${INK}" stroke-width="1.9"/>
          `;
        } else {
          // 优雅三叉草本细叶
          foliage = `
            <path d="M75 94 C54 78 36 52 30 28 C48 42 64 64 73 94Z" fill="${pal.dark}" stroke="${INK}" stroke-width="1.8"/>
            <path d="M75 94 C96 78 114 52 120 28 C102 42 86 64 77 94Z" fill="${pal.dark}" stroke="${INK}" stroke-width="1.8"/>
            <path d="M75 94 C64 62 64 36 75 16 C86 36 86 62 75 94Z" fill="${pal.light}" stroke="${INK}" stroke-width="1.9"/>
          `;
        }
        const bloom = hasBloom
          ? `<circle cx="75" cy="28" r="8" fill="${pal.accent}" stroke="${INK}" stroke-width="1.5"/><circle cx="75" cy="28" r="3.4" fill="#FFF7D6"/>`
          : `<circle cx="56" cy="54" r="4.5" fill="${pal.accent}" stroke="${INK}" stroke-width="1.4"/><circle cx="94" cy="52" r="4.5" fill="${pal.accent}" stroke="${INK}" stroke-width="1.4"/>`;
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            <g class="sway-group">
              ${foliage}
              ${bloom}
              ${statusBadge(mood, 125, 22)}
            </g>
            ${chibiPot(pal.pot, mood, pal.rim, pal.body, pal.dark)}
          </svg>
        `;
      }
    }
  }

  // ==================== 10+ 种完全不同的 Q 版小动物插画 ====================
  function drawPetByArchetype(arch, mood, seed) {
    switch (arch) {
      case "gecko":
        // 豹纹守宫：暖金胖尾巴 + 可爱豹纹斑点 + 大圆萌眼 + 砂岩生态缸
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            <rect x="16" y="114" width="118" height="28" rx="6" fill="#F2E4CC" stroke="${INK}" stroke-width="2"/>
            <path d="M22 128 Q56 120 88 127 T130 126" stroke="#C59858" stroke-width="1.8" fill="none"/>
            <g class="sway-group">
              <!-- 守宫招牌肥尾巴 -->
              <path d="M98 104 C126 105 135 84 122 72 C112 64 104 78 112 88" fill="#E6A84C" stroke="${INK}" stroke-width="2" stroke-linecap="round"/>
              <circle cx="122" cy="84" r="2.6" fill="#7D4919"/>
              <circle cx="115" cy="96" r="2.4" fill="#7D4919"/>
              <!-- 胖身子与小爪爪 -->
              <ellipse cx="72" cy="99" rx="32" ry="22" fill="#E8AE52" stroke="${INK}" stroke-width="2"/>
              <ellipse cx="72" cy="105" rx="19" ry="12" fill="#FBF2DE"/>
              <ellipse cx="48" cy="115" rx="8" ry="5" fill="#E8AE52" stroke="${INK}" stroke-width="1.7"/>
              <ellipse cx="94" cy="115" rx="8" ry="5" fill="#E8AE52" stroke="${INK}" stroke-width="1.7"/>
              <!-- 标志性大三角萌头 -->
              <ellipse cx="72" cy="63" rx="28" ry="23" fill="#F0BA5C" stroke="${INK}" stroke-width="2"/>
              <!-- 豹纹斑点 -->
              <circle cx="56" cy="50" r="3.4" fill="#8A521D" opacity="0.72"/>
              <circle cx="72" cy="46" r="3" fill="#8A521D" opacity="0.72"/>
              <circle cx="88" cy="51" r="3.4" fill="#8A521D" opacity="0.72"/>
              <circle cx="92" cy="91" r="3.5" fill="#8A521D" opacity="0.65"/>
              ${chibiCheeks(52, 92, 70)}
              <circle cx="59" cy="62" r="6.4" fill="#FAF8F3" stroke="${INK}" stroke-width="1.6"/>
              <circle cx="85" cy="62" r="6.4" fill="#FAF8F3" stroke="${INK}" stroke-width="1.6"/>
              ${chibiEyes(59, 85, 62, mood, 3.6)}
              ${chibiMouth(72, 73, mood)}
              ${statusBadge(mood, 124, 24)}
            </g>
          </svg>
        `;

      case "treefrog":
        // 雨林树蛙：头顶两只凸起大蛙眼 + 碧绿胖团子坐在宽阔大荷叶上（与守宫彻底区分！）
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            <ellipse cx="75" cy="144" rx="46" ry="6" fill="rgba(26,45,35,0.12)"/>
            <!-- 大片雨林碧绿树叶底座 -->
            <path d="M18 124 C22 106 128 106 132 124 C126 138 24 138 18 124Z" fill="#3E7F50" stroke="${INK}" stroke-width="2"/>
            <path d="M28 124 H122" stroke="#A6DBA9" stroke-width="1.6" opacity="0.6"/>
            <g class="sway-group">
              <!-- 蛙腿与吸盘小指 -->
              <ellipse cx="44" cy="108" rx="16" ry="12" fill="#63B26F" stroke="${INK}" stroke-width="2"/>
              <ellipse cx="106" cy="108" rx="16" ry="12" fill="#63B26F" stroke="${INK}" stroke-width="2"/>
              <circle cx="33" cy="117" r="4" fill="#E9B24C" stroke="${INK}" stroke-width="1.5"/>
              <circle cx="117" cy="117" r="4" fill="#E9B24C" stroke="${INK}" stroke-width="1.5"/>
              <!-- 圆滚滚胖青蛙身体 -->
              <ellipse cx="75" cy="90" rx="35" ry="29" fill="#6EC178" stroke="${INK}" stroke-width="2.1"/>
              <ellipse cx="75" cy="99" rx="23" ry="17" fill="#E8F5DF"/>
              <!-- 标志性头顶突出双眼包！ -->
              <circle cx="53" cy="58" r="14" fill="#6EC178" stroke="${INK}" stroke-width="2"/>
              <circle cx="97" cy="58" r="14" fill="#6EC178" stroke="${INK}" stroke-width="2"/>
              <circle cx="53" cy="58" r="9.5" fill="#FAF8F3" stroke="${INK}" stroke-width="1.6"/>
              <circle cx="97" cy="58" r="9.5" fill="#FAF8F3" stroke="${INK}" stroke-width="1.6"/>
              ${chibiEyes(53, 97, 58, mood, 4.4)}
              ${chibiCheeks(48, 102, 79, "#F59A8B")}
              ${chibiMouth(75, 79, mood)}
              ${statusBadge(mood, 128, 24)}
            </g>
          </svg>
        `;

      case "hamster":
        // 仓鼠布丁：圆滚滚毛球 + 鼓鼓颊囊 + 小爪爪抱着一颗瓜子
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            <ellipse cx="75" cy="143" rx="44" ry="6" fill="rgba(26,45,35,0.12)"/>
            <g class="sway-group">
              <circle cx="48" cy="46" r="13" fill="#E2AF6F" stroke="${INK}" stroke-width="2"/>
              <circle cx="48" cy="46" r="7" fill="#F5C9B8"/>
              <circle cx="102" cy="46" r="13" fill="#E2AF6F" stroke="${INK}" stroke-width="2"/>
              <circle cx="102" cy="46" r="7" fill="#F5C9B8"/>
              <ellipse cx="75" cy="91" rx="42" ry="45" fill="#EBC084" stroke="${INK}" stroke-width="2.1"/>
              <ellipse cx="75" cy="105" rx="29" ry="27" fill="#FCF6EA"/>
              <!-- 额头布丁条纹 -->
              <path d="M75 47 V58 M67 49 L69 57 M83 49 L81 57" stroke="#C58845" stroke-width="2.5" stroke-linecap="round"/>
              ${chibiCheeks(50, 100, 84, "#F09B88")}
              ${chibiEyes(59, 91, 73, mood, 4.4)}
              <ellipse cx="75" cy="80" rx="3.8" ry="2.6" fill="#C96B59"/>
              ${chibiMouth(75, 86, mood)}
              <!-- 小瓜子 + 两只小手 -->
              <ellipse cx="75" cy="108" rx="6" ry="9" fill="#5D5954" stroke="${INK}" stroke-width="1.5"/>
              <path d="M75 100 V116" stroke="#FAF8F3" stroke-width="1.5"/>
              <ellipse cx="62" cy="106" rx="8" ry="5.5" fill="#F5C9B8" stroke="${INK}" stroke-width="1.6"/>
              <ellipse cx="88" cy="106" rx="8" ry="5.5" fill="#F5C9B8" stroke="${INK}" stroke-width="1.6"/>
              ${statusBadge(mood, 126, 24)}
            </g>
          </svg>
        `;

      case "cat":
        // Q 版小猫：尖尖猫耳 + 胡须 + 额头M纹 + 翘起的猫尾巴
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            <ellipse cx="75" cy="144" rx="44" ry="5.5" fill="rgba(26,45,35,0.12)"/>
            <g class="sway-group">
              <!-- 翘起的尾巴 -->
              <path d="M104 122 C128 118 134 94 122 82" stroke="#E5A25C" stroke-width="11" stroke-linecap="round" fill="none"/>
              <path d="M104 122 C128 118 134 94 122 82" stroke="${INK}" stroke-width="2" stroke-linecap="round" fill="none" opacity="0.25"/>
              <!-- 尖尖猫耳 -->
              <path d="M42 64 L38 28 L64 46 Z" fill="#EAA862" stroke="${INK}" stroke-width="2" stroke-linejoin="round"/>
              <path d="M44 56 L43 36 L58 47 Z" fill="#F7C7BA"/>
              <path d="M108 64 L112 28 L86 46 Z" fill="#EAA862" stroke="${INK}" stroke-width="2" stroke-linejoin="round"/>
              <path d="M106 56 L107 36 L92 47 Z" fill="#F7C7BA"/>
              <!-- 身子与大圆猫头 -->
              <ellipse cx="75" cy="112" rx="30" ry="26" fill="#EAA862" stroke="${INK}" stroke-width="2"/>
              <ellipse cx="75" cy="117" rx="17" ry="16" fill="#FFF8EC"/>
              <ellipse cx="75" cy="70" rx="36" ry="30" fill="#F0B572" stroke="${INK}" stroke-width="2.1"/>
              <!-- 橘猫虎斑额纹 -->
              <path d="M75 41 V50 M67 43 L69 51 M83 43 L81 51" stroke="#C47832" stroke-width="2.6" stroke-linecap="round"/>
              <!-- 猫胡须 -->
              <path d="M32 70 L46 72 M31 78 L46 77 M118 70 L104 72 M119 78 L104 77" stroke="${INK}" stroke-width="1.5" stroke-linecap="round"/>
              ${chibiCheeks(52, 98, 78)}
              ${chibiEyes(60, 90, 68, mood, 4.3)}
              <path d="M72 74 H78 L75 78 Z" fill="#D97268"/>
              ${chibiMouth(75, 81, mood)}
              ${statusBadge(mood, 126, 22)}
            </g>
          </svg>
        `;

      case "dog":
        // Q 版小狗：垂耳/翘耳萌犬 + 红色小项圈 + 开心小爪爪
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            <ellipse cx="75" cy="144" rx="44" ry="5.5" fill="rgba(26,45,35,0.12)"/>
            <g class="sway-group">
              <!-- 摇摆小尾巴 -->
              <path d="M105 114 Q124 102 122 88" stroke="#D99B58" stroke-width="9" stroke-linecap="round"/>
              <!-- 软软垂耳 -->
              <ellipse cx="38" cy="74" rx="12" ry="23" transform="rotate(14 38 74)" fill="#B87A3F" stroke="${INK}" stroke-width="2"/>
              <ellipse cx="112" cy="74" rx="12" ry="23" transform="rotate(-14 112 74)" fill="#B87A3F" stroke="${INK}" stroke-width="2"/>
              <!-- 胖身子与红项圈 -->
              <ellipse cx="75" cy="113" rx="30" ry="25" fill="#E3AB6D" stroke="${INK}" stroke-width="2"/>
              <ellipse cx="75" cy="118" rx="17" ry="15" fill="#FFF7EA"/>
              <rect x="52" y="92" width="46" height="8" rx="4" fill="#D45446" stroke="${INK}" stroke-width="1.6"/>
              <circle cx="75" cy="100" r="4.5" fill="#F4C752" stroke="${INK}" stroke-width="1.4"/>
              <!-- 大狗头与嘴套 -->
              <ellipse cx="75" cy="68" rx="34" ry="29" fill="#EBB87B" stroke="${INK}" stroke-width="2.1"/>
              <ellipse cx="75" cy="78" rx="17" ry="12" fill="#FFF7EA"/>
              ${chibiCheeks(52, 98, 76)}
              ${chibiEyes(60, 90, 65, mood, 4.3)}
              <ellipse cx="75" cy="73" rx="5" ry="3.5" fill="${INK}"/>
              ${chibiMouth(75, 80, mood)}
              ${statusBadge(mood, 126, 22)}
            </g>
          </svg>
        `;

      case "rabbit":
        // Q 版萌兔：一对长长粉耳 + 奶油圆身体 + 小胡萝卜
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            <ellipse cx="75" cy="144" rx="42" ry="5.5" fill="rgba(26,45,35,0.12)"/>
            <g class="sway-group">
              <!-- 长长兔耳朵 -->
              <ellipse cx="57" cy="34" rx="10" ry="25" transform="rotate(-10 57 34)" fill="#FFFDF8" stroke="${INK}" stroke-width="2"/>
              <ellipse cx="57" cy="35" rx="5" ry="16" transform="rotate(-10 57 35)" fill="#F7C2C2"/>
              <ellipse cx="93" cy="34" rx="10" ry="25" transform="rotate(10 93 34)" fill="#FFFDF8" stroke="${INK}" stroke-width="2"/>
              <ellipse cx="93" cy="35" rx="5" ry="16" transform="rotate(10 93 35)" fill="#F7C2C2"/>
              <!-- 圆身子 + 大头 -->
              <ellipse cx="75" cy="114" rx="28" ry="24" fill="#FFFDF8" stroke="${INK}" stroke-width="2"/>
              <ellipse cx="75" cy="74" rx="33" ry="27" fill="#FFFDF8" stroke="${INK}" stroke-width="2.1"/>
              ${chibiCheeks(53, 97, 81, "#F6A6B2")}
              ${chibiEyes(61, 89, 71, mood, 4.2)}
              <ellipse cx="75" cy="78" rx="3.4" ry="2.2" fill="#E88794"/>
              ${chibiMouth(75, 83, mood)}
              <!-- 小胡萝卜 -->
              <path d="M67 110 L83 114 L71 128 Z" fill="#EB8242" stroke="${INK}" stroke-width="1.6" stroke-linejoin="round"/>
              <path d="M74 111 L78 104 M76 112 L82 108" stroke="#53965A" stroke-width="1.8" stroke-linecap="round"/>
              ${statusBadge(mood, 126, 24)}
            </g>
          </svg>
        `;

      case "bird":
        // Q 版玄凤鹦鹉/团子萌鸟：呆毛冠羽 + 标志性橙红腮红 + 停在木栖架上
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            <!-- 木头栖架 -->
            <rect x="20" y="122" width="110" height="10" rx="5" fill="#B88352" stroke="${INK}" stroke-width="2"/>
            <g class="sway-group">
              <!-- 翘翘头顶呆毛 -->
              <path d="M72 36 Q66 18 78 14 Q77 24 80 35" fill="#F4CC54" stroke="${INK}" stroke-width="1.8" stroke-linejoin="round"/>
              <!-- 圆滚滚团子鸟身 -->
              <ellipse cx="75" cy="82" rx="36" ry="42" fill="#FAF2D8" stroke="${INK}" stroke-width="2.1"/>
              <!-- 左右小翅膀 -->
              <ellipse cx="42" cy="88" rx="11" ry="20" transform="rotate(12 42 88)" fill="#E2D7BE" stroke="${INK}" stroke-width="1.9"/>
              <ellipse cx="108" cy="88" rx="11" ry="20" transform="rotate(-12 108 88)" fill="#E2D7BE" stroke="${INK}" stroke-width="1.9"/>
              <!-- 玄凤超可爱橘红圆腮红 -->
              <circle cx="53" cy="74" r="6.5" fill="#EF7D57" opacity="0.82"/>
              <circle cx="97" cy="74" r="6.5" fill="#EF7D57" opacity="0.82"/>
              ${chibiEyes(60, 90, 64, mood, 4.1)}
              <!-- 小弯喙 -->
              <path d="M70 70 Q75 66 80 70 L75 79 Z" fill="#E89D46" stroke="${INK}" stroke-width="1.6" stroke-linejoin="round"/>
              <!-- 小鸟爪 -->
              <path d="M64 122 V128 M68 122 V128 M82 122 V128 M86 122 V128" stroke="#E09458" stroke-width="2.5" stroke-linecap="round"/>
              ${statusBadge(mood, 126, 22)}
            </g>
          </svg>
        `;

      case "turtle":
        // Q 版小乌龟：圆拱六边形花纹龟壳 + 探出的萌龟头 + 水波
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            <rect x="16" y="114" width="118" height="28" rx="6" fill="#DCEFF5" stroke="${INK}" stroke-width="2"/>
            <path d="M22 128 Q50 122 76 128 T128 128" stroke="#4D8EA8" stroke-width="1.6" opacity="0.65"/>
            <g class="sway-group">
              <ellipse cx="48" cy="114" rx="11" ry="7.5" fill="#73AD77" stroke="${INK}" stroke-width="1.8"/>
              <ellipse cx="94" cy="114" rx="11" ry="7.5" fill="#73AD77" stroke="${INK}" stroke-width="1.8"/>
              <path d="M30 108 C32 60 108 60 110 108 Z" fill="#3F784E" stroke="${INK}" stroke-width="2.1"/>
              <path d="M51 108 L59 80 L81 80 L89 108 M59 80 L70 68 L81 80" stroke="#B2DFB8" stroke-width="1.7" fill="none"/>
              <rect x="27" y="103" width="86" height="9" rx="4.5" fill="#D4B272" stroke="${INK}" stroke-width="1.8"/>
              <circle cx="115" cy="84" r="18" fill="#82BC85" stroke="${INK}" stroke-width="2"/>
              ${chibiCheeks(106, 126, 90)}
              ${chibiEyes(112, 124, 80, mood, 3.2)}
              ${chibiMouth(118, 91, mood)}
              ${statusBadge(mood, 28, 28)}
            </g>
          </svg>
        `;

      case "fish":
        // Q 版小鱼/斗鱼：飘逸纱尾 + 泡泡 + 透明圆鱼缸与水草
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            <circle cx="75" cy="84" r="56" fill="#E1F2F7" stroke="${INK}" stroke-width="2.1"/>
            <path d="M25 60 Q52 53 75 60 T125 60" stroke="#62AAC7" stroke-width="1.8" opacity="0.7"/>
            <path d="M44 134 Q48 112 42 98 M108 134 Q102 114 110 100" stroke="#3F8254" stroke-width="3" stroke-linecap="round"/>
            <circle cx="44" cy="48" r="4" stroke="#266078" stroke-width="1.5"/>
            <circle cx="53" cy="39" r="2.5" stroke="#266078" stroke-width="1.4"/>
            <g class="sway-group">
              <path d="M50 88 C32 68 24 72 30 88 C24 104 32 108 50 88Z" fill="#E87D5B" stroke="${INK}" stroke-width="1.8"/>
              <path d="M68 68 Q80 50 96 64" fill="#F29E74" stroke="${INK}" stroke-width="1.7"/>
              <ellipse cx="82" cy="88" rx="32" ry="23" fill="#EC8C65" stroke="${INK}" stroke-width="2"/>
              <path d="M74 66 Q66 88 74 110" stroke="#FFF4EB" stroke-width="3" opacity="0.65"/>
              ${chibiCheeks(94, 108, 94, "#F5B5B5")}
              <circle cx="99" cy="83" r="5.5" fill="#FFF" stroke="${INK}" stroke-width="1.6"/>
              <circle cx="100" cy="83" r="3" fill="${INK}"/>
              <circle cx="99" cy="81.8" r="1.1" fill="#FFF"/>
              ${chibiMouth(105, 95, mood)}
              ${statusBadge(mood, 126, 26)}
            </g>
          </svg>
        `;

      case "hedgehog":
        // Q 版小刺猬：波浪刺毛披风 + 圆脸小黑鼻
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            <ellipse cx="75" cy="143" rx="46" ry="6" fill="rgba(26,45,35,0.12)"/>
            <g class="sway-group">
              <!-- 波浪刺衣 -->
              <path d="M32 114 C22 92 26 62 44 48 C56 36 94 36 106 48 C124 62 128 92 118 114 C112 128 38 128 32 114Z" fill="#7D624C" stroke="${INK}" stroke-width="2.1"/>
              <!-- 浅米色萌脸 -->
              <ellipse cx="75" cy="96" rx="34" ry="30" fill="#F6E9D2" stroke="${INK}" stroke-width="2"/>
              <circle cx="48" cy="70" r="8" fill="#E8D2B0" stroke="${INK}" stroke-width="1.7"/>
              <circle cx="102" cy="70" r="8" fill="#E8D2B0" stroke="${INK}" stroke-width="1.7"/>
              ${chibiCheeks(52, 98, 99)}
              ${chibiEyes(60, 90, 90, mood, 4.1)}
              <circle cx="75" cy="97" r="4" fill="${INK}"/>
              ${chibiMouth(75, 104, mood)}
              ${statusBadge(mood, 126, 24)}
            </g>
          </svg>
        `;

      default: {
        // 名称专属 Q 版程序化萌宠（按名称哈希变换耳型/毛色/领结，绝不撞脸）
        const palettes = [
          { body: "#E8BA84", belly: "#FFF8EC", ear: "#C68C52", bow: "#D95D48" },
          { body: "#B8C7D4", belly: "#F5F9FC", ear: "#7E94A8", bow: "#E8A83E" },
          { body: "#D9B7C4", belly: "#FDF4F7", ear: "#A97E8F", bow: "#4E8E62" },
          { body: "#C9C2AE", belly: "#FAF8F1", ear: "#8C846E", bow: "#3B7C96" },
        ];
        const pal = palettes[seed % palettes.length];
        const earMode = (seed >>> 3) % 3;
        const ears =
          earMode === 0
            ? `<circle cx="48" cy="46" r="14" fill="${pal.body}" stroke="${INK}" stroke-width="2"/><circle cx="102" cy="46" r="14" fill="${pal.body}" stroke="${INK}" stroke-width="2"/>`
            : earMode === 1
              ? `<path d="M44 60 L40 26 L66 44 Z" fill="${pal.body}" stroke="${INK}" stroke-width="2"/><path d="M106 60 L110 26 L84 44 Z" fill="${pal.body}" stroke="${INK}" stroke-width="2"/>`
              : `<ellipse cx="40" cy="64" rx="11" ry="20" transform="rotate(18 40 64)" fill="${pal.ear}" stroke="${INK}" stroke-width="2"/><ellipse cx="110" cy="64" rx="11" ry="20" transform="rotate(-18 110 64)" fill="${pal.ear}" stroke="${INK}" stroke-width="2"/>`;
        return `
          <svg class="mascot-svg" viewBox="0 0 150 156" fill="none">
            <ellipse cx="75" cy="144" rx="43" ry="5.5" fill="rgba(26,45,35,0.12)"/>
            <g class="sway-group">
              ${ears}
              <ellipse cx="75" cy="94" rx="40" ry="42" fill="${pal.body}" stroke="${INK}" stroke-width="2.1"/>
              <ellipse cx="75" cy="108" rx="26" ry="24" fill="${pal.belly}"/>
              <!-- 蝴蝶结 -->
              <path d="M64 102 L75 108 L64 114 Z M86 102 L75 108 L86 114 Z" fill="${pal.bow}" stroke="${INK}" stroke-width="1.4" stroke-linejoin="round"/>
              <circle cx="75" cy="108" r="3" fill="#FFF" stroke="${INK}" stroke-width="1.3"/>
              ${chibiCheeks(52, 98, 84)}
              ${chibiEyes(60, 90, 73, mood, 4.3)}
              <ellipse cx="75" cy="80" rx="3.8" ry="2.6" fill="${INK}"/>
              ${chibiMouth(75, 86, mood)}
              ${statusBadge(mood, 126, 22)}
            </g>
          </svg>
        `;
      }
    }
  }

  function renderChibiSVG({ speciesId = "", name = "", latin = "", ecoType = "plant", avatarTheme = "auto", mood = "calm" } = {}) {
    const match = matchSpeciesStyle(name || speciesId, ecoType, avatarTheme || speciesId, latin);
    const svg = match.isPet
      ? drawPetByArchetype(match.archetype, mood, match.seed)
      : drawPlantByArchetype(match.archetype, mood, match.seed);
    return { svg, match };
  }

  window.EcoMascot = {
    THEME_OPTIONS,
    matchSpeciesStyle,
    renderChibiSVG,
  };
})();

/**
 * Game_Page_v1.js
 * Logic for the Educational Image Compression Game (Professional Version)
 * --- Includes Colorblind Accessibility (a11y) & Full i18n Localization ---
 */

// ==========================================
// 1. i18n & Global State
// ==========================================
let currentLang = localStorage.getItem("appLang") || "en";

// static dictionary
const i18nDict = {
  en: {
    "nav-home": "<span class='nav-icon'>🏠</span> Home",
    "nav-learning": "<span class='nav-icon'>📚</span> Learning",
    "nav-games": "<span class='nav-icon'>🎯</span> Games",
    "nav-tests": "<span class='nav-icon'>📝</span> Tests",
    "nav-community": "<span class='nav-icon'>👥</span> Community",
    "bread-home": "Home",
    "bread-games": "Games",
    "btn-kids": "👶 Kids Mode",
    "tab-comp": "Compression Challenge",
    "tab-rle": "RLE Game",
    "tab-dct": "Advanced DCT Control",
    "instr-title": "Instructions",
    "ach-title": "🏅 My Achievements",
    "ach-comp-pro": "Compression Pro",
    "ach-comp-boss-desc": "Beat Ultimate Boss",
    "ach-rle-speed": "RLE Speedster",
    "ach-rle-speed-desc": "Solve RLE < 30s",
    "ach-rle-hard": "Hardcore Encoder",
    "ach-rle-hard-desc": "Beat RLE Hard Mode",
    "ach-dct-detective": "Freq Detective",
    "stat-score": "SCORE",
    "stat-time": "TIME",
    "metrics-title": "Quality Metrics",
    "upload-title": "Please upload an image",
    "upload-btn": "📂 Choose File",
    "upload-no-file": "No file chosen",
    "privacy-bold": "100% Private:",
    "privacy-desc": "Images are processed locally in your browser. No data is stored on our servers.",
    "rle-orig-data": "Original Data (Uncompressed)",
    "rem-size": "Remaining Size",
    "feedback-start": "Upload an image to start your career!",
    "btn-lang": "中文"
  },
  zh: {
    "nav-home": "<span class='nav-icon'>🏠</span> 首页",
    "nav-learning": "<span class='nav-icon'>📚</span> 学习",
    "nav-games": "<span class='nav-icon'>🎯</span> 游戏",
    "nav-tests": "<span class='nav-icon'>📝</span> 测试",
    "nav-community": "<span class='nav-icon'>👥</span> 社区",
    "bread-home": "首页",
    "bread-games": "游戏",
    "btn-kids": "👶 儿童模式",
    "tab-comp": "压缩挑战",
    "tab-rle": "RLE 编码",
    "tab-dct": "高级 DCT 控制",
    "instr-title": "游戏说明",
    "ach-title": "🏅 我的成就",
    "ach-comp-pro": "压缩专家",
    "ach-comp-boss-desc": "完成终极压缩挑战",
    "ach-rle-speed": "极速压缩者",
    "ach-rle-speed-desc": "30秒内解开 RLE",
    "ach-rle-hard": "超级编码员",
    "ach-rle-hard-desc": "通关 RLE 困难模式",
    "ach-dct-detective": "频率侦探",
    "stat-score": "得分",
    "stat-time": "时间",
    "metrics-title": "质量指标",
    "upload-title": "请上传一张图片",
    "upload-btn": "📂 选择文件",
    "upload-no-file": "未选择文件",
    "privacy-bold": "100% 安全：",
    "privacy-desc": "图片仅在您的浏览器中处理。我们不会在服务器上存储任何数据。",
    "rle-orig-data": "原始数据（未压缩）",
    "rem-size": "剩余体积",
    "feedback-start": "上传图片以开启您的压缩挑战！",
    "btn-lang": "English"
  }
};

// dynamic dictionary
const UI_TEXT = {
  en: {
    careerComplete: "🎉 Career Completed!",
    careerDesc: "You have satisfied all clients and conquered the Ultimate Boss! You are a Master Compression Engineer!",
    gameOver: "Game Over.",
    client: "Client",
    finalBoss: "🔥 Final Boss",
    targets: "Targets:",
    sizeMustBe: "📉 Size: Must be",
    qualMustBe: "✨ Quality: Must be",
    qualAny: "✨ Quality: Any quality is acceptable.",
    globalConst: "Global Constraints:",
    totalBudget: "📦 Total Budget:",
    used: "Used:",
    minAvg: "✨ Minimum Avg PSNR:",
    curAvg: "Current Avg:",
    subTracker: "Submission Tracker:",
    pending: "Pending your choice...",
    locked: "Locked",
    adjustSlider: "Adjust the slider to meet the targets...",
    fileTooLarge: "File is still too large!",
    qualityBlurry: "The quality is too blurry for the client!",
    contractFulfilled: "✅ Contract Fulfilled! Client is happy.",
    nextClient: "🚀 Next Client",
    clientRejected: "❌ Client Rejected:",
    versionSaved: "💾 Version saved! Now allocate space for the next one.",
    bossDefeated: "🏆 Ultimate Boss Defeated! Perfect Resource Management!",
    viewFinal: "🏆 View Final Results",
    bossFailed: "💥 Boss Fight Failed:",
    tryAgain: "Try again!",
    matchFound: "✅ Match Found! You've correctly identified the frequency cut-off.",
    notEvenClose: "❌ Not even close! Look closer at the details.",
    almostThere: "⚠️ Almost there! Fine-tune the slider.",
    rleChallenge: "RLE Challenge",
    pickDiff: "Pick your difficulty to begin the timer!",
    startChall: "▶ START CHALLENGE",
    origSeq: "Original Sequence",
    colorPls: "Color...",
    compressData: "🗜️ Compress Data!",
    backMenu: "⬅️ Back to Menu",
    showAns: "💡 Show Answer",
    countBlocks: "Count the blocks and compress!",
    oopsCheck: "❌ Oops! Check your numbers and colors again.",
    awesomeRle: "✅ Awesome! Data successfully compressed via RLE!",
    playAgain: "🔄 Play Again",
    changeDiff: "⬅️ Change Difficulty",
    ansRevealed: "Answer revealed. Timer stopped.",
    tryAnother: "🔄 Try Another"
  },
  zh: {
    careerComplete: "🎉 终极挑战完成！",
    careerDesc: "你已经满足了所有客户并完成了终极挑战！你已经是一名压缩大师了！",
    gameOver: "游戏结束。",
    client: "客户",
    finalBoss: "🔥 最终 Boss",
    targets: "目标：",
    sizeMustBe: "📉 体积：",
    qualMustBe: "✨ 画质：",
    qualAny: "✨ 画质：任何画质均可接受。",
    globalConst: "全局限制：",
    totalBudget: "📦 总预算：",
    used: "已用：",
    minAvg: "✨ 最低平均 PSNR：",
    curAvg: "当前平均：",
    subTracker: "提交记录：",
    pending: "等待你的选择...",
    locked: "未解锁",
    adjustSlider: "调整滑块以满足目标要求...",
    fileTooLarge: "文件仍然太大！",
    qualityBlurry: "画质太模糊，客户不满意！",
    contractFulfilled: "✅ 合约完成！客户非常满意。",
    nextClient: "🚀 下一位客户",
    clientRejected: "❌ 客户拒绝：",
    versionSaved: "💾 版本已保存！现在为下一个版本分配空间。",
    bossDefeated: "🏆 完成终极挑战！完美的资源管理！",
    viewFinal: "🏆 查看最终结果",
    bossFailed: "💥 Boss 战失败：",
    tryAgain: "再试一次！",
    matchFound: "✅ 匹配成功！你准确地找出了频率截止点。",
    notEvenClose: "❌ 差得远呢！仔细观察细节。",
    almostThere: "⚠️ 快到了！微调一下滑块。",
    rleChallenge: "RLE 挑战",
    pickDiff: "选择难度以开始计时！",
    startChall: "▶ 开始挑战",
    origSeq: "原始序列",
    colorPls: "选择颜色...",
    compressData: "🗜️ 压缩数据！",
    backMenu: "⬅️ 返回菜单",
    showAns: "💡 显示答案",
    countBlocks: "数一数方块并进行压缩！",
    oopsCheck: "❌ 哎呀！再检查一下你的答案。",
    awesomeRle: "✅ 太棒了！数据已通过 RLE 成功压缩！",
    playAgain: "🔄 再玩一次",
    changeDiff: "⬅️ 更改难度",
    ansRevealed: "答案已显示。计时停止。",
    tryAnother: "🔄 换个题目"
  }
};

const canvas = document.getElementById('gameCanvas');
const ctx = canvas.getContext('2d', { willReadFrequently: true });
const imageLoader = document.getElementById('imageLoader');
const uploadUI = document.getElementById('upload-ui');

const scoreDisplay = document.getElementById('score-display') || { innerText: "0" };;
const timeDisplay = document.getElementById('time-display');
const psnrDisplay = document.getElementById('psnr-display');
const ssimDisplay = document.getElementById('ssim-display');
const sizePercentage = document.getElementById('size-percentage');
const progressBarFill = document.getElementById('progress-bar-fill');
const feedbackMsg = document.getElementById('feedback-msg');

let originalImage = null;
let currentMode = 'compression';
let gameTimer = null;
let secondsElapsed = 0;
let isPlaying = false;
let baseFileSize = 100000;

let rleDifficulty = 'Easy';
let dctTargetBlur = 0;
let currentDCTBlur = 0;
let freqBackgroundCanvas = null;

let dctImageObj = null;
const DEFAULT_DCT_IMAGE_SRC = 'image_a48e5b.jpg';

function getRleColors() {
  return [
    { name: currentLang === 'en' ? 'Purple' : '紫色', hex: '#8b5cf6', initial: 'P' },
    { name: currentLang === 'en' ? 'Orange' : '橙色', hex: '#f59e0b', initial: 'O' },
    { name: currentLang === 'en' ? 'Teal'   : '青色', hex: '#14b8a6', initial: 'T' }
  ];
}

let compCurrentLevel = 0;
let ultimateSaves = [];

function getCompressionLevels() {
  return {
    en: [
      { type: 'standard', client: "Blogger Bob", story: "I need a tiny thumbnail for my blog list. It will be displayed very small, so I don't care if it's a bit blocky, just make it load FAST!", targetSize: 20, targetPSNR: 0 },
      { type: 'standard', client: "Social Media Influencer", story: "I'm posting this to MyGram. It needs to look decent on mobile phones, but the app limits my file size.", targetSize: 45, targetPSNR: 30 },
      { type: 'standard', client: "Professional Print Shop", story: "We are printing this for a billboard. We can tolerate a slightly large file, but the quality must be near-perfect! No visible artifacts allowed.", targetSize: 85, targetPSNR: 38 },
      { type: 'ultimate', client: "The Lead Web Developer", story: "I need 3 versions of this image: a Thumbnail, a Mobile display, and a High-Res Desktop version. You have a STRICT TOTAL BUDGET of 150% for all three combined! Average quality must stay above 28dB.", budget: 150, avgPSNR: 28 }
    ],
    zh: [
      { type: 'standard', client: "博主 Bob", story: "我需要一个极小的博客缩略图。它在屏幕上非常小，所以我不在乎它是否有点模糊，只要加载够快就行！", targetSize: 20, targetPSNR: 0 },
      { type: 'standard', client: "社交媒体网红", story: "我要把这个发到社交平台上。它在手机上看起来必须不错，但 APP 限制了我的文件大小。", targetSize: 45, targetPSNR: 30 },
      { type: 'standard', client: "专业打印店", story: "我们要把这个印在广告牌上。我们可以容忍稍大一点的文件，但画质必须近乎完美！不允许有可见的噪点。", targetSize: 85, targetPSNR: 38 },
      { type: 'ultimate', client: "首席 Web 开发者", story: "我需要这张图片的 3 个版本：缩略图、移动端显示图和高清桌面原图。你的总预算严格限制在 150% 内（三个相加）！平均画质必须保持在 28dB 以上。", budget: 150, avgPSNR: 28 }
    ]
  }[currentLang];
}

function getModeData() {
  return {
    en: {
      compression: {
        title: "Compression Challenge",
        instructions: `
                    <div id="comp-mission-brief" style="background: #e1f5fe; padding: 15px; border-left: 5px solid #3498db; border-radius: 4px; margin-bottom: 15px;">
                        <h4 style="color: #2980b9; margin-bottom: 5px;">Mission Board</h4>
                        <p>Upload an image to reveal your first client contract!</p>
                    </div>
                    <ul>
                        <li>Read the client's strict requirements carefully.</li>
                        <li>Adjust the slider to balance Size and Quality (PSNR).</li>
                        <li>Click <b>Submit</b> to evaluate your compression!</li>
                    </ul>`,
        controlsHtml: `
                    <div id="comp-controls-area" style="opacity: 0.5; pointer-events: none;">
                        <label style="font-weight: bold; color: #2c3e50;">Adjust JPEG Quality:</label>
                        <div class="slider-container" style="margin: 15px 0;">
                            <span style="color: #0d9488; font-weight: 600;">🧊 Low Size</span>
                            <input type="range" id="quality-slider" min="1" max="100" value="100" oninput="handleCompressionChange(this.value)">
                            <span style="color: #6366f1; font-weight: 600;">✨ High Quality</span>
                        </div>
                        <button class="btn btn-primary" id="comp-submit-btn" onclick="submitCompression()" style="width: 100%;">📬 Submit to Client</button>
                    </div>`
      },
      rle: {
        title: "RLE Puzzle (Run-Length Encoding)",
        instructions: `
                    <p style="margin-bottom: 15px;">Compress the data manually!</p>
                    <ul>
                        <li>Look at the sequence of colored blocks above.</li>
                        <li>Count how many consecutive blocks of the same color there are.</li>
                        <li>Input the number and select the color below.</li>
                        <li>Hit Compress and watch the space shrink!</li>
                    </ul>`,
        controlsHtml: `<div id="rle-inputs-container"></div>`
      },
      dct: {
        title: "Advanced DCT Control",
        instructions: `
                    <p style="margin-bottom: 15px;">DCT separates images into frequency components.</p>
                    <ul>
                        <li><strong>Top-Left (Origin):</strong> Low frequencies (general colors).</li>
                        <li><strong>Bottom-Right:</strong> High frequencies (sharp edges/details).</li>
                        <li>Watch the Frequency Map: as you cut high frequencies, the image blurs, but file size drops massively!</li>
                    </ul>`,
        controlsHtml: ``
      }
    },
    zh: {
      compression: {
        title: "图像压缩挑战",
        instructions: `
                    <div id="comp-mission-brief" style="background: #e1f5fe; padding: 15px; border-left: 5px solid #3498db; border-radius: 4px; margin-bottom: 15px;">
                        <h4 style="color: #2980b9; margin-bottom: 5px;">任务板</h4>
                        <p>请上传一张图片来解锁你的第一个客户挑战！</p>
                    </div>
                    <ul>
                        <li>仔细阅读客户的要求。</li>
                        <li>调整滑块以平衡体积 (Size) 和画质 (PSNR)。</li>
                        <li>点击 <b>提交</b> 来验证你的压缩结果！</li>
                    </ul>`,
        controlsHtml: `
                    <div id="comp-controls-area" style="opacity: 0.5; pointer-events: none;">
                        <label style="font-weight: bold; color: #2c3e50;">调整 JPEG 质量:</label>
                        <div class="slider-container" style="margin: 15px 0;">
                            <span style="color: #0d9488; font-weight: 600;">🧊 体积小</span>
                            <input type="range" id="quality-slider" min="1" max="100" value="100" oninput="handleCompressionChange(this.value)">
                            <span style="color: #6366f1; font-weight: 600;">✨ 高画质</span>
                        </div>
                        <button class="btn btn-primary" id="comp-submit-btn" onclick="submitCompression()" style="width: 100%;">📬 提交给客户</button>
                    </div>`
      },
      rle: {
        title: "RLE 编码",
        instructions: `
                    <p style="margin-bottom: 15px;">手动压缩数据！</p>
                    <ul>
                        <li>观察上方彩色方块的序列。</li>
                        <li>数一数连续相同颜色的方块有多少个。</li>
                        <li>在下方输入数量并选择颜色。</li>
                        <li>点击压缩，看着空间缩小！</li>
                    </ul>`,
        controlsHtml: `<div id="rle-inputs-container"></div>`
      },
      dct: {
        title: "高级 DCT 控制",
        instructions: `
                    <p style="margin-bottom: 15px;">DCT 将图像分解为不同频率。</p>
                    <ul>
                        <li><strong>左上 (原点):</strong> 低频 (整体颜色)。</li>
                        <li><strong>右下:</strong> 高频 (锐利边缘/细节)。</li>
                        <li>观察频率图：当你切除高频时，图像会变模糊，但文件体积会大幅下降！</li>
                    </ul>`,
        controlsHtml: ``
      }
    }
  }[currentLang];
}

// ==========================================
// 2. Setup & Upload Logic
// ==========================================
imageLoader.addEventListener('change', handleImageUpload);

function handleImageUpload(e) {
  const reader = new FileReader();
  reader.onload = function(event) {
    const img = new Image();
    img.onload = function() {
      originalImage = img;
      uploadUI.style.display = 'none';
      canvas.style.display = 'block';

      const container = canvas.parentElement;
      const maxWidth = container.clientWidth - 20;
      const maxHeight = container.clientHeight - 20;

      let width = img.width;
      let height = img.height;

      if (width > maxWidth) {
        height *= maxWidth / width;
        width = maxWidth;
      }
      if (height > maxHeight) {
        width *= maxHeight / height;
        height = maxHeight;
      }

      canvas.width = width;
      canvas.height = height;

      resetCanvas();

      if (currentMode === 'compression') {
        compCurrentLevel = 0;
        ultimateSaves = [];
        loadCompressionLevel();
        startGame();
      }
    }
    img.src = event.target.result;
  }
  if (e.target.files[0]) {
    reader.readAsDataURL(e.target.files[0]);
    const proFileNameDisplay = document.getElementById('pro-file-name');
    if (proFileNameDisplay) {
      proFileNameDisplay.innerText = e.target.files[0].name;
    }
  }
}

function resetCanvas() {
  if (!originalImage) return;
  ctx.filter = 'none';
  ctx.drawImage(originalImage, 0, 0, canvas.width, canvas.height);
}

function loadDCTImage(callback) {
  if (dctImageObj) return callback();
  const img = new Image();
  img.onload = () => { dctImageObj = img; callback(); };
  img.src = DEFAULT_DCT_IMAGE_SRC;
}

// ==========================================
// 3. Tab Switching Logic
// ==========================================
function switchMode(mode) {
  currentMode = mode;
  const data = getModeData()[mode];

  const buttons = document.querySelectorAll('.tab-btn');
  buttons.forEach(btn => btn.classList.remove('active'));

  if (mode === 'compression') buttons[0].classList.add('active');
  else if (mode === 'rle') buttons[1].classList.add('active');
  else if (mode === 'dct') buttons[2].classList.add('active');

  const titleEl = document.getElementById('page-title');
  if(titleEl) titleEl.innerText = data.title;

  const breadcrumbEl = document.getElementById('breadcrumb-title');
  if(breadcrumbEl) breadcrumbEl.innerText = data.title;
  const instEl = document.getElementById('instruction-content');
  if(instEl) instEl.innerHTML = data.instructions;

  const specificControls = document.getElementById('specific-controls');
  if (specificControls) specificControls.innerHTML = data.controlsHtml;

  const rleVisualArea = document.getElementById('rle-visual-area');
  const canvasContainer = document.getElementById('canvas-container');
  const metricsBox = document.querySelector('.metrics-box');
  const bottomControls = document.querySelector('.game-panel > .controls');

  pauseGame();
  secondsElapsed = 0;
  timeDisplay.innerText = "00:00";

  if (mode === 'rle') {
    canvasContainer.style.display = 'flex';
    canvas.style.display = 'none';
    uploadUI.style.display = 'none';
    rleVisualArea.style.display = 'flex';
    if (metricsBox) metricsBox.style.display = 'none';
    if (bottomControls) bottomControls.style.display = 'none';
    showRLEStartScreen();

  } else if (mode === 'dct') {
    canvasContainer.style.display = 'none';
    rleVisualArea.style.display = 'none';
    if (metricsBox) metricsBox.style.display = 'flex';
    if (bottomControls) bottomControls.style.display = 'none';
    showDCTStartScreen();

  } else {
    rleVisualArea.style.display = 'none';
    canvasContainer.style.display = 'flex';
    if (metricsBox) metricsBox.style.display = 'flex';
    if (bottomControls) bottomControls.style.display = 'none';

    if (originalImage) {
      canvas.style.display = 'block';
      uploadUI.style.display = 'none';
      loadCompressionLevel();
      startGame();
    } else {
      canvas.style.display = 'none';
      uploadUI.style.display = 'block';
      scoreDisplay.innerText = "0";
      feedbackMsg.innerText = UI_TEXT[currentLang].feedbackStart || i18nDict[currentLang]["feedback-start"];
    }
  }
}

// ==========================================
// 4. Compression Challenge Logic
// ==========================================
let currentCompMetrics = { size: 100, psnr: "Infinity" };

function loadCompressionLevel() {
  const ui = UI_TEXT[currentLang];
  const levels = getCompressionLevels();

  if (compCurrentLevel >= levels.length) {
    document.getElementById('comp-mission-brief').innerHTML = `
            <h4 style="color: #27ae60;">${ui.careerComplete}</h4>
            <p>${ui.careerDesc}</p>
        `;
    const controls = document.getElementById('comp-controls-area');
    if(controls) controls.style.display = 'none';
    feedbackMsg.style.color = "#2ecc71";
    feedbackMsg.innerText = ui.gameOver;
    pauseGame();
    return;
  }

  const level = levels[compCurrentLevel];
  const brief = document.getElementById('comp-mission-brief');
  const submitBtn = document.getElementById('comp-submit-btn');

  if (level.type === 'standard') {
    brief.style.borderLeft = "5px solid #3498db";
    brief.style.background = "#e1f5fe";
    brief.innerHTML = `
            <h4 style="color: #2980b9; margin-bottom: 5px;">${ui.client} ${compCurrentLevel + 1}: ${level.client}</h4>
            <p style="font-size: 14px; font-style: italic; color: #555; margin-bottom: 10px;">"${level.story}"</p>
            <div style="background: #fff; padding: 10px; border-radius: 4px; border: 1px solid #bce8f1;">
                <b style="color: #e74c3c;">${ui.targets}</b><br>
                ${ui.sizeMustBe} <b>&le; ${level.targetSize}%</b><br>
                ${level.targetPSNR > 0 ? `${ui.qualMustBe} <b>&ge; ${level.targetPSNR} dB</b>` : ui.qualAny}
            </div>
        `;
    submitBtn.innerText = currentLang === 'en' ? "📬 Submit to Client" : "📬 提交给客户";
    submitBtn.style.backgroundColor = "#2ecc71";
    submitBtn.style.color = "#fff";

  } else if (level.type === 'ultimate') {
    let totalUsed = ultimateSaves.reduce((sum, save) => sum + save.size, 0);
    let stages = currentLang === 'en'
        ? ["Thumbnail", "Mobile Display", "High-Res Desktop"]
        : ["缩略图", "移动端显示", "高清桌面"];
    let currentTarget = stages[ultimateSaves.length];

    let historyHtml = '<ul style="margin: 10px 0 0 0; padding-left: 20px; font-size: 13px;">';
    for (let i = 0; i < 3; i++) {
      if (i < ultimateSaves.length) {
        historyHtml += `<li style="color: #27ae60;">✅ ${stages[i]}: ${currentLang==='en'?'Size':'体积'} <b>${ultimateSaves[i].size}%</b>, PSNR <b>${ultimateSaves[i].psnr}dB</b></li>`;
      } else if (i === ultimateSaves.length) {
        historyHtml += `<li style="color: #e67e22; font-weight:bold;">▶ ${stages[i]}: ${ui.pending}</li>`;
      } else {
        historyHtml += `<li style="color: #95a5a6;">⏳ ${stages[i]}: ${ui.locked}</li>`;
      }
    }
    historyHtml += '</ul>';

    let currentAvgPsnr = ultimateSaves.length > 0
        ? (ultimateSaves.reduce((sum, s) => sum + s.psnr, 0) / ultimateSaves.length).toFixed(1)
        : "0.0";

    brief.style.borderLeft = "5px solid #8e44ad";
    brief.style.background = "#f4ecf7";
    brief.innerHTML = `
            <h4 style="color: #8e44ad; margin-bottom: 5px;">${ui.finalBoss}: ${level.client}</h4>
            <p style="font-size: 14px; font-style: italic; color: #555; margin-bottom: 10px;">"${level.story}"</p>
            <div style="background: #fff; padding: 10px; border-radius: 4px; border: 1px solid #d2b4de;">
                <b style="color: #e74c3c;">${ui.globalConst}</b><br>
                ${ui.totalBudget} <b>${level.budget}%</b> (${ui.used} <span style="color:${totalUsed>level.budget?'red':'#2ecc71'}">${totalUsed}%</span>)<br>
                ${ui.minAvg} <b>${level.avgPSNR} dB</b> (${ui.curAvg} ${currentAvgPsnr} dB)<br>
                <hr style="margin: 8px 0; border: 0; border-top: 1px dashed #eee;">
                <b style="color: #2980b9;">${ui.subTracker}</b>
                ${historyHtml}
            </div>
        `;
    submitBtn.innerText = currentLang === 'en' ? `💾 Save ${currentTarget} Version` : `💾 保存 ${currentTarget} 版本`;
    submitBtn.style.backgroundColor = "#9b59b6";
    submitBtn.style.color = "#fff";
  }

  const controls = document.getElementById('comp-controls-area');
  if (controls) {
    controls.style.opacity = '1';
    controls.style.pointerEvents = 'auto';
    document.getElementById('quality-slider').value = 100;
  }

  handleCompressionChange(100);
  feedbackMsg.style.color = "#7f8c8d";
  feedbackMsg.innerText = ui.adjustSlider;
}

function handleCompressionChange(quality) {
  if (!originalImage) return;
  resetCanvas();

  const qualityLevel = quality / 100;
  const compressedDataUrl = canvas.toDataURL('image/jpeg', qualityLevel);
  const img = new Image();

  img.onload = () => {
    ctx.drawImage(img, 0, 0, canvas.width, canvas.height);

    currentCompMetrics.size = Math.max(5, Math.floor(qualityLevel * 95 + 5));
    currentCompMetrics.psnr = qualityLevel === 1 ? "Infinity" : (20 + (qualityLevel * 25)).toFixed(1);
    const ssim = qualityLevel === 1 ? "1.00" : (0.50 + (qualityLevel * 0.49)).toFixed(2);

    sizePercentage.innerText = `${currentCompMetrics.size}%`;
    progressBarFill.style.width = `${currentCompMetrics.size}%`;
    psnrDisplay.innerText = `PSNR: ${currentCompMetrics.psnr} ${currentCompMetrics.psnr !== "Infinity" ? 'dB' : ''}`;
    ssimDisplay.innerText = `SSIM: ${ssim}`;
  };
  img.src = compressedDataUrl;
}

function submitCompression() {
  const ui = UI_TEXT[currentLang];
  const levels = getCompressionLevels();
  const level = levels[compCurrentLevel];
  const currentPSNRValue = currentCompMetrics.psnr === "Infinity" ? 100 : parseFloat(currentCompMetrics.psnr);

  if (level.type === 'standard') {
    let isSuccess = true;
    let failReason = "";

    if (currentCompMetrics.size > level.targetSize) {
      isSuccess = false;
      failReason = ui.fileTooLarge;
    } else if (currentPSNRValue < level.targetPSNR) {
      isSuccess = false;
      failReason = ui.qualityBlurry;
    }

    if (isSuccess) {
      playSuccessSound();
      checkAchievements('compression_saved', currentCompMetrics.size);

      feedbackMsg.style.color = "#2ecc71";
      feedbackMsg.innerText = `${ui.contractFulfilled} (+500 pts)`;

      let currentScore = parseInt(scoreDisplay.innerText) || 0;
      scoreDisplay.innerText = currentScore + 500 + (level.targetSize - currentCompMetrics.size) * 10;

      const btn = document.getElementById('comp-submit-btn');
      btn.innerText = ui.nextClient;
      btn.style.backgroundColor = "#f39c12";
      btn.onclick = () => {
        compCurrentLevel++;
        loadCompressionLevel();
        btn.onclick = submitCompression;
      };
    } else {
      feedbackMsg.style.color = "#e74c3c";
      feedbackMsg.innerText = `${ui.clientRejected} ${failReason}`;
      document.getElementById('comp-controls-area').animate([
        { transform: 'translateX(0)' }, { transform: 'translateX(-10px)' },
        { transform: 'translateX(10px)' }, { transform: 'translateX(0)' }
      ], { duration: 300 });

      let currentScore = parseInt(scoreDisplay.innerText) || 0;
      if (currentScore > 50) scoreDisplay.innerText = currentScore - 50;
    }

  } else if (level.type === 'ultimate') {
    ultimateSaves.push({ size: currentCompMetrics.size, psnr: currentPSNRValue });

    if (ultimateSaves.length < 3) {
      playSuccessSound();
      checkAchievements('compression_saved', currentCompMetrics.size);

      feedbackMsg.style.color = "#3498db";
      feedbackMsg.innerText = ui.versionSaved;
      loadCompressionLevel();
    } else {
      let totalSize = ultimateSaves.reduce((sum, s) => sum + s.size, 0);
      let avgPSNR = ultimateSaves.reduce((sum, s) => sum + s.psnr, 0) / 3;

      if (totalSize <= level.budget && avgPSNR >= level.avgPSNR) {
        playSuccessSound();
        checkAchievements('compression_boss');

        feedbackMsg.style.color = "#2ecc71";
        feedbackMsg.innerText = `${ui.bossDefeated} (+2000 pts)`;

        let currentScore = parseInt(scoreDisplay.innerText) || 0;
        scoreDisplay.innerText = currentScore + 2000;

        const btn = document.getElementById('comp-submit-btn');
        btn.innerText = ui.viewFinal;
        btn.style.backgroundColor = "#f1c40f";
        btn.onclick = () => {
          compCurrentLevel++;
          loadCompressionLevel();
        };
      } else {
        let failReason = totalSize > level.budget
            ? `${currentLang==='en'?'Exceeded Budget':'超出预算'} (${totalSize}% > ${level.budget}%)!`
            : `${currentLang==='en'?'Average PSNR too low':'平均画质过低'} (${avgPSNR.toFixed(1)} < ${level.avgPSNR})!`;

        feedbackMsg.style.color = "#e74c3c";
        feedbackMsg.innerText = `${ui.bossFailed} ${failReason} ${ui.tryAgain}`;

        document.getElementById('comp-controls-area').animate([
          { transform: 'translateX(0)' }, { transform: 'translateX(-10px)' },
          { transform: 'translateX(10px)' }, { transform: 'translateX(0)' }
        ], { duration: 300 });

        let currentScore = parseInt(scoreDisplay.innerText) || 0;
        if (currentScore > 200) scoreDisplay.innerText = currentScore - 200;

        ultimateSaves = [];
        setTimeout(loadCompressionLevel, 2000);
      }
    }
  }
}

// ==========================================
// 5. DCT Challenge Logic
// ==========================================
function showDCTStartScreen() {
  pauseGame();
  timeDisplay.innerText = "00:00";

  const ui = UI_TEXT[currentLang];
  const t1 = currentLang === 'en' ? "Frequency Detective" : "频率侦探";
  const t2 = currentLang === 'en' ? "Find the hidden frequency cut-off point!" : "找出隐藏的频率截止点！";

  const area = document.getElementById('specific-controls');
  area.innerHTML = `
        <div class="rle-start-screen" style="padding: 40px 0;">
            <h3 style="color: #2c3e50; font-size: 28px;">${t1}</h3>
            <p>${t2}</p>
            <button class="btn btn-primary" style="font-size: 18px; padding: 12px 30px; margin-top: 20px;" onclick="startDCTChallenge()">${ui.startChall}</button>
        </div>
    `;

  loadDCTImage(() => {});
}

function startDCTChallenge() {
  loadDCTImage(() => {
    dctTargetBlur = Math.floor(Math.random() * 13) + 2;
    currentDCTBlur = 0;

    const ui = UI_TEXT[currentLang];
    const controls = document.getElementById('specific-controls');

    const l1 = currentLang === 'en' ? 'TARGET BLUR' : '目标模糊度';
    const l2 = currentLang === 'en' ? 'YOUR IMAGE' : '你的图像';
    const l3 = currentLang === 'en' ? 'FREQ MAP' : '频率图';
    const l4 = currentLang === 'en' ? 'Adjust Low-Pass Filter (Cut High Frequencies):' : '调整低通滤波器（切除高频）:';

    controls.innerHTML = `
            <div class="dct-challenge-container" style="display: flex; flex-direction: column; align-items: center; gap: 20px; width: 100%;">
                
                <div style="display: flex; gap: 20px; justify-content: center; width: 100%;">
                    <div style="text-align: center; flex: 1;">
                        <span style="font-weight: 700; color: #4f46e5; font-size: 15px; letter-spacing: 1px;">${l1}</span>
                        <canvas id="targetCanvas" style="display: block; margin: 10px auto 0; width: 100%; max-width: 400px; border: 3px solid rgba(79, 70, 229, 0.3); border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); aspect-ratio: 4/3; object-fit: cover;"></canvas>
                    </div>
                    <div style="text-align: center; flex: 1;">
                        <span style="font-weight: 700; color: #0284c7; font-size: 15px; letter-spacing: 1px;">${l2}</span>
                        <canvas id="currentCanvas" style="display: block; margin: 10px auto 0; width: 100%; max-width: 400px; border: 3px solid rgba(2, 132, 199, 0.3); border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); aspect-ratio: 4/3; object-fit: cover;"></canvas>
                    </div>
                </div>

                <div style="display: flex; gap: 20px; align-items: center; background: #f8fafc; padding: 20px; border-radius: 12px; width: 100%; max-width: 800px; border: 1px solid #e2e8f0;">
                    <div style="text-align:center">
                        <span style="font-weight: 600; color: #64748b; font-size: 12px; letter-spacing: 1px;">${l3}</span><br>
                        <canvas id="dct-freq-canvas" width="100" height="100" style="display: block; margin: 8px auto 0; background: #0f172a; border-radius: 8px; box-shadow: inset 0 2px 4px rgba(0,0,0,0.5);"></canvas>
                    </div>
                    <div style="flex: 1;">
                        <label style="font-weight: 600; color: #334155;">${l4}</label>
                        <input type="range" id="dct-slider" min="0" max="20" value="0" style="width: 100%; margin-top: 15px;" oninput="handleDCTChange(this.value)">
                    </div>
                </div>

                <div class="rle-helper-row" style="display: flex; gap: 15px; margin-top: 10px;">
                    <button class="btn btn-outline" onclick="showDCTStartScreen()">${currentLang==='en'?'⬅️ Back':'⬅️ 返回'}</button>
                    <button class="btn btn-primary" onclick="checkDCTMatch()">${currentLang==='en'?'Check Match!':'校验匹配！'}</button>
                </div>
            </div>
        `;
    const tCanvas = document.getElementById('targetCanvas');
    tCanvas.width = 400; tCanvas.height = 300;
    const tCtx = tCanvas.getContext('2d');
    tCtx.filter = `blur(${dctTargetBlur}px)`;
    tCtx.drawImage(dctImageObj, 0, 0, 400, 300);

    const cCanvas = document.getElementById('currentCanvas');
    cCanvas.width = 400; cCanvas.height = 300;

    secondsElapsed = 0;
    timeDisplay.innerText = "00:00";
    startGame();
    handleDCTChange(0);

    feedbackMsg.innerText = currentLang === 'en' ? "Match the Target Blur to pass!" : "匹配目标模糊度以过关！";
    feedbackMsg.style.color = "#7f8c8d";
  });
}

function getFreqBackground(w, h) {
  if (!freqBackgroundCanvas) {
    freqBackgroundCanvas = document.createElement('canvas');
    freqBackgroundCanvas.width = w;
    freqBackgroundCanvas.height = h;
    const bCtx = freqBackgroundCanvas.getContext('2d');
    bCtx.fillStyle = '#000';
    bCtx.fillRect(0, 0, w, h);
    for(let i=0; i<500; i++) {
      const x = Math.pow(Math.random(), 2) * w;
      const y = Math.pow(Math.random(), 2) * h;
      const intensity = Math.floor(255 - (Math.sqrt(x*x + y*y)/w * 200));
      bCtx.fillStyle = `rgba(${intensity}, ${intensity}, 255, ${Math.random()})`;
      bCtx.fillRect(x, y, 1.5, 1.5);
    }
    bCtx.fillStyle = '#fff';
    bCtx.beginPath(); bCtx.arc(0, 0, 5, 0, Math.PI*2); bCtx.fill();
  }
  return freqBackgroundCanvas;
}

function handleDCTChange(blurAmount) {
  currentDCTBlur = parseFloat(blurAmount);
  if (!dctImageObj) return;

  const cCanvas = document.getElementById('currentCanvas');
  if (cCanvas) {
    const cCtx = cCanvas.getContext('2d');
    cCtx.filter = `blur(${blurAmount}px)`;
    cCtx.clearRect(0, 0, cCanvas.width, cCanvas.height);
    cCtx.drawImage(dctImageObj, 0, 0, cCanvas.width, cCanvas.height);
  }

  const freqCanvas = document.getElementById('dct-freq-canvas');
  if (freqCanvas) {
    const fCtx = freqCanvas.getContext('2d');
    const w = freqCanvas.width;
    const h = freqCanvas.height;

    fCtx.drawImage(getFreqBackground(w, h), 0, 0);

    const cutRatio = 1 - (blurAmount / 22);
    const radius = Math.max(5, (w * 1.5) * cutRatio);

    fCtx.fillStyle = 'rgba(99, 102, 241, 0.5)';
    fCtx.beginPath();
    fCtx.moveTo(0,0); fCtx.lineTo(w,0); fCtx.lineTo(w,h); fCtx.lineTo(0,h); fCtx.lineTo(0,0);
    fCtx.arc(0, 0, radius, 0, Math.PI / 2, false);
    fCtx.fill();
    fCtx.strokeStyle = '#6366f1';
    fCtx.lineWidth = 2;
    fCtx.beginPath();
    fCtx.arc(0, 0, radius, 0, Math.PI / 2, false);
    fCtx.stroke();
  }

  const sizeRatio = Math.max(15, 100 - (blurAmount * 4));
  const psnr = Math.max(15, (40 - blurAmount * 1.5)).toFixed(1);
  const ssim = Math.max(0.3, (0.98 - blurAmount * 0.03)).toFixed(2);

  sizePercentage.innerText = `${sizeRatio}%`;
  progressBarFill.style.width = `${sizeRatio}%`;
  psnrDisplay.innerText = `PSNR: ${psnr} dB`;
  ssimDisplay.innerText = `SSIM: ${ssim}`;
}

function checkDCTMatch() {
  const ui = UI_TEXT[currentLang];
  const diff = Math.abs(currentDCTBlur - dctTargetBlur);
  if (diff <= 1.0) {
    pauseGame();
    playSuccessSound();

    checkAchievements('dct_complete');

    feedbackMsg.innerText = `${ui.matchFound} (+500 pts)`;
    feedbackMsg.style.color = "#2ecc71";

    const bonus = Math.max(0, 500 - secondsElapsed * 10);
    scoreDisplay.innerText = parseInt(scoreDisplay.innerText) + bonus;

    const btn = document.querySelector('.dct-challenge-container .btn-primary');
    if (btn) {
      btn.innerHTML = ui.playAgain;
      btn.style.background = "var(--accent-color)";
      btn.style.borderColor = "var(--accent-color)";
      btn.style.boxShadow = "0 4px 14px 0 rgba(245, 158, 11, 0.4)";

      btn.onclick = () => {
        btn.style.background = "";
        btn.style.borderColor = "";
        btn.style.boxShadow = "";
        startDCTChallenge();
      };
    }
  } else {
    feedbackMsg.innerText = diff > 6 ? ui.notEvenClose : ui.almostThere;
    feedbackMsg.style.color = "#e74c3c";
  }
}

// ==========================================
// 6. RLE Puzzle Logic
// ==========================================
function showRLEStartScreen() {
  pauseGame();
  timeDisplay.innerText = "00:00";
  const ui = UI_TEXT[currentLang];

  const area = document.getElementById('rle-visual-area');
  area.innerHTML = `
        <div class="rle-start-screen">
            <h2 style="color: #2c3e50;">${ui.rleChallenge}</h2>
            <p>${ui.pickDiff}</p>
            <div class="difficulty-group">
                <button class="diff-btn easy ${rleDifficulty==='Easy'?'selected':''}" onclick="setRleDifficulty('Easy')">${currentLang==='en'?'Easy':'简单'}</button>
                <button class="diff-btn medium ${rleDifficulty==='Medium'?'selected':''}" onclick="setRleDifficulty('Medium')">${currentLang==='en'?'Medium':'中等'}</button>
                <button class="diff-btn hard ${rleDifficulty==='Hard'?'selected':''}" onclick="setRleDifficulty('Hard')">${currentLang==='en'?'Hard':'困难'}</button>
            </div>
            <button class="btn btn-primary" style="font-size: 20px; padding: 12px 40px; margin-top: 20px;" onclick="startRLEChallenge()">${ui.startChall}</button>
        </div>
    `;
  document.getElementById('specific-controls').innerHTML = '';
}

function setRleDifficulty(diff) {
  rleDifficulty = diff;
  showRLEStartScreen();
}

function startRLEChallenge() {
  pauseGame();
  secondsElapsed = 0;
  timeDisplay.innerText = "00:00";
  scoreDisplay.innerText = "1000";

  const ui = UI_TEXT[currentLang];
  const area = document.getElementById('rle-visual-area');
  area.innerHTML = `
        <h3 style="margin-bottom: 20px; color: #2c3e50; text-align: center;">${ui.origSeq}</h3>
        <div id="rle-blocks-container" class="rle-blocks-container"></div>
    `;

  initRLEPuzzleWithDifficulty(rleDifficulty);
  startGame();
}

function initRLEPuzzleWithDifficulty(diff) {
  let targetTotal = 10;
  let segmentCount = 3;

  if (diff === 'Medium') { targetTotal = 20; segmentCount = 5; }
  if (diff === 'Hard') { targetTotal = 40; segmentCount = 8; }

  const blocksContainer = document.getElementById('rle-blocks-container');
  blocksContainer.style.display = 'grid';
  blocksContainer.style.gridTemplateColumns = 'repeat(10, 40px)';
  blocksContainer.style.gap = '8px 5px';
  blocksContainer.style.justifyContent = 'center';
  blocksContainer.style.margin = '0 auto';
  blocksContainer.style.padding = '20px';
  blocksContainer.style.background = '#f8f9fa';
  blocksContainer.style.borderRadius = '10px';
  blocksContainer.style.boxShadow = 'inset 0 2px 4px rgba(0,0,0,0.1)';
  blocksContainer.style.width = 'max-content';

  const controlsContainer = document.getElementById('specific-controls');
  controlsContainer.innerHTML = '<div id="rle-inputs-container"></div>';
  const inputsContainer = document.getElementById('rle-inputs-container');

  currentRLEAnswer = [];
  totalOriginalBlocks = targetTotal;

  let counts = Array(segmentCount).fill(1);
  let remaining = targetTotal - segmentCount;

  while (remaining > 0) {
    let idx = Math.floor(Math.random() * segmentCount);
    if (counts[idx] < 12) {
      counts[idx]++;
      remaining--;
    }
  }

  const RLE_COLORS = getRleColors();
  let lastColorIndex = -1;
  for (let i = 0; i < segmentCount; i++) {
    let colorIndex;
    do { colorIndex = Math.floor(Math.random() * RLE_COLORS.length); } while (colorIndex === lastColorIndex);
    lastColorIndex = colorIndex;

    const count = counts[i];
    const colorObj = RLE_COLORS[colorIndex];
    currentRLEAnswer.push({ count: count, color: colorObj.name });

    for (let j = 0; j < count; j++) {
      const block = document.createElement('div');
      block.className = 'rle-block';
      block.style.backgroundColor = colorObj.hex;
      block.dataset.segment = i;
      block.innerText = colorObj.initial;
      block.style.color = "rgba(255,255,255,0.9)";
      block.style.fontSize = "16px";
      blocksContainer.appendChild(block);
    }

    const ui = UI_TEXT[currentLang];
    const inputGroup = document.createElement('div');
    inputGroup.className = 'rle-input-group';
    inputGroup.innerHTML = `
            <input type="number" placeholder="#" id="rle-num-${i}">
            <span> x </span>
            <select id="rle-color-${i}">
                <option value="">${ui.colorPls}</option>
                ${RLE_COLORS.map(c => `<option value="${c.name}">${c.name}</option>`).join('')}
            </select>
        `;
    inputsContainer.appendChild(inputGroup);
  }

  const ui = UI_TEXT[currentLang];
  const actionGroup = document.createElement('div');
  actionGroup.className = 'rle-action-group';

  const compressBtn = document.createElement('button');
  compressBtn.className = 'btn btn-primary';
  compressBtn.id = 'rle-compress-btn';
  compressBtn.innerHTML = ui.compressData;
  compressBtn.style.width = '100%';
  compressBtn.onclick = checkRLEPuzzle;
  actionGroup.appendChild(compressBtn);

  const helperRow = document.createElement('div');
  helperRow.className = 'rle-helper-row';
  helperRow.id = 'rle-helper-row';
  helperRow.style.marginTop = '10px';

  const backBtn = document.createElement('button');
  backBtn.className = 'btn btn-outline';
  backBtn.innerHTML = ui.backMenu;
  backBtn.onclick = showRLEStartScreen;

  const answerBtn = document.createElement('button');
  answerBtn.className = 'btn btn-outline';
  answerBtn.id = 'rle-answer-btn';
  answerBtn.innerHTML = ui.showAns;
  answerBtn.onclick = showRLEAnswer;

  helperRow.appendChild(backBtn);
  helperRow.appendChild(answerBtn);
  actionGroup.appendChild(helperRow);
  inputsContainer.appendChild(actionGroup);

  sizePercentage.innerText = `100%`;
  progressBarFill.style.width = `100%`;
  feedbackMsg.innerText = ui.countBlocks;
  feedbackMsg.style.color = "#7f8c8d";
}

function checkRLEPuzzle() {
  const ui = UI_TEXT[currentLang];
  let isCorrect = true;
  for (let i = 0; i < currentRLEAnswer.length; i++) {
    const userNum = parseInt(document.getElementById(`rle-num-${i}`).value);
    const userColor = document.getElementById(`rle-color-${i}`).value;
    if (userNum !== currentRLEAnswer[i].count || userColor !== currentRLEAnswer[i].color) {
      isCorrect = false; break;
    }
  }

  if (!isCorrect) {
    feedbackMsg.style.color = "#e74c3c";
    feedbackMsg.innerText = ui.oopsCheck;
    document.getElementById('rle-inputs-container').animate([
      { transform: 'translateX(0)' }, { transform: 'translateX(-10px)' },
      { transform: 'translateX(10px)' }, { transform: 'translateX(0)' }
    ], { duration: 300 });
    return;
  }

  pauseGame();
  playSuccessSound();

  checkAchievements('rle_complete', { time: secondsElapsed, difficulty: rleDifficulty });

  feedbackMsg.style.color = "#2ecc71";
  feedbackMsg.innerText = ui.awesomeRle;

  const blocksContainer = document.getElementById('rle-blocks-container');
  blocksContainer.style.display = 'flex';
  blocksContainer.style.flexWrap = 'wrap';

  for (let i = 0; i < currentRLEAnswer.length; i++) {
    const segmentBlocks = blocksContainer.querySelectorAll(`.rle-block[data-segment="${i}"]`);
    segmentBlocks.forEach((block, index) => {
      if (index > 0) {
        block.style.width = '0px'; block.style.margin = '0px';
        block.style.opacity = '0'; block.style.padding = '0px';
        block.style.overflow = 'hidden';
      } else {
        block.classList.add('merged');
        block.innerText = `${currentRLEAnswer[i].count}x`;
      }
    });
  }

  const compressedBlocksCount = currentRLEAnswer.length;
  const sizeRatio = Math.floor((compressedBlocksCount / totalOriginalBlocks) * 100);

  setTimeout(() => {
    sizePercentage.innerText = `${sizeRatio}%`;
    progressBarFill.style.width = `${sizeRatio}%`;
  }, 500);

  document.querySelectorAll('.rle-input-group input, .rle-input-group select').forEach(el => el.disabled = true);

  const compressBtn = document.getElementById('rle-compress-btn');
  compressBtn.innerText = ui.playAgain;
  compressBtn.onclick = startRLEChallenge;

  const answerBtn = document.getElementById('rle-answer-btn');
  if (answerBtn) answerBtn.style.display = 'none';

  const helperRow = document.getElementById('rle-helper-row');
  if (helperRow) helperRow.querySelector('button').innerHTML = ui.changeDiff;
}

function showRLEAnswer() {
  const ui = UI_TEXT[currentLang];
  pauseGame();
  for (let i = 0; i < currentRLEAnswer.length; i++) {
    document.getElementById(`rle-num-${i}`).value = currentRLEAnswer[i].count;
    document.getElementById(`rle-color-${i}`).value = currentRLEAnswer[i].color;
  }
  feedbackMsg.style.color = "#f39c12";
  feedbackMsg.innerText = ui.ansRevealed;
  document.querySelectorAll('.rle-input-group input, .rle-input-group select').forEach(el => el.disabled = true);

  const compressBtn = document.getElementById('rle-compress-btn');
  compressBtn.innerText = ui.tryAnother;
  compressBtn.style.backgroundColor = "#f39c12";
  compressBtn.onclick = () => { compressBtn.style.backgroundColor = ""; startRLEChallenge(); };

  const answerBtn = document.getElementById('rle-answer-btn');
  if (answerBtn) answerBtn.style.display = 'none';
}

function playSuccessSound() {
  const AudioContext = window.AudioContext || window.webkitAudioContext;
  if (!AudioContext) return;
  const ctx = new AudioContext();
  const osc = ctx.createOscillator();
  const gainNode = ctx.createGain();
  osc.type = 'sine';
  osc.frequency.setValueAtTime(880, ctx.currentTime);
  osc.frequency.exponentialRampToValueAtTime(1760, ctx.currentTime + 0.1);
  gainNode.gain.setValueAtTime(0, ctx.currentTime);
  gainNode.gain.linearRampToValueAtTime(0.5, ctx.currentTime + 0.05);
  gainNode.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + 0.5);
  osc.connect(gainNode); gainNode.connect(ctx.destination);
  osc.start(); osc.stop(ctx.currentTime + 0.5);
}

// ==========================================
// 7. Timer & Start Logic
// ==========================================
function formatTime(totalSeconds) {
  const m = Math.floor(totalSeconds / 60).toString().padStart(2, '0');
  const s = (totalSeconds % 60).toString().padStart(2, '0');
  return `${m}:${s}`;
}

function startGame() {
  if (!isPlaying) {
    isPlaying = true;
    gameTimer = setInterval(() => {
      secondsElapsed++;
      timeDisplay.innerText = formatTime(secondsElapsed);

      if (currentMode === 'rle') {
        let currentScore = parseInt(scoreDisplay.innerText);
        if (currentScore > 0 && secondsElapsed % 2 === 0) {
          scoreDisplay.innerText = currentScore - 10;
        }
      }
    }, 1000);
  }
}

function pauseGame() {
  isPlaying = false;
  clearInterval(gameTimer);
}

// ==========================================
// 8. Achievement System
// ==========================================
let userStats = {
  rleBestTime: Infinity,
  dctWins: 0,
  unlocked: {
    compressionBoss: false,
    rleMaster: false,
    rleHard: false,
    dctMaster: false
  }
};

function loadStats() {
  const saved = localStorage.getItem('compression_game_stats_v2');
  if (saved) {
    userStats = JSON.parse(saved);
  }
  updateAchievementUI();
}

function saveStats() {
  localStorage.setItem('compression_game_stats_v2', JSON.stringify(userStats));
  updateAchievementUI();
}

function updateAchievementUI() {
  const compBadge = document.getElementById('ach-compression-boss');
  const rleBadge = document.getElementById('ach-rle-master');
  const rleHardBadge = document.getElementById('ach-rle-hard');
  const dctBadge = document.getElementById('ach-dct-master');

  if (compBadge && userStats.unlocked.compressionBoss) compBadge.classList.add('unlocked');
  if (rleBadge && userStats.unlocked.rleMaster) rleBadge.classList.add('unlocked');
  if (rleHardBadge && userStats.unlocked.rleHard) rleHardBadge.classList.add('unlocked');

  if (dctBadge) {
    if (userStats.unlocked.dctMaster) {
      dctBadge.classList.add('unlocked');
      const dctText = document.getElementById('dct-progress-text');
      if(dctText) dctText.innerText = currentLang === 'en' ? "Completed!" : "已完成！";
    } else {
      const dctText = document.getElementById('dct-progress-text');
      if(dctText) dctText.innerText = currentLang === 'en'
          ? `Solve 5 DCT Puzzles (${userStats.dctWins}/5)`
          : `完成 5 次 DCT 解谜 (${userStats.dctWins}/5)`;
    }
  }
}

function checkAchievements(type, value) {
  let newlyUnlocked = false;

  if (type === 'compression_boss') {
    if (!userStats.unlocked.compressionBoss) {
      userStats.unlocked.compressionBoss = true;
      newlyUnlocked = true;
    }
  }

  if (type === 'rle_complete') {
    if (value.time < 30 && !userStats.unlocked.rleMaster) {
      userStats.unlocked.rleMaster = true;
      newlyUnlocked = true;
    }
    if (value.difficulty === 'Hard' && !userStats.unlocked.rleHard) {
      userStats.unlocked.rleHard = true;
      newlyUnlocked = true;
    }
    if (value.time < userStats.rleBestTime) userStats.rleBestTime = value.time;
  }

  if (type === 'dct_complete') {
    userStats.dctWins += 1;
    if (userStats.dctWins >= 5 && !userStats.unlocked.dctMaster) {
      userStats.unlocked.dctMaster = true;
      newlyUnlocked = true;
    }
  }

  if (newlyUnlocked) {
    setTimeout(() => {
      alert(currentLang === 'en' ? "🎉 New Achievement Unlocked!" : "🎉 解锁新成就！");
    }, 300);
  }
  saveStats();
}

// ==========================================
// 9. Top Tools & Localization Core
// ==========================================
function switchLang() {
  currentLang = currentLang === 'en' ? 'zh' : 'en';
  localStorage.setItem("appLang", currentLang);

  applyLang();
  switchMode(currentMode);
  const proFileName = document.getElementById('pro-file-name');
  const uploader = document.getElementById('imageLoader');
  if(proFileName && (!uploader || !uploader.files[0])) {
    proFileName.innerText = i18nDict[currentLang]['upload-no-file'];
  }

  updateAchievementUI();
}

function applyLang() {
  document.querySelectorAll('[data-i18n]').forEach(el => {
    const key = el.getAttribute('data-i18n');
    if (i18nDict[currentLang][key]) {
      el.innerHTML = i18nDict[currentLang][key];
    }
  });
  const langBtn = document.getElementById('langBtn');
  if(langBtn) langBtn.innerText = i18nDict[currentLang]["btn-lang"];
}

let fontSize = Number(localStorage.getItem("fontSize")) || 16;
function changeFont(type){
  if(type === -1) fontSize = Math.max(14, fontSize - 2);
  if(type === 0) fontSize = 16;
  if(type === 1) fontSize = Math.min(24, fontSize + 2);
  document.documentElement.style.fontSize = fontSize + "px";
  localStorage.setItem("fontSize", fontSize);
}

function toggleDarkMode(){
  document.body.classList.toggle("dark");
  localStorage.setItem("darkMode", document.body.classList.contains("dark"));
}

function switchVersion(){
  window.location.href = "games_kids.html";
}

document.addEventListener('DOMContentLoaded', () => {
  changeFont(0);
  applyLang();
  if(localStorage.getItem("darkMode") === "true") {
    document.body.classList.add("dark");
  }

  loadStats();
  switchMode('compression');
});
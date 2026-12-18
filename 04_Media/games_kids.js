/**
 * MAGICAL COMPRESSION ENGINE
 * Logic for the kids' interactive image compressor
 */

// --- DOM Elements & Global State ---
const imageLoader = document.getElementById('imageLoader');
const canvas = document.getElementById('gameCanvas');
const ctx = canvas.getContext('2d', { willReadFrequently: true });
const uploadUI = document.getElementById('upload-ui');
const slider = document.getElementById('magicSlider');

const faceEmoji = document.getElementById('face-emoji');
const sizeText = document.getElementById('size-text');
const mascot = document.getElementById('mascot');

let originalImage = null;
let particles = [];
let lastQuality = 100;
let animationId = null;

// --- Web Audio API Sound Engine ---
let audioCtx;
let currentOsc;

/**
 * Plays a dynamic sound effect based on the slider position
 * @param {number} percentage - The quality value from the slider
 */
function playSlideSound(percentage) {
    if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    if (audioCtx.state === 'suspended') audioCtx.resume();

    if (currentOsc) {
        currentOsc.stop();
        currentOsc.disconnect();
    }

    currentOsc = audioCtx.createOscillator();
    const gainNode = audioCtx.createGain();

    // Map slider value to frequency: higher quality = lower pitch
    const freq = 800 - (percentage * 5);
    currentOsc.type = 'sine';
    currentOsc.frequency.setValueAtTime(freq, audioCtx.currentTime);

    gainNode.gain.setValueAtTime(0.1, audioCtx.currentTime);
    gainNode.gain.exponentialRampToValueAtTime(0.01, audioCtx.currentTime + 0.1);

    currentOsc.connect(gainNode);
    gainNode.connect(audioCtx.destination);

    currentOsc.start();
    currentOsc.stop(audioCtx.currentTime + 0.1);
}

// --- Image Upload Handling ---
imageLoader.addEventListener('change', function(e) {
    const reader = new FileReader();
    reader.onload = function(event) {
        const img = new Image();
        img.onload = function() {
            originalImage = img;
            uploadUI.style.display = 'none';
            canvas.style.display = 'block';

            // Calculate responsive canvas dimensions
            const maxWidth = canvas.parentElement.clientWidth - 20;
            const maxHeight = canvas.parentElement.clientHeight - 20;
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

            // Initialize view
            drawCompressedImage(100);
            updateUI(100);
        }
        img.src = event.target.result;
    }
    if(e.target.files[0]){
        reader.readAsDataURL(e.target.files[0]);
    }
});

// --- Particle System (Falling Pixels) ---

/**
 * Creates visual "bits" that fall when quality is lost
 * @param {number} amount - Number of particles to generate
 */
function spawnDataParticles(amount) {
    const colors = ['#ff4757', '#1e90ff', '#2ed573', '#f1c40f', '#9b59b6'];
    for(let i = 0; i < amount; i++) {
        particles.push({
            x: Math.random() * canvas.width,
            y: Math.random() * canvas.height * 0.5, // Spawn in upper half
            size: Math.random() * 15 + 10,
            color: colors[Math.random() * colors.length | 0],
            vx: (Math.random() - 0.5) * 4,
            vy: Math.random() * 5 + 3,              // Gravity effect
            life: 1.0                               // Opacity/Life cycle
        });
    }
    if (!animationId) animateParticles();
}

/**
 * Main animation loop for the particle system
 */
function animateParticles() {
    drawCompressedImage(slider.value);

    let activeParticles = false;
    for (let i = particles.length - 1; i >= 0; i--) {
        let p = particles[i];
        p.x += p.vx;
        p.y += p.vy;
        p.life -= 0.02; // Fade out

        ctx.fillStyle = p.color;
        ctx.globalAlpha = Math.max(0, p.life);
        ctx.fillRect(p.x, p.y, p.size, p.size);

        if (p.life > 0) activeParticles = true;
        else particles.splice(i, 1);
    }

    ctx.globalAlpha = 1.0;

    if (activeParticles) {
        animationId = requestAnimationFrame(animateParticles);
    } else {
        animationId = null;
    }
}

// --- Interaction & UI Updates ---

slider.addEventListener('input', function() {
    const value = parseInt(this.value);

    playSlideSound(value);
    updateUI(value);

    if (originalImage) {
        // Trigger particles only when quality is decreasing
        if (value < lastQuality) {
            spawnDataParticles((lastQuality - value) * 2);
        }
        lastQuality = value;

        // Refresh canvas if animation loop isn't already running
        if (!animationId) {
            drawCompressedImage(value);
        }

        // Apply a slight physical "shrink" effect to the canvas
        const scale = 0.85 + (value / 100) * 0.15;
        canvas.style.transform = `scale(${scale})`;
        canvas.style.transition = 'transform 0.1s ease-out';
    }
});

/**
 * Updates emojis, mascots, and colors based on quality level
 */
function updateUI(value) {
    sizeText.innerText = value + "%";
    mascot.classList.remove('mascot-float', 'mascot-bounce', 'mascot-shake', 'mascot-crushed');

    if (value > 80) {
        faceEmoji.innerText = "🤩";
        mascot.innerText = "🐘";
        mascot.classList.add('mascot-crushed');
        sizeText.style.background = "#f39c12"; // Updated to Orange
    } else if (value > 50) {
        faceEmoji.innerText = "😊";
        mascot.innerText = "🧳";
        mascot.classList.add('mascot-shake');
        sizeText.style.background = "#f1c40f"; // Amber/Yellow
    } else if (value > 20) {
        faceEmoji.innerText = "😵‍💫";
        mascot.innerText = "🎒";
        mascot.classList.add('mascot-bounce');
        sizeText.style.background = "#3498db"; // Updated to Blue
    } else {
        faceEmoji.innerText = "😭";
        mascot.innerText = "🎈";
        mascot.classList.add('mascot-float');
        sizeText.style.background = "#9b59b6"; // Purple
    }
}

/**
 * Core Logic: Draws the pixelated/blurry effect using canvas downscaling
 */
function drawCompressedImage(qualityValue) {
    let scaleFactor = qualityValue / 100;
    if(scaleFactor < 0.02) scaleFactor = 0.02; // Minimum floor to prevent total disappearance

    const w = canvas.width;
    const h = canvas.height;
    const scaledW = w * scaleFactor;
    const scaledH = h * scaleFactor;

    // Disable smoothing to create the "pixel block" look
    ctx.imageSmoothingEnabled = false;

    // Step 1: Draw the image small
    ctx.drawImage(originalImage, 0, 0, scaledW, scaledH);
    // Step 2: Stretch the small image back to full size
    ctx.drawImage(canvas, 0, 0, scaledW, scaledH, 0, 0, w, h);
}

// --- Kids Mode: i18n & Utility Tools ---

const i18nKids = {
    en: {
        "logo": "🎈 Let's Discover!",
        "back": "⬅️ professional ver.",
        "title": "✨ Magical Compression",
        "subtitle": "Slide the block️",
        "how-looks": "How it looks 👁️",
        "weight": "File Weight ⚖️",
        "upload-title": "📸 upload a pic!",
        "btn-choose": "📂 Choose File",
        "no-file": "No file chosen",
        "safe-title": "🛡️ Super Safe & Secret!",
        "safe-desc": "Your picture never leaves your computer. No one else can see it! 🤫",
        "slider-tiny": "📦 Tiny Size (Blurry)",
        "slider-best": "🌟 Best Quality (Heavy)",
        "lang-btn": "中文"
    },
    zh: {
        "logo": "🎈 一起探索吧！",
        "back": "⬅️ 返回专业版",
        "title": "✨ 魔法压缩机",
        "subtitle": "拖动下面的滑块看看会发生什么",
        "how-looks": "看起来怎样 👁️",
        "weight": "文件有多重 ⚖️",
        "upload-title": "📸 上传一张照片吧！",
        "btn-choose": "📂 选择文件",
        "no-file": "还没有选择文件哦",
        "safe-title": "🛡️ 超级安全保密！",
        "safe-desc": "你的照片永远不会离开这台电脑，别人谁也看不到！🤫",
        "slider-tiny": "📦 超小体积 (模糊)",
        "slider-best": "🌟 最佳画质 (很重)",
        "lang-btn": "English"
    }
};

let currentLang = localStorage.getItem("appLang") || "en";

function switchLang() {
    currentLang = currentLang === 'en' ? 'zh' : 'en';
    localStorage.setItem("appLang", currentLang);
    applyLang();

    // Update the "no file" placeholder if no image is uploaded yet
    const fileNameDisplay = document.getElementById('file-name-display');
    const uploader = document.getElementById('imageLoader');
    if(fileNameDisplay && (!uploader || !uploader.files[0])) {
        fileNameDisplay.innerText = i18nKids[currentLang]['no-file'];
    }
}

function applyLang() {
    document.querySelectorAll('[data-i18n]').forEach(el => {
        const key = el.getAttribute('data-i18n');
        if (i18nKids[currentLang][key]) {
            el.innerHTML = i18nKids[currentLang][key];
        }
    });
    const langBtn = document.getElementById('langBtn');
    if(langBtn) langBtn.innerText = i18nKids[currentLang]["lang-btn"];
}

// --- Accessibility & Theme ---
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

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    changeFont(0);
    applyLang();
    if(localStorage.getItem("darkMode") === "true") {
        document.body.classList.add("dark");
    }
});
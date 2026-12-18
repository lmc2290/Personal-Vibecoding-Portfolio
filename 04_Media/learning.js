document.addEventListener('DOMContentLoaded', () => {
    console.log("Learning Subsystem - UI, Gamification & Accessibility Initialized.");

    /* =========================================
       1. Audio Feedback System
       ========================================= */
    const soundCorrect = new Audio('https://assets.mixkit.co/active_storage/sfx/2003/2003-preview.mp3');
    const soundWrong = new Audio('https://assets.mixkit.co/active_storage/sfx/2954/2954-preview.mp3');
    const soundMagic = new Audio('https://assets.mixkit.co/active_storage/sfx/2568/2568-preview.mp3');

    soundCorrect.volume = 0.5;
    soundWrong.volume = 0.5;
    soundMagic.volume = 0.6;

    // Helper to safely play audio bypassing browser autoplay restrictions
    const safePlay = (audioElement) => {
        audioElement.currentTime = 0;
        let playPromise = audioElement.play();
        if (playPromise !== undefined) {
            playPromise.catch(err => console.warn("Audio playback blocked:", err));
        }
    };

    /* =========================================
       2. Dynamic Scroll Progress Bar
       ========================================= */
    const progressBar = document.getElementById('scroll-progress-bar');
    if (progressBar) {
        window.addEventListener('scroll', () => {
            const scrollTop = document.documentElement.scrollTop || document.body.scrollTop;
            const scrollHeight = document.documentElement.scrollHeight - document.documentElement.clientHeight;
            const scrollPercentage = (scrollTop / scrollHeight) * 100;
            progressBar.style.width = scrollPercentage + '%';
        });
    }

    /* =========================================
       3. Gamification: Confetti Animation
       ========================================= */
    const shootConfetti = () => {
        const colors = ['#ff6b6b', '#feca57', '#48dbfb', '#1dd1a1', '#ff9ff3'];

        // Generate 50 randomized confetti particles
        for (let i = 0; i < 50; i++) {
            const confetti = document.createElement('div');
            confetti.classList.add('confetti-piece');
            document.body.appendChild(confetti);

            confetti.style.left = Math.random() * 100 + 'vw';
            confetti.style.backgroundColor = colors[Math.floor(Math.random() * colors.length)];
            confetti.style.animationDuration = (Math.random() * 2 + 2) + 's';
            confetti.style.animationDelay = Math.random() * 0.5 + 's';

            // Clean up DOM after animation finishes
            setTimeout(() => { confetti.remove(); }, 4500);
        }
    };

    /* =========================================
       4. Bilingual Quiz Validation
       ========================================= */
    const checkBtn = document.getElementById('check-answer-btn');
    const feedback = document.getElementById('quiz-feedback');

    if (checkBtn) {
        checkBtn.addEventListener('click', () => {
            const selected = document.querySelector('input[name="quiz1"]:checked');
            const isKids = document.body.classList.contains('kids-theme');
            const isZh = document.body.classList.contains('lang-zh'); // Check language state

            // Handle empty selection
            if (!selected) {
                feedback.style.color = "orange";
                if (isZh) {
                    feedback.innerText = isKids ? "请先选一个答案哦！🤔" : "请先选择一个选项。";
                } else {
                    feedback.innerText = isKids ? "Pick an answer first! 🤔" : "Please select an option.";
                }
                return;
            }

            // Handle correct answer
            if (selected.value === "efficiency") {
                feedback.style.color = "#27ae60";

                if (isZh) {
                    feedback.innerHTML = isKids
                        ? "🎉 答对啦！你获得了 <strong>压缩魔法师徽章！ 🏅</strong>"
                        : "回答正确！你现在是 <strong>压缩大师 🏅</strong>。";
                } else {
                    feedback.innerHTML = isKids
                        ? "🎉 Correct! You earned the <strong>Compression Wizard Badge! 🏅</strong>"
                        : "Correct! You are now a <strong>Compression Master. 🏅</strong>";
                }

                safePlay(soundCorrect);
                shootConfetti(); // Trigger reward animation

            } else {
                // Handle incorrect answer
                feedback.style.color = "#e74c3c";
                if (isZh) {
                    feedback.innerText = isKids ? "哎呀！再猜一次！🥺" : "回答错误。请重试。";
                } else {
                    feedback.innerText = isKids ? "Oops! Try again! 🥺" : "Incorrect. Try again.";
                }
                safePlay(soundWrong);
            }
        });
    }

    /* =========================================
       5. Interactive Image Compression Slider
       ========================================= */
    const slider = document.getElementById('compression-slider');
    const highResImage = document.getElementById('slider-high-res');

    if (slider && highResImage) {
        slider.addEventListener('input', (event) => {
            // Adjust the clipping width of the high-res image based on slider value
            highResImage.style.width = event.target.value + '%';
        });
    }

    /* =========================================
       6. Toolbar Controls (Language, Font, Mode, Theme)
       ========================================= */

    // --- Language Toggle (Single Button) ---
    const btnLangToggle = document.getElementById('btn-lang-toggle');
    if (btnLangToggle) {
        btnLangToggle.addEventListener('click', () => {
            const isZh = document.body.classList.contains('lang-zh');
            if (isZh) {
                document.body.classList.remove('lang-zh');
                btnLangToggle.innerText = '中文'; // Switch text to Chinese option
            } else {
                document.body.classList.add('lang-zh');
                btnLangToggle.innerText = 'EN';   // Switch text to English option
            }
        });
    }

    // --- Content Mode Toggle (Pro vs Kids) ---
    const btnModeToggle = document.getElementById('btn-mode-toggle');
    if (btnModeToggle) {
        btnModeToggle.addEventListener('click', () => {
            const isKids = document.body.classList.contains('kids-theme');
            if (isKids) {
                // Revert to Pro Mode
                document.body.classList.remove('kids-theme');
                btnModeToggle.innerText = '👶 Kids Mode';
                btnModeToggle.style.background = 'linear-gradient(135deg, #ffe082, #ffca28)';
                btnModeToggle.style.color = '#1e293b';
            } else {
                // Activate Kids Mode
                document.body.classList.add('kids-theme');
                btnModeToggle.innerText = '🎓 Pro Mode';
                btnModeToggle.style.background = '#6366f1';
                btnModeToggle.style.color = '#ffffff';
                safePlay(soundMagic); // Trigger magical sound effect
            }
        });
    }

    // --- Font Size Controls ---
    const btnFontMinus = document.getElementById('btn-font-minus');
    const btnFontNormal = document.getElementById('btn-font-normal');
    const btnFontPlus = document.getElementById('btn-font-plus');

    const resetFontBtns = () => {
        if(btnFontMinus) btnFontMinus.classList.remove('active');
        if(btnFontNormal) btnFontNormal.classList.remove('active');
        if(btnFontPlus) btnFontPlus.classList.remove('active');
        // Clear global font sizing classes
        document.body.classList.remove('large-text', 'small-text');
    };

    if(btnFontPlus) {
        btnFontPlus.addEventListener('click', () => {
            resetFontBtns();
            document.body.classList.add('large-text');
            btnFontPlus.classList.add('active');
        });
    }
    if(btnFontNormal) {
        btnFontNormal.addEventListener('click', () => {
            resetFontBtns();
            // Default size requires no specific body class
            btnFontNormal.classList.add('active');
        });
    }
    if(btnFontMinus) {
        btnFontMinus.addEventListener('click', () => {
            resetFontBtns();
            document.body.classList.add('small-text');
            btnFontMinus.classList.add('active');
        });
    }

    // --- High Contrast (Dark Mode) Toggle ---
    const btnContrastToggle = document.getElementById('btn-contrast-toggle');
    if(btnContrastToggle) {
        btnContrastToggle.addEventListener('click', () => {
            document.body.classList.toggle('high-contrast');
            btnContrastToggle.classList.toggle('active');
        });
    }
});
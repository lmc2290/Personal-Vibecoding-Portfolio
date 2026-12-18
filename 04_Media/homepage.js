// JavaScript for Home Page - Core Features Implementation

document.addEventListener('DOMContentLoaded', function() {
    // Mobile Menu Toggle
    const mobileMenuBtn = document.getElementById('mobileMenuBtn');
    const navList = document.querySelector('.nav-list');
    
    if (mobileMenuBtn) {
        mobileMenuBtn.addEventListener('click', function() {
            navList.classList.toggle('active');
            mobileMenuBtn.classList.toggle('active');
        });
    }

    // Header Scroll Effect
    const header = document.getElementById('header');
    if (header) {
        window.addEventListener('scroll', function() {
            if (window.scrollY > 50) {
                header.classList.add('scrolled');
            } else {
                header.classList.remove('scrolled');
            }
        });
    }

    // Compression Demo
    const demoBtns = document.querySelectorAll('.demo-btn');
    const optimizedSize = document.getElementById('optimizedSize');
    
    const sizes = {
        100: '2.4 MB',
        80: '1.92 MB',
        60: '1.44 MB',
        40: '0.96 MB'
    };
    
    demoBtns.forEach(btn => {
        btn.addEventListener('click', function() {
            demoBtns.forEach(b => b.classList.remove('active'));
            this.classList.add('active');
            
            const quality = this.getAttribute('data-quality');
            if (optimizedSize) {
                optimizedSize.textContent = sizes[quality];
            }
        });
    });

    // Apply saved language
    applyLang();
    
    // Apply saved font size
    const savedFontSize = localStorage.getItem("fontSize");
    if (savedFontSize) {
        document.documentElement.style.fontSize = savedFontSize + "px";
    }
    
    // Apply saved dark mode
    if (localStorage.getItem("darkMode") === "true") {
        document.body.classList.add('dark');
        const darkBtn = document.getElementById('darkBtn');
        if (darkBtn) {
            darkBtn.textContent = '☀️';
            darkBtn.setAttribute('title', 'Switch to Light Mode');
        }
    }
    
    // Apply saved kids mode
    if (localStorage.getItem("kidsMode") === "true") {
        document.body.classList.add('kids-mode');
        const modeBtn = document.getElementById('modeBtn');
        if (modeBtn) modeBtn.textContent = '👨‍ Normal Mode';
    }
});

// Debounce function
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// ========================================
// Language Package Configuration
// ========================================

const languagePack = {
    en: {
        home: "Home",
        learning: "Learning",
        games: "Games",
        tests: "Tests",
        community: "Community",
        "hero-title": "Learn Digital Media Through Play",
        "hero-subtitle": "Experience lightning-fast image compression, video encoding, and interactive learning. Our platform optimizes bandwidth while preserving visual quality for seamless educational gameplay.",
        "start-learning": "Start Learning",
        "play-games": "Play Games",
        "kids-mode": "👶 Kids Mode",
        "dark-mode": "🌙",
        "font-decrease": "A-",
        "font-increase": "A+",
        "compression-title": "Enjoying the pleasure of image compression and learning knowledge",
        "video-demo": " Video Tutorial",
        "video-title": "Watch & Learn",
        "video-desc": "See our platform in action with this quick tutorial video.",
        "video-play": "Click to Play Tutorial",
        "features-title": "Designed for Every User",
        "features-desc": "To meet diverse user needs, we have added specialized modes including Chinese-English language switching, dark mode, children's mode, and font scaling functionality.",
        "lang-switch-title": "Chinese-English Language Switch",
        "lang-switch-desc": "Switch between Chinese and English instantly to make learning accessible for users worldwide. Our bilingual interface ensures smooth navigation regardless of your preferred language.",
        "dark-mode-title": "Dark Mode",
        "dark-mode-desc": "Reduce eye strain with our carefully designed dark mode. Perfect for nighttime learning sessions, it provides a comfortable viewing experience while maintaining readability.",
        "kids-mode-title": "Kids Mode",
        "kids-mode-desc": "A specially designed interface for young learners with larger fonts, brighter colors, and simplified navigation. Making digital media education fun and accessible for children.",
        "font-scaling-title": "Font Scaling",
        "font-scaling-desc": "Adjust text size to your comfort level. Whether you need larger text for better readability or smaller text to see more content, our font scaling feature adapts to your needs.",
        "about-title": "About Our Project",
        "about-desc": "Empowering Digital Media Education",
        "join-community": "👥 Join Our Community",
        "connect-learners": "Connect with",
        "fellow-learners": "Fellow Learners",
        "community-description": "Share knowledge, discuss digital media concepts, and collaborate with other learners from around the world.",
        "discussion-forums": "Discussion Forums",
        "discuss-topics": "Join discussions on image compression, video encoding, and other digital media topics.",
        collaborate: "Collaborate",
        "work-together": "Work on projects together and share your optimization techniques.",
        achievements: "Achievements",
        "earn-badges": "Earn badges and recognition for your learning accomplishments.",
        announcements: "Announcements",
        "stay-updated": "Stay updated with the latest platform news and events.",
        "recent-topics": "🔥 Recent Topics",
        "popular-discussions": "Popular Discussions",
        "2-hours-ago": "2 hours ago",
        "5-hours-ago": "5 hours ago",
        "1-day-ago": "1 day ago",
        replies: "replies",
        views: "views",
        "ready-participate": "Ready to Participate?",
        "join-community-desc": "Join thousands of learners discussing digital media optimization techniques.",
        "start-discussing": "Start Discussing",
        "learn-more": "Learn More",
        "quick-links": "Quick Links",
        resources: "Resources",
        "help-center": "Help Center",
        documentation: "Documentation",
        faq: "FAQ",
        contact: "Contact Us",
        newsletter: "Newsletter",
        "subscribe-desc": "Subscribe to get updates.",
        "email-placeholder": "Enter your email",
        subscribe: "Subscribe",
        "footer-desc": "A Frontend Web Project",
        copyright: "© 2026 Queen Mary University of London - Developed by Group 14"
    },
    zh: {
        home: "首页",
        learning: "学习",
        games: "游戏",
        tests: "测试",
        community: "社区",
        "hero-title": "通过游戏学习数字媒体",
        "hero-subtitle": "体验闪电般快速的图像压缩、视频编码和交互式学习。我们的平台在优化带宽的同时保持视觉质量，实现无缝的教育游戏体验。",
        "start-learning": "开始学习",
        "play-games": "玩游戏",
        "kids-mode": "👶 儿童模式",
        "dark-mode": "🌙",
        "font-decrease": "A-",
        "font-increase": "A+",
        "compression-title": "享受图像压缩的乐趣，学习知识",
        "video-demo": " 视频教程",
        "video-title": "观看与学习",
        "video-desc": "通过这个快速教程视频了解我们平台的实际操作。",
        "video-play": "点击播放教程",
        "features-title": "为每位用户设计",
        "features-desc": "为满足多样化用户需求，我们添加了特色模式，包括中英文语言切换、深色模式、儿童模式和字体缩放功能。",
        "lang-switch-title": "中英文语言切换",
        "lang-switch-desc": "即时在中文和英文之间切换，让全球用户都能轻松学习。我们的双语界面确保无论您偏好哪种语言，都能顺畅导航。",
        "dark-mode-title": "深色模式",
        "dark-mode-desc": "精心设计的深色模式，有效减少眼睛疲劳。非常适合夜间学习，在保持可读性的同时提供舒适的观看体验。",
        "kids-mode-title": "儿童模式",
        "kids-mode-desc": "专为年轻学习者设计的界面，采用更大字体、更鲜艳的色彩和简化导航。让数字媒体教育对儿童来说既有趣又易于访问。",
        "font-scaling-title": "字体缩放",
        "font-scaling-desc": "根据您的舒适度调整文本大小。无论是需要更大的文本以提高可读性，还是需要更小的文本以查看更多内容，我们的字体缩放功能都能满足您的需求。",
        "about-title": "关于我们的项目",
        "about-desc": "赋能数字媒体教育",
        "join-community": "👥 加入我们的社区",
        "connect-learners": "与",
        "fellow-learners": "学习者连接",
        "community-description": "分享知识，讨论数字媒体概念，并与来自世界各地的其他学习者合作。",
        "discussion-forums": "讨论论坛",
        "discuss-topics": "参与关于图像压缩、视频编码和其他数字媒体主题的讨论。",
        collaborate: "合作",
        "work-together": "共同开展项目并分享您的优化技术。",
        achievements: "成就",
        "earn-badges": "获得徽章并认可您的学习成就。",
        announcements: "公告",
        "stay-updated": "随时了解最新的平台新闻和活动。",
        "recent-topics": "🔥 最新话题",
        "popular-discussions": "热门讨论",
        "2-hours-ago": "2小时前",
        "5-hours-ago": "5小时前",
        "1-day-ago": "1天前",
        replies: "回复",
        views: "浏览",
        "ready-participate": "准备好参与了吗？",
        "join-community-desc": "加入数千名学习者讨论数字媒体优化技术。",
        "start-discussing": "开始讨论",
        "learn-more": "了解更多",
        "quick-links": "快速链接",
        resources: "资源",
        "help-center": "帮助中心",
        documentation: "文档",
        faq: "常见问题",
        contact: "联系我们",
        newsletter: "订阅",
        "subscribe-desc": "订阅获取更新。",
        "email-placeholder": "输入您的邮箱",
        subscribe: "订阅",
        "footer-desc": "一个前端网页项目",
        copyright: "© 2026 伦敦大学玛丽女王学院 - Group 14 开发"
    }
};

// ========================================
// Toolbar Functions
// ========================================

// Get current language from localStorage
function getCurrentLang() {
    return localStorage.getItem('language') || 'en';
}

// Apply language to all elements with data-lang attribute
function applyLanguage(lang) {
    const elements = document.querySelectorAll('[data-lang]');
    elements.forEach(element => {
        const key = element.getAttribute('data-lang');
        if (languagePack[lang] && languagePack[lang][key]) {
            element.textContent = languagePack[lang][key];
        }
    });
    
    // Update language button text
    updateLangBtn(lang);
    
    // Update HTML lang attribute
    document.documentElement.lang = lang;
}

// Language switch function - single button toggle
function switchLang() {
    const currentLang = getCurrentLang();
    const newLang = currentLang === 'zh' ? 'en' : 'zh';
    
    localStorage.setItem('language', newLang);
    applyLanguage(newLang);
}

// Update language button text
function updateLangBtn(lang) {
    const langToggle = document.getElementById('lang-toggle');
    if (langToggle) {
        langToggle.textContent = lang === 'zh' ? '中文' : 'EN';
    }
}

// Apply saved language and set button text
function applyLang() {
    const savedLang = getCurrentLang();
    applyLanguage(savedLang);
}

// Font size adjustment
let fontSize = Number(localStorage.getItem("fontSize")) || 16; 
function changeFont(type){ 
    if(type === -1) fontSize = Math.max(14, fontSize - 2); 
    if(type === 0) fontSize = 16; 
    if(type === 1) fontSize = Math.min(24, fontSize + 2); 
    document.documentElement.style.fontSize = fontSize + "px"; 
    localStorage.setItem("fontSize", fontSize.toString()); 
}

// Kids Mode toggle
function switchVersion() {
    const body = document.body;
    body.classList.toggle('kids-mode');
    const isKidsMode = body.classList.contains('kids-mode');
    localStorage.setItem("kidsMode", isKidsMode.toString());
    
    const modeBtn = document.getElementById('modeBtn');
    if (modeBtn) {
        modeBtn.textContent = isKidsMode ? '👨‍ Normal Mode' : '👶 Kids Mode';
    }
}

// Dark Mode toggle
function toggleDarkMode() {
    const body = document.body;
    body.classList.toggle('dark');
    const isDark = body.classList.contains('dark');
    localStorage.setItem("darkMode", isDark.toString());
    
    // Update dark mode button icon
    const darkBtn = document.getElementById('darkBtn');
    if (darkBtn) {
        darkBtn.textContent = isDark ? '☀️' : '🌙';
        darkBtn.setAttribute('title', isDark ? 'Switch to Light Mode' : 'Switch to Dark Mode');
    }
}

// ========================================
// Feature Carousel Functionality
// ========================================
document.addEventListener('DOMContentLoaded', function() {
    const slides = document.querySelectorAll('.carousel-slide');
    const dots = document.querySelectorAll('.dot');
    const prevBtn = document.getElementById('prev-slide');
    const nextBtn = document.getElementById('next-slide');
    let currentSlide = 1;
    const totalSlides = slides.length;
    
    console.log('Carousel initialized:', slides.length, 'slides found');
    console.log('Dots:', dots.length, 'dots found');
    console.log('Prev button:', prevBtn);
    console.log('Next button:', nextBtn);

    function goToSlide(slideNum) {
        slides.forEach(slide => slide.classList.remove('active'));
        dots.forEach(dot => dot.classList.remove('active'));
        
        currentSlide = slideNum;
        
        const activeSlide = document.querySelector(`.carousel-slide[data-slide="${slideNum}"]`);
        const activeDot = document.querySelector(`.dot[data-dot="${slideNum}"]`);
        
        if (activeSlide) activeSlide.classList.add('active');
        if (activeDot) activeDot.classList.add('active');
    }

    if (prevBtn) {
        prevBtn.addEventListener('click', function() {
            const prev = currentSlide === 1 ? totalSlides : currentSlide - 1;
            goToSlide(prev);
        });
    }

    if (nextBtn) {
        nextBtn.addEventListener('click', function() {
            const next = currentSlide === totalSlides ? 1 : currentSlide + 1;
            goToSlide(next);
        });
    }

    dots.forEach(dot => {
        dot.addEventListener('click', function() {
            const slideNum = parseInt(this.getAttribute('data-dot'));
            goToSlide(slideNum);
        });
    });

    setInterval(function() {
        const next = currentSlide === totalSlides ? 1 : currentSlide + 1;
        goToSlide(next);
    }, 5000);

    // ========================================
    // Video Player Functionality
    // ========================================
    const videoElement = document.getElementById('demo-video');
    const videoTabs = document.querySelectorAll('.video-tab');
    const videoTitle = document.getElementById('video-title');
    const videoDescription = document.getElementById('video-description');
    
    const videoData = {
        learning: {
            src: 'videos/learning.mp4',
            title: 'Learning Module Introduction',
            description: 'Dive into our comprehensive learning modules that cover essential digital media fundamentals, practical image compression techniques, and professional video encoding principles. Perfect for beginners and advanced learners alike!'
        },
        games: {
            src: 'videos/games.mp4',
            title: 'Interactive Games',
            description: 'Experience our revolutionary gamified learning approach! Play fun and engaging educational games that make mastering digital media concepts exciting and enjoyable for all ages.'
        },
        tests: {
            src: 'videos/tests.mp4',
            title: 'Tests & Assessments',
            description: 'Evaluate your progress with our comprehensive assessment tools! Take interactive quizzes, track your learning journey, and see how much you\'ve improved with detailed performance reports.'
        }
    };
    
    videoTabs.forEach(tab => {
        tab.addEventListener('click', function() {
            videoTabs.forEach(t => t.classList.remove('active'));
            this.classList.add('active');
            
            const videoType = this.getAttribute('data-video');
            const data = videoData[videoType];
            
            if (videoElement && data) {
                videoElement.src = data.src;
                videoElement.load();
            }
            
            if (videoTitle && data) {
                videoTitle.textContent = data.title;
            }
            
            if (videoDescription && data) {
                videoDescription.textContent = data.description;
            }
        });
    });

    // ========================================
    // Modal Functionality
    // ========================================
    const modalLinks = document.querySelectorAll('a[href^="#"]');
    const modals = document.querySelectorAll('.modal');
    const closeButtons = document.querySelectorAll('.close');
    
    console.log('Modal links found:', modalLinks.length);
    console.log('Modals found:', modals.length);
    console.log('Close buttons found:', closeButtons.length);
    
    // Open modal when clicking link
    modalLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            const targetId = this.getAttribute('href').substring(1);
            console.log('Link clicked, target:', targetId);
            
            if (targetId === 'help-center' || targetId === 'documentation' || targetId === 'faq' || targetId === 'contact') {
                e.preventDefault();
                const modal = document.getElementById(targetId);
                console.log('Modal element:', modal);
                
                if (modal) {
                    modal.classList.add('show');
                    document.body.style.overflow = 'hidden';
                    console.log('Modal should be visible now');
                } else {
                    console.log('Modal not found:', targetId);
                }
            }
        });
    });
    
    // Close modal when clicking close button
    closeButtons.forEach(btn => {
        btn.addEventListener('click', function() {
            const modal = this.closest('.modal');
            if (modal) {
                modal.classList.remove('show');
                document.body.style.overflow = '';
            }
        });
    });
    
    // Close modal when clicking outside
    modals.forEach(modal => {
        modal.addEventListener('click', function(e) {
            if (e.target === this) {
                this.classList.remove('show');
                document.body.style.overflow = '';
            }
        });
    });
    
    // Add click event to language toggle button
    const langToggle = document.getElementById('lang-toggle');
    if (langToggle) {
        langToggle.addEventListener('click', switchLang);
    }

    // Add click events to font buttons
    const fontMinus = document.getElementById('font-minus');
    const fontReset = document.getElementById('font-reset');
    const fontPlus = document.getElementById('font-plus');
    
    if (fontMinus) {
        fontMinus.addEventListener('click', function() { changeFont(-1); });
    }
    if (fontReset) {
        fontReset.addEventListener('click', function() { changeFont(0); });
    }
    if (fontPlus) {
        fontPlus.addEventListener('click', function() { changeFont(1); });
    }
});

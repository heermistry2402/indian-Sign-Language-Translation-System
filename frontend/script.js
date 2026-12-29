/* AI Sign Language Translator (Indian Sign Language) - browser side.
   Camera -> mirrored JPEG frame -> POST /api/frame -> landmarks + sign + text -> UI. */
(() => {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const FRAME_MS = 100;
  const ONE_HAND_ISL = new Set(["C", "I", "L", "O", "U", "V"]);
  const handTag = (letter) => (ONE_HAND_ISL.has(letter) ? "1H" : "2H");
  const handLabel = (letter) => (ONE_HAND_ISL.has(letter) ? "1-Hand ISL" : "2-Hand ISL");

  const HAND_LINES = [
    [0, 1], [1, 2], [2, 3], [3, 4], [0, 5], [5, 6], [6, 7], [7, 8], [5, 9], [9, 10], [10, 11], [11, 12],
    [9, 13], [13, 14], [14, 15], [15, 16], [13, 17], [17, 18], [18, 19], [19, 20], [0, 17],
  ];

  /* -------------------------------------------------------- theme & i18n */
  const I18N = {
    en: {
      nav_home: "Home",
      nav_translate: "Translate",
      nav_about: "About",
      hero_eyebrow: "भारतीय सांकेतिक भाषा • ISL Fingerspelling",
      hero_title_1: "Spell with your hands.",
      hero_title_2: "Built for Indian Sign Language.",
      hero_lead: "Show one-hand and two-hand Indian Sign Language letters to your camera. Dual-hand tracking converts your signs into live text and speaks them in Indian English.",
      hero_cta: "Start translating",
      hero_how: "How it works",
      pill_signs: "20 Two-Hand + 6 One-Hand Signs",
      pill_track: "42-Point Dual-Hand Tracking",
      pill_voice: "Indian English (en-IN) Voice",
      how_kicker: "ISL Recognition Pipeline",
      how_title: "How it works",
      step1_title: "Camera input",
      step1_desc: "Your webcam streams mirrored frames at ~10 fps with no extra gloves or sensors.",
      step2_title: "Dual-hand landmarks",
      step2_desc: "MediaPipe extracts 21 points per hand (42 points total) for two-hand ISL signs.",
      step3_title: "ISL classifier",
      step3_desc: "A neural network trained on 126 normalized hand features classifies A–Z ISL letters.",
      step4_title: "Text & en-IN speech",
      step4_desc: "Held signs build words, autocorrect cleans typos, and your browser speaks in Indian English.",
      studio_kicker: "ISL Live Studio",
      translate_title: "Translate",
      mode_translate: "Live Translate",
      mode_practice: "ISL Practice",
      translate_sub: "Keep both hands visible for two-hand ISL letters (only C, I, L, O, U, V use one hand).",
      detected_label: "Detected ISL sign",
      row_detected: "Detected signs",
      row_message: "Message",
      row_suggestions: "Suggestions",
      about_kicker: "Indian Sign Language • Architecture",
      about_title: "About the ISL project",
    },
    hi: {
      nav_home: "होम",
      nav_translate: "अनुवाद",
      nav_about: "परिचय",
      hero_eyebrow: "भारतीय सांकेतिक भाषा • ISL स्टूडियो",
      hero_title_1: "हाथों से संकेत करें।",
      hero_title_2: "भारतीय सांकेतिक भाषा के लिए निर्मित।",
      hero_lead: "अपने कैमरे के सामने एक-हाथ या दो-हाथ के ISL अक्षर दिखाएं। डुअल-हैंड ट्रैकिंग उन्हें तुरंत टेक्स्ट और आवाज़ में बदलती है।",
      hero_cta: "अनुवाद शुरू करें",
      hero_how: "यह कैसे काम करता है",
      pill_signs: "20 दो-हाथ + 6 एक-हाथ संकेत",
      pill_track: "42-पॉइंट डुअल-हैंड ट्रैकिंग",
      pill_voice: "भारतीय अंग्रेज़ी (en-IN) आवाज़",
      how_kicker: "ISL पहचान प्रक्रिया",
      how_title: "यह कैसे काम करता है",
      step1_title: "कैमरा इनपुट",
      step1_desc: "बिना किसी ग्लव्स या सेंसर के आपका वेबकैम लाइव फ्रेम भेजता है।",
      step2_title: "दोनों हाथों के बिंदु",
      step2_desc: "MediaPipe प्रत्येक हाथ पर 21 बिंदु (कुल 42 बिंदु) पहचानता है।",
      step3_title: "ISL क्लासिफ़ायर",
      step3_desc: "126 हैंड-फ़ीचर्स पर प्रशिक्षित न्यूरल नेटवर्क A–Z ISL अक्षर पहचानता है।",
      step4_title: "टेक्स्ट और आवाज़",
      step4_desc: "संकेत शब्दों में बदलते हैं, स्पेलिंग सुधरती है, और ब्राउज़र बोलकर सुनाता है।",
      studio_kicker: "ISL लाइव स्टूडियो",
      translate_title: "अनुवाद स्टूडियो",
      mode_translate: "लाइव अनुवाद",
      mode_practice: "ISL अभ्यास",
      translate_sub: "दो-हाथ वाले ISL अक्षरों के लिए दोनों हाथ कैमरे में दिखाएं (केवल C, I, L, O, U, V एक हाथ से हैं)।",
      detected_label: "पहचाना गया ISL संकेत",
      row_detected: "पहचाने गए अक्षर",
      row_message: "संदेश",
      row_suggestions: "सुझाव",
      about_kicker: "भारतीय सांकेतिक भाषा • तकनीक",
      about_title: "ISL प्रोजेक्ट के बारे में",
    },
  };

  let currentLang = localStorage.getItem("isl_lang") === "hi" ? "hi" : "en";
  let currentTheme = localStorage.getItem("isl_theme") === "light" ? "light" : "dark";

  let themeTimer = 0;
  function applyTheme(theme, animate = false) {
    if (animate && !reduceMotion) {
      document.documentElement.classList.add("theme-animating");
      clearTimeout(themeTimer);
      themeTimer = setTimeout(() => {
        document.documentElement.classList.remove("theme-animating");
      }, 480);
    }
    currentTheme = theme;
    localStorage.setItem("isl_theme", theme);
    if (theme === "light") document.documentElement.dataset.theme = "light";
    else delete document.documentElement.dataset.theme;
    const btn = $("#themeToggle");
    if (btn) {
      btn.textContent = theme === "light" ? "Dark" : "Light";
      btn.classList.toggle("is-active", theme === "light");
    }
  }

  function applyLang(lang) {
    currentLang = lang;
    localStorage.setItem("isl_lang", lang);
    const dict = I18N[lang] || I18N.en;
    $$("[data-i18n]").forEach((el) => {
      const k = el.dataset.i18n;
      if (dict[k]) el.textContent = dict[k];
    });
    const btn = $("#langToggle");
    if (btn) {
      btn.textContent = lang === "hi" ? "हिं / EN" : "EN / हिं";
      btn.classList.toggle("is-active", lang === "hi");
    }
  }

  /* ------------------------------------------------------------------ audio */
  let audioCtx = null;
  let soundEnabled = true;

  function playTone(freq, duration = 0.08, delay = 0, type = "sine", gainVal = 0.07) {
    if (!soundEnabled) return;
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return;
    try {
      if (!audioCtx) audioCtx = new Ctx();
      if (audioCtx.state === "suspended") audioCtx.resume();
      const t0 = audioCtx.currentTime + delay;
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.type = type;
      osc.frequency.setValueAtTime(freq, t0);
      gain.gain.setValueAtTime(0.001, t0);
      gain.gain.exponentialRampToValueAtTime(gainVal, t0 + 0.015);
      gain.gain.exponentialRampToValueAtTime(0.0001, t0 + duration);
      osc.connect(gain);
      gain.connect(audioCtx.destination);
      osc.start(t0);
      osc.stop(t0 + duration + 0.02);
    } catch (err) {
      /* ignore audio autoplay blocks */
    }
  }

  function playLockChime() {
    playTone(587.33, 0.09, 0);
    playTone(880, 0.12, 0.06);
  }

  function playWinChime() {
    playTone(523.25, 0.11, 0);
    playTone(659.25, 0.11, 0.09);
    playTone(783.99, 0.14, 0.18);
    playTone(1046.5, 0.22, 0.27);
  }

  /* ------------------------------------------------------------------ toast */
  let toastTimer = 0;
  function toast(message, tone = "info") {
    const el = $("#toast");
    el.textContent = message;
    el.dataset.tone = tone;
    el.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("show"), 4200);
  }

  /* ---------------------------------------------------------------- routing */
  const VIEWS = ["home", "translate", "about"];
  const TITLES = {
    home: "ISL Translator — Indian Sign Language Studio",
    translate: "Translate | ISL Translator",
    about: "About | ISL Translator",
  };
  let currentView = null;
  let aboutLoaded = false;

  function route(first = false) {
    const hash = location.hash.replace("#", "") || "home";
    const target = VIEWS.includes(hash) ? hash : "home";
    const changed = target !== currentView;

    if (changed) {
      if (currentView === "translate") stopCamera();
      VIEWS.forEach((v) => { $(`#view-${v}`).hidden = v !== target; });
      $$("[data-nav]").forEach((a) => {
        if (a.dataset.nav === target) a.setAttribute("aria-current", "page");
        else a.removeAttribute("aria-current");
      });
      document.title = TITLES[target];
      currentView = target;
      if (!first) {
        window.scrollTo(0, 0);
        const heading = $(`#view-${target} h1`);
        heading.tabIndex = -1;
        heading.focus({ preventScroll: true });
      }
      if (target === "home") playSpell();
      if (target === "translate") loadState();
      if (target === "about" && !aboutLoaded) loadAbout();
    }
    if (hash === "how") requestAnimationFrame(() => $("#how").scrollIntoView());
  }

  /* ------------------------------------------------- home: ISL word preview */
  let spellTimers = [];
  let previewWord = "NAMASTE";

  function buildSpellTiles(word) {
    previewWord = word;
    const row = $("#spellRow");
    if (!row) return;
    const chars = [...word];
    row.style.setProperty("--cols", String(chars.length));
    row.textContent = "";
    chars.forEach((ch, idx) => {
      const hand = handTag(ch);
      const col = document.createElement("div");
      col.className = "spell-col";
      col.dataset.hand = hand;

      const tile = document.createElement("div");
      tile.className = "tile";

      const tag = document.createElement("span");
      tag.className = "hand-tag";
      tag.textContent = hand;

      const img = document.createElement("img");
      img.src = `/assets/letters/${ch}.jpg`;
      img.alt = "";
      if (idx === 0) img.loading = "eager";

      const label = document.createElement("span");
      label.className = "spell-letter";
      label.textContent = ch;

      tile.append(tag, img);
      col.append(tile, label);
      row.appendChild(col);
    });

    const spell = $("#spell");
    if (spell) {
      spell.setAttribute("aria-label", `The word ${word} spelled in Indian Sign Language, one letter at a time`);
    }
  }

  function playSpell(word = previewWord) {
    spellTimers.forEach(clearTimeout);
    spellTimers = [];
    if (word !== previewWord || !$("#spellRow")?.children.length) buildSpellTiles(word);

    const cols = $$("#spell .spell-col");
    const wordEl = $("#previewWord");
    const chars = [...word];

    if (reduceMotion) {
      cols.forEach((c) => c.classList.remove("pending", "active"));
      if (wordEl) wordEl.textContent = word;
      return;
    }

    cols.forEach((c) => c.classList.remove("active"));
    cols.forEach((c) => c.classList.add("pending"));
    if (wordEl) wordEl.textContent = "";

    cols.forEach((c, i) => {
      spellTimers.push(setTimeout(() => {
        cols.forEach((col) => col.classList.remove("active"));
        c.classList.remove("pending");
        c.classList.add("active");
        if (wordEl) wordEl.textContent = chars.slice(0, i + 1).join("");
      }, 360 + i * 420));
    });
    spellTimers.push(setTimeout(() => {
      cols.forEach((col) => col.classList.remove("active"));
    }, 360 + cols.length * 420 + 650));
  }

  /* ---------------------------------------------------------------- camera */
  const view = $("#view");
  const vctx = view.getContext("2d");
  const video = document.createElement("video");
  video.muted = true;
  video.playsInline = true;
  const cap = document.createElement("canvas");
  const cctx = cap.getContext("2d");

  const cam = { stream: null, running: false, starting: false, hands: [], handsAt: 0, raf: 0 };
  let showLandmarks = true;

  function setStatus(text, tone = "idle") {
    $("#statusText").textContent = text;
    $("#status").dataset.tone = tone;
  }

  function setCameraUI(on) {
    $("#camera").dataset.on = on ? "true" : "false";
    const btn = $("#cameraBtn");
    btn.textContent = on ? "Stop camera" : "Start camera";
    btn.dataset.running = on ? "true" : "false";
  }

  function cameraProblem(message) {
    $("#cameraMsg").textContent = message;
    toast(message, "error");
  }

  async function startCamera() {
    if (cam.running || cam.starting) return;
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      cameraProblem("This browser cannot open the camera on this address. Open http://127.0.0.1:5000 in Chrome, Edge or Firefox.");
      return;
    }
    cam.starting = true;
    $("#cameraMsg").textContent = "Starting the camera…";
    try {
      cam.stream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: "user" },
        audio: false,
      });
      video.srcObject = cam.stream;
      await video.play();
      if (!video.videoWidth) await new Promise((r) => video.addEventListener("loadedmetadata", r, { once: true }));
    } catch (err) {
      cam.starting = false;
      releaseStream();
      const messages = {
        NotAllowedError: "Camera access is blocked. Allow the camera in the address bar, then press Start camera.",
        NotFoundError: "No camera was found. Connect one, then press Start camera.",
        NotReadableError: "Another app is using the camera. Close it, then press Start camera.",
      };
      cameraProblem(messages[err.name] || "The camera could not be started. Check it is connected, then try again.");
      return;
    }

    const w = video.videoWidth, h = video.videoHeight;
    view.width = w;
    view.height = h;
    const scale = Math.min(1, 640 / w);
    cap.width = Math.round(w * scale);
    cap.height = Math.round(h * scale);
    $("#camera").style.aspectRatio = `${w} / ${h}`;

    cam.starting = false;
    cam.running = true;
    cam.hands = [];
    clearQuickSelection();
    setCameraUI(true);
    setStatus("Show your hand(s) to the camera", "idle");
    renderMessage();
    draw();
    pump();
  }

  function releaseStream() {
    if (cam.stream) cam.stream.getTracks().forEach((t) => t.stop());
    cam.stream = null;
    video.srcObject = null;
  }

  function stopCamera() {
    if (!cam.running && !cam.stream) return;
    cam.running = false;
    cancelAnimationFrame(cam.raf);
    releaseStream();
    cam.hands = [];
    lastLiveSign = null;
    addedFlashUntil = 0;
    addedFlashSign = null;
    vctx.clearRect(0, 0, view.width, view.height);
    $("#camera").style.removeProperty("aspect-ratio");
    $("#cameraMsg").textContent = "The camera is off. Press Start camera above and allow camera access to begin ISL detection.";
    $("#holdFill").style.width = "0";
    setCameraUI(false);
    renderTop3([]);
    showSign(null, 0, false);
    renderMessage();
  }

  function toggleCamera() {
    if (cam.running) stopCamera();
    else startCamera();
  }

  function takeSnapshot() {
    if (!cam.running) {
      toast("Start the camera first to capture a snapshot.");
      return;
    }
    const url = view.toDataURL("image/png");
    const a = document.createElement("a");
    a.href = url;
    a.download = `isl-${shownSign || "studio"}.png`;
    a.click();
    toast("Snapshot downloaded.");
  }

  /* Draw the mirrored video and the dual-hand ISL landmarks on the visible canvas. */
  const HAND_PALETTE = [
    { line: "rgba(255, 153, 51, .92)", dot: "#ff9933" },
    { line: "rgba(52, 211, 153, .92)", dot: "#10b981" },
  ];

  function draw() {
    if (!cam.running) return;
    const w = view.width, h = view.height;
    vctx.save();
    vctx.translate(w, 0);
    vctx.scale(-1, 1);
    vctx.drawImage(video, 0, 0, w, h);
    vctx.restore();

    if (showLandmarks && performance.now() - cam.handsAt < 600) {
      const line = Math.max(2, w / 210);
      vctx.lineCap = "round";
      cam.hands.forEach((hand, idx) => {
        const pal = HAND_PALETTE[idx % HAND_PALETTE.length];
        vctx.strokeStyle = pal.line;
        vctx.lineWidth = line;
        vctx.beginPath();
        for (const [a, b] of HAND_LINES) {
          vctx.moveTo(hand[a][0] * w, hand[a][1] * h);
          vctx.lineTo(hand[b][0] * w, hand[b][1] * h);
        }
        vctx.stroke();
        vctx.fillStyle = pal.dot;
        vctx.strokeStyle = "#f8fafc";
        vctx.lineWidth = Math.max(1.5, line * 0.6);
        for (const [x, y] of hand) {
          vctx.beginPath();
          vctx.arc(x * w, y * h, line * 1.7, 0, Math.PI * 2);
          vctx.fill();
          vctx.stroke();
        }
      });
    }
    cam.raf = requestAnimationFrame(draw);
  }

  /* One clean, mirrored frame as a JPEG (the model was trained on mirrored frames). */
  function grabFrame() {
    cctx.save();
    cctx.translate(cap.width, 0);
    cctx.scale(-1, 1);
    cctx.drawImage(video, 0, 0, cap.width, cap.height);
    cctx.restore();
    return new Promise((resolve, reject) => {
      cap.toBlob((b) => (b ? resolve(b) : reject(new Error("no frame"))), "image/jpeg", 0.72);
    });
  }

  async function pump() {
    let fails = 0;
    while (cam.running) {
      const t0 = performance.now();
      const epoch = actionEpoch;
      try {
        const blob = await grabFrame();
        const res = await fetch("/api/frame", { method: "POST", headers: { "Content-Type": "image/jpeg" }, body: blob });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        if (!cam.running) break;
        if (fails >= 3) toast("Connected to the server again.");
        fails = 0;
        if (epoch === actionEpoch) onFrame(data);
      } catch (err) {
        if (!cam.running) break;
        fails += 1;
        if (fails === 3) {
          setStatus("Cannot reach the server", "error");
          toast("Cannot reach the server. Check that server.py is still running.", "error");
        }
      }
      await sleep(Math.max(fails ? 800 : 0, FRAME_MS - (performance.now() - t0)));
    }
  }

  /* ------------------------------------------------- top-3 & practice mode */
  function renderTop3(top3) {
    const list = $("#top3List");
    if (!list) return;
    list.textContent = "";
    if (!top3 || !top3.length) {
      list.innerHTML = `<li class="top3-empty">${cam.running ? "Show your hand(s) to view live probabilities." : "Start camera to view live probabilities."}</li>`;
      return;
    }
    top3.forEach((item) => {
      const pct = Math.round((item.confidence || 0) * 100);
      const li = document.createElement("li");
      li.className = "top3-item";
      li.innerHTML = `
        <span class="top3-label">${item.sign}</span>
        <span class="top3-bar"><span class="top3-fill" style="width:${pct}%"></span></span>
        <span class="top3-pct">${pct}%</span>
      `;
      list.appendChild(li);
    });
  }

  let studioMode = "translate";
  let practiceWord = "NAMASTE";
  let practiceModeType = "NAMASTE";
  let practiceIndex = 0;
  let practiceStreak = Number(localStorage.getItem("isl_streak") || 0);
  let lastPracticeHitAt = 0;

  function pickRandomLetter() {
    return String.fromCharCode(65 + Math.floor(Math.random() * 26));
  }

  function setPracticeWord(preset) {
    practiceModeType = preset;
    practiceWord = preset === "RANDOM" ? pickRandomLetter() : preset;
    practiceIndex = 0;
    $$("[data-practice-word]").forEach((b) => b.classList.toggle("is-active", b.dataset.practiceWord === preset));
    renderPractice();
  }

  function renderPractice() {
    const host = $("#practiceLetters");
    if (!host) return;
    host.textContent = "";
    const chars = [...practiceWord];
    chars.forEach((ch, idx) => {
      const span = document.createElement("span");
      span.className = "practice-char";
      if (idx < practiceIndex) span.classList.add("done");
      else if (idx === practiceIndex) span.classList.add("current");
      span.textContent = ch;
      span.title = `${ch} (${handLabel(ch)})`;
      host.appendChild(span);
    });
    const streakEl = $("#practiceStreak");
    if (streakEl) streakEl.textContent = String(practiceStreak);

    const target = chars[practiceIndex];
    const prompt = $("#practicePrompt");
    if (prompt) {
      prompt.textContent = target
        ? `Sign "${target}" (${handLabel(target)}) and hold steady.`
        : `Completed "${practiceWord}"!`;
    }

    if (studioMode === "practice" && target && !shownSign) {
      showSign(target, 1, false, true);
    }
  }

  function setStudioMode(mode) {
    studioMode = mode;
    $$("[data-studio-mode]").forEach((b) => b.classList.toggle("is-active", b.dataset.studioMode === mode));
    const panel = $("#practicePanel");
    if (panel) panel.hidden = mode !== "practice";
    if (mode === "practice") {
      renderPractice();
    } else if (!cam.running && !quickPreviewLetter) {
      showSign(null, 0, false);
    }
  }

  function checkPracticeProgress(d) {
    if (studioMode !== "practice") return;
    const target = practiceWord[practiceIndex];
    if (!target || !d.sign) return;
    const now = performance.now();
    if (now - lastPracticeHitAt < 900) return;
    if (d.sign === target && (d.accepted || (d.progress || 0) >= 0.92)) {
      lastPracticeHitAt = now;
      practiceIndex += 1;
      if (practiceIndex >= practiceWord.length) {
        practiceStreak += 1;
        localStorage.setItem("isl_streak", String(practiceStreak));
        playWinChime();
        toast(`Completed "${practiceWord}"! Streak: ${practiceStreak}`);
        renderPractice();
        setTimeout(() => {
          if (studioMode === "practice") setPracticeWord(practiceModeType);
        }, 1200);
      } else {
        playLockChime();
        renderPractice();
      }
    }
  }

  /* ------------------------------------------------------- rendering state */
  let cur = { text: "", sentence: "", raw: [], suggestions: [], autocorrect: true, hold_time: 1.2 };
  let quickPreviewLetter = null;
  let lastChimeAt = 0;
  let actionEpoch = 0;
  let lastLiveSign = null;
  let lastLiveConf = 0;
  let lastLiveAt = 0;
  let addedFlashUntil = 0;
  let addedFlashSign = null;

  function clearQuickSelection() {
    quickPreviewLetter = null;
    $$(".isl-key.is-selected").forEach((b) => b.classList.remove("is-selected"));
  }

  function onFrame(d) {
    const prevText = cur.text;
    const now = performance.now();
    cam.hands = d.hands || [];
    cam.handsAt = now;

    if (!d.hand) setStatus("Show your hand(s) to the camera", "idle");
    else if (!d.sign) setStatus("Hand tracked, keep ISL sign steady", "ok");
    else setStatus(`Reading ISL ${d.sign}`, "hand");

    if (d.sign) {
      clearQuickSelection();
      lastLiveSign = d.sign;
      lastLiveConf = d.confidence || 0;
      lastLiveAt = now;
    }

    if (d.accepted && now - lastChimeAt > 400) {
      lastChimeAt = now;
      addedFlashUntil = now + 900;
      addedFlashSign = d.sign || lastLiveSign;
      if (studioMode !== "practice") playLockChime();
    }

    const useGrace = !d.sign && cam.running && lastLiveSign && (now - lastLiveAt < 700);
    const displaySign = d.sign || (useGrace ? lastLiveSign : null);
    const displayConf = d.sign ? d.confidence : (useGrace ? lastLiveConf : 0);

    renderTop3(d.top3 || []);
    showSign(displaySign, displayConf, d.hand);
    $("#holdFill").style.width = `${Math.round((d.progress || 0) * 100)}%`;

    renderText(d, d.accepted);
    checkAutoSpeak(prevText, cur.text);
    checkPracticeProgress(d);
  }

  let shownSign = null;
  function showSign(sign, confidence, handPresent, isPreview = false) {
    if (!sign && quickPreviewLetter && !cam.running) return;
    if (!sign && studioMode === "practice" && practiceWord[practiceIndex]) {
      sign = practiceWord[practiceIndex];
      isPreview = true;
    }

    const panel = $("#signPanel");
    const badge = $("#signHandBadge");
    const pct = sign ? (isPreview ? 100 : Math.round(confidence * 100)) : 0;
    const isAddedNow = !isPreview && sign && performance.now() < addedFlashUntil && sign === addedFlashSign;

    panel.classList.toggle("is-added", Boolean(isAddedNow));
    $("#signLetter").textContent = sign || "–";
    panel.dataset.empty = sign ? "false" : "true";

    if (badge) {
      if (sign) {
        badge.textContent = handLabel(sign);
        badge.dataset.hand = handTag(sign);
      } else {
        badge.textContent = "ISL A–Z";
        badge.removeAttribute("data-hand");
      }
    }

    $("#signConf").textContent = isAddedNow
      ? `Added "${sign}" ✓`
      : sign
        ? isPreview
          ? `${studioMode === "practice" ? "Practice target" : "ISL reference"} • ${handLabel(sign)}`
          : `${pct}% confidence`
        : handPresent ? "Not sure yet, keep both hands steady" : "Show a sign to the camera";

    const confFill = $("#confFill");
    if (confFill) confFill.style.width = isPreview ? "0%" : `${pct}%`;

    if (sign !== shownSign) {
      shownSign = sign;
      const img = $("#signRefImg");
      if (sign) {
        img.src = `/assets/letters/${sign}.jpg`;
        img.alt = `ISL sign for ${sign}`;
        $("#signRefCap").textContent = `ISL sign for ${sign} (${handLabel(sign)})`;
      } else {
        img.removeAttribute("src");
        img.alt = "";
        $("#signRefCap").textContent = "Pick a letter below or show a sign to see its ISL reference.";
      }
    }
  }

  function initQuickLetters() {
    const host = $("#quickLetters");
    if (!host || host.children.length) return;
    for (let c = 65; c <= 90; c++) {
      const L = String.fromCharCode(c);
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "isl-key";
      btn.dataset.quickLetter = L;
      btn.dataset.hand = handTag(L);
      btn.title = `${L} (${handLabel(L)})`;
      btn.textContent = L;
      host.appendChild(btn);
    }
  }

  let rawKey = null, msgKey = null, sugKey = null;

  function renderText(s, accepted) {
    cur = { ...cur, ...s };

    const key = cur.raw.join("|");
    if (key !== rawKey) {
      rawKey = key;
      const box = $("#raw");
      box.textContent = "";
      if (!cur.raw.length) {
        box.innerHTML = '<span class="empty">Letters you sign appear here one by one.</span>';
      } else {
        cur.raw.forEach((ch, i) => {
          const chip = document.createElement("span");
          chip.className = ch === " " ? "chip gap" : "chip";
          if (ch !== " ") chip.textContent = ch;
          else chip.setAttribute("aria-hidden", "true");
          if (accepted && i === cur.raw.length - 1 && ch !== " ") chip.classList.add("fresh");
          box.appendChild(chip);
        });
      }
    }

    renderMessage();

    const sk = cur.suggestions.join("|");
    if (sk !== sugKey) {
      sugKey = sk;
      const box = $("#suggest");
      box.textContent = "";
      if (!cur.suggestions.length) {
        box.innerHTML = '<span class="empty">Start spelling a word to see suggestions.</span>';
      } else {
        cur.suggestions.forEach((word, i) => {
          const b = document.createElement("button");
          b.type = "button";
          b.dataset.suggest = String(i);
          b.innerHTML = `<kbd>${i + 1}</kbd>`;
          b.append(word);
          box.appendChild(b);
        });
      }
    }

    const ac = $("#autocorrect");
    if (ac.checked !== !!cur.autocorrect) ac.checked = !!cur.autocorrect;
    const ht = $("#holdTime");
    if (ht && cur.hold_time != null) {
      const targetVal = String(cur.hold_time);
      if ([...ht.options].some((o) => o.value === targetVal) && ht.value !== targetVal) {
        ht.value = targetVal;
      }
    }
  }

  function renderMessage() {
    const key = `${cur.text}|${cam.running}`;
    if (key === msgKey) return;
    msgKey = key;
    const el = $("#message");
    el.textContent = "";
    if (!cur.text && !cam.running) {
      el.innerHTML = '<span class="empty">Your message appears here.</span>';
      return;
    }
    el.append(cur.text);
    if (cam.running) {
      const caret = document.createElement("span");
      caret.className = "caret";
      caret.setAttribute("aria-hidden", "true");
      el.appendChild(caret);
    }
  }

  /* ------------------------------------------------------------ server calls */
  async function loadState() {
    try {
      const res = await fetch("/api/state");
      if (res.ok) renderText(await res.json(), false);
    } catch (err) {
      /* the status line reports connection problems once the camera is on */
    }
  }

  async function act(action, extra = {}) {
    actionEpoch += 1;
    const prevText = cur.text;
    if (action === "clear" && cur.text.trim()) {
      saveToHistory(cur.text.trim());
    }
    if (action === "backspace" || action === "clear") {
      addedFlashUntil = 0;
      addedFlashSign = null;
      $("#holdFill").style.width = "0";
    }
    try {
      const res = await fetch("/api/action", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action, ...extra }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      renderText(await res.json(), false);
      if (action === "backspace" && !prevText && !cur.text) {
        toast("Nothing to delete yet.");
      }
      if (action === "space" || action === "suggest") {
        checkAutoSpeak(prevText, cur.text);
      }
    } catch (err) {
      toast("Cannot reach the server. Check that server.py is running.", "error");
    }
  }

  /* -------------------------------------------------------- speech & history */
  const canSpeak = "speechSynthesis" in window && "SpeechSynthesisUtterance" in window;

  function speakText(text, save = true) {
    if (!canSpeak) return;
    const clean = (text || "").trim();
    if (!clean) {
      toast("Nothing to speak yet. Sign a few letters first.");
      return;
    }
    if (save) saveToHistory(clean);
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(clean);
    utterance.lang = "en-IN";
    utterance.rate = Number($("#speechRate")?.value || 1);
    window.speechSynthesis.speak(utterance);
  }

  function speak() {
    speakText(cur.sentence || cur.text, true);
  }

  function checkAutoSpeak(prevText, nextText) {
    const toggle = $("#autospeak");
    if (!toggle || !toggle.checked || !canSpeak) return;
    if (prevText && !prevText.endsWith(" ") && nextText.endsWith(" ")) {
      const words = nextText.trim().split(/\s+/);
      const lastWord = words[words.length - 1];
      if (lastWord) speakText(lastWord, false);
    }
  }

  async function copyMessage(value = (cur.sentence || cur.text || "").trim()) {
    if (!value) {
      toast("Nothing to copy yet. Sign a few letters first.");
      return;
    }
    try {
      await navigator.clipboard.writeText(value);
      toast("Message copied to clipboard.");
    } catch (err) {
      toast("Could not copy to clipboard.", "error");
    }
  }

  function downloadMessage() {
    const value = (cur.sentence || cur.text || "").trim();
    if (!value) {
      toast("Nothing to save yet. Sign a few letters first.");
      return;
    }
    const blob = new Blob([value + "\n"], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "isl-translation.txt";
    a.click();
    URL.revokeObjectURL(url);
    toast("Saved isl-translation.txt.");
  }

  let historyItems = [];
  try {
    historyItems = JSON.parse(localStorage.getItem("isl_history") || "[]");
    if (!Array.isArray(historyItems)) historyItems = [];
  } catch (err) {
    historyItems = [];
  }

  function saveToHistory(text) {
    const clean = text.trim();
    if (!clean) return;
    if (historyItems[0]?.text === clean) return;
    const now = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    historyItems = [{ text: clean, time: now }, ...historyItems.filter((h) => h.text !== clean)].slice(0, 8);
    localStorage.setItem("isl_history", JSON.stringify(historyItems));
    renderHistory();
  }

  function renderHistory() {
    const list = $("#historyList");
    if (!list) return;
    list.textContent = "";
    if (!historyItems.length) {
      list.innerHTML = '<li class="history-empty">No saved phrases yet. Speak or clear a translated sentence to save it here.</li>';
      return;
    }
    historyItems.forEach((item, i) => {
      const li = document.createElement("li");
      li.className = "history-item";
      li.innerHTML = `
        <div>
          <div class="history-text"></div>
          <div class="history-meta">${item.time}</div>
        </div>
        <div class="history-actions">
          <button type="button" class="btn btn-secondary btn-sm" data-history-speak="${i}">Speak</button>
          <button type="button" class="btn btn-secondary btn-sm" data-history-copy="${i}">Copy</button>
        </div>
      `;
      li.querySelector(".history-text").textContent = item.text;
      list.appendChild(li);
    });
  }

  /* ------------------------------------------------------------------- about */
  let currentHandFilter = "all";

  function applyHandFilter(filter) {
    currentHandFilter = filter;
    $$("[data-hand-filter]").forEach((b) => {
      b.classList.toggle("is-active", b.dataset.handFilter === filter);
    });
    $$("#letters li").forEach((li) => {
      li.hidden = filter !== "all" && li.dataset.hand !== filter;
    });
  }

  async function loadAbout() {
    const list = $("#letters");
    list.textContent = "";
    for (let c = 65; c <= 90; c++) {
      const L = String.fromCharCode(c);
      const li = document.createElement("li");
      li.dataset.letter = L;
      li.dataset.hand = handTag(L);
      const img = document.createElement("img");
      img.src = `/assets/letters/${L}.jpg`;
      img.alt = `ISL sign for ${L} (${handLabel(L)})`;
      img.loading = "lazy";
      li.appendChild(img);
      list.appendChild(li);
    }
    applyHandFilter(currentHandFilter);
    aboutLoaded = true;

    const set = (name, value) => { $(`[data-fact="${name}"]`).textContent = value; };
    try {
      const res = await fetch("/api/info");
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const info = await res.json();
      set("model", info.model === "cnn" ? "CNN" : "MLP neural network");
      set("letters", `${info.letters} (20 two-hand, 6 one-hand)`);
      set("accuracy", info.accuracy == null ? "Not recorded" : `${info.accuracy}%`);
      set("hold", `${info.hold} s`);
      set("threshold", `${Math.round(info.threshold * 100)}%`);
      const matrixCard = $("#matrixCard");
      const matrixImg = $("#matrixImg");
      if (info.has_confusion_matrix && matrixCard && matrixImg) {
        matrixImg.src = "/api/confusion-matrix";
        matrixCard.hidden = false;
      }
    } catch (err) {
      ["model", "letters", "accuracy", "hold", "threshold"].forEach((n) => set(n, "Server not running"));
      aboutLoaded = false;
    }
  }

  /* ------------------------------------------------------------------ events */
  document.addEventListener("click", (e) => {
    const t = e.target.closest("button");
    if (!t) return;
    if (t.matches("[data-camera-toggle]")) toggleCamera();
    else if (t.dataset.action) act(t.dataset.action);
    else if (t.id === "speakBtn") speak();
    else if (t.id === "copyBtn") copyMessage();
    else if (t.id === "downloadBtn") downloadMessage();
    else if (t.id === "snapshotBtn") takeSnapshot();
    else if (t.id === "landmarksBtn") {
      showLandmarks = !showLandmarks;
      t.textContent = showLandmarks ? "Landmarks: On" : "Landmarks: Off";
      t.classList.toggle("is-on", showLandmarks);
      t.setAttribute("aria-pressed", String(showLandmarks));
    } else if (t.id === "soundBtn") {
      soundEnabled = !soundEnabled;
      t.textContent = soundEnabled ? "Sound: On" : "Sound: Off";
      t.classList.toggle("is-on", soundEnabled);
      t.setAttribute("aria-pressed", String(soundEnabled));
    } else if (t.id === "themeToggle") {
      applyTheme(currentTheme === "dark" ? "light" : "dark", true);
    } else if (t.id === "langToggle") {
      applyLang(currentLang === "en" ? "hi" : "en");
    } else if (t.id === "practiceNextBtn") {
      setPracticeWord(practiceModeType);
    } else if (t.id === "clearHistoryBtn") {
      historyItems = [];
      localStorage.removeItem("isl_history");
      renderHistory();
      toast("Phrase history cleared.");
    } else if (t.dataset.historySpeak !== undefined) {
      const item = historyItems[Number(t.dataset.historySpeak)];
      if (item) speakText(item.text, false);
    } else if (t.dataset.historyCopy !== undefined) {
      const item = historyItems[Number(t.dataset.historyCopy)];
      if (item) copyMessage(item.text);
    } else if (t.dataset.suggest !== undefined) {
      act("suggest", { index: Number(t.dataset.suggest) });
    } else if (t.dataset.previewWord) {
      $$("[data-preview-word]").forEach((b) => b.classList.toggle("is-active", b === t));
      playSpell(t.dataset.previewWord);
    } else if (t.dataset.studioMode) {
      setStudioMode(t.dataset.studioMode);
    } else if (t.dataset.practiceWord) {
      setPracticeWord(t.dataset.practiceWord);
    } else if (t.dataset.quickLetter) {
      const L = t.dataset.quickLetter;
      if (quickPreviewLetter === L) {
        clearQuickSelection();
        if (!cam.running) showSign(null, 0, false);
      } else {
        clearQuickSelection();
        quickPreviewLetter = L;
        t.classList.add("is-selected");
        showSign(L, 1, false, true);
      }
    } else if (t.dataset.handFilter) {
      applyHandFilter(t.dataset.handFilter);
    }

    if (e.detail > 0 && t.classList.contains("btn")) t.blur();
  });

  $("#autocorrect").addEventListener("change", (e) => act("autocorrect", { value: e.target.checked }));
  $("#holdTime")?.addEventListener("change", (e) => act("settings", { hold: Number(e.target.value) }));

  document.addEventListener("keydown", (e) => {
    if (currentView !== "translate" || e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.target instanceof Element && e.target.closest("button, a, input, textarea, select, [contenteditable]")) return;
    if (e.key === " ") { e.preventDefault(); act("space"); }
    else if (e.key === "Backspace") { e.preventDefault(); act("backspace"); }
    else if (["1", "2", "3"].includes(e.key)) act("suggest", { index: Number(e.key) - 1 });
    else if (e.key.toLowerCase() === "s") speak();
    else if (e.key.toLowerCase() === "c") act("clear");
  });

  window.addEventListener("hashchange", () => route());
  window.addEventListener("pagehide", releaseStream);

  if (!canSpeak) {
    const b = $("#speakBtn");
    b.disabled = true;
    b.title = "This browser has no speech voice.";
  }

  applyTheme(currentTheme);
  applyLang(currentLang);
  initQuickLetters();
  renderHistory();
  setCameraUI(false);
  route(true);
})();

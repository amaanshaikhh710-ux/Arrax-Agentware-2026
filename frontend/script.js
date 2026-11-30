const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];

const API_BASE = window.location.protocol === 'file:' ? 'http://127.0.0.1:5000' : window.location.origin;

const nodes = {
  cpuValue: $('#cpuValue'),
  ramValue: $('#ramValue'),
  batteryValue: $('#batteryValue'),
  wifiValue: $('#wifiValue'),
  cpuBar: $('#cpuBar'),
  ramBar: $('#ramBar'),
  batteryBar: $('#batteryBar'),
  wifiBar: $('#wifiBar'),
  cpuGauge: $('#cpuGauge'),
  ramGauge: $('#ramGauge'),
  batteryGauge: $('#batteryGauge'),
  wifiGauge: $('#wifiGauge'),
  cpuDetail: $('#cpuDetail'),
  ramDetail: $('#ramDetail'),
  batteryState: $('#batteryState'),
  wifiState: $('#wifiState'),
  osValue: $('#osValue'),
  gpuValue: $('#gpuValue'),
  micValue: $('#micValue'),
  latencyValue: $('#latencyValue'),
  tempValue: $('#tempValue'),
  timeValue: $('#timeValue'),
  backendValue: $('#backendValue'),
  voiceValue: $('#voiceValue'),
  internetValue: $('#internetValue'),
  digitalClock: $('#digitalClock'),
  currentDate: $('#currentDate'),
  listenStatus: $('#listenStatus'),
  guardianWatchdogStatus: $('#guardianWatchdogStatus'),
  guardianCompletedCount: $('#guardianCompletedCount'),
  guardianQuarantinedCount: $('#guardianQuarantinedCount'),
  guardianAuditStatus: $('#guardianAuditStatus'),
  uploadSpeed: $('#uploadSpeed'),
  downloadSpeed: $('#downloadSpeed'),
  networkStrength: $('#networkStrength'),
  networkLatency: $('#networkLatency'),
  neuralStatus: $('#neuralStatus'),
  backendStatus: $('#backendStatus'),
  voiceStatus: $('#voiceStatus'),
  databaseStatus: $('#databaseStatus'),
};

const appShell = $('.app-shell');
const bootScreen = $('.boot-screen');
const consoleOutput = $('#response');
const bootFill = $('#bootLoaderFill');
const historyButton = $('#historyButton');
const historyModal = $('#historyModal');
const historyClose = $('#historyModalClose');
const historyList = $('#historyHistoryList');
const bootPercentage = $('#bootPercentage');
const bootLoaderTitle = $('#bootLoaderTitle');
const bootTasks = [$('#taskA'), $('#taskB'), $('#taskC')];

const bootMessages = [
  'Initializing Neural Core...',
  'Activating AI Modules...',
  'Establishing Secure Connection...',
  'Synchronizing Neural Networks...',
  'Finalizing ARRAX Interface...',
];

const BOOT_DURATION_MS = 3900;
const BOOT_FALLBACK_MS = 5000;
const API_TIMEOUT_MS = 1800;

let latestStatus = null;
let micState = 'CHECKING';
let interfaceRevealed = false;

function clamp(value, min = 0, max = 100) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return null;
  return Math.min(max, Math.max(min, Number(value)));
}

function setText(node, value) {
  if (node) node.textContent = value;
}

function setHtml(node, value) {
  if (node) node.innerHTML = value;
}

function splitLabel(value) {
  const text = String(value || 'Unavailable');
  const words = text.split(/\s+/);
  if (text.length <= 18 || words.length < 2) return text;
  const mid = Math.ceil(words.length / 2);
  return `${words.slice(0, mid).join(' ')}<br>${words.slice(mid).join(' ')}`;
}

function formatPercent(value) {
  const normalized = clamp(value);
  return normalized === null ? '--' : `${Math.round(normalized)}%`;
}

function formatSpeed(kbps) {
  if (kbps === null || kbps === undefined || Number.isNaN(Number(kbps))) return '-- KB/s';
  if (kbps >= 1024) return `${(kbps / 1024).toFixed(2)} MB/s`;
  return `${Math.round(kbps)} KB/s`;
}

function setProgress(bar, gauge, value) {
  const normalized = clamp(value);
  const displayValue = normalized === null ? 0 : normalized;
  if (bar) bar.style.width = `${displayValue}%`;
  if (gauge) gauge.textContent = normalized === null ? '--' : Math.round(normalized);
  if (gauge?.parentElement) {
    gauge.parentElement.style.background = `
      radial-gradient(circle, rgba(4, 17, 30, 1) 0 55%, transparent 56%),
      conic-gradient(from -90deg, var(--cyan) 0 ${displayValue}%, rgba(40, 243, 255, 0.08) ${displayValue}% 100%)
    `;
  }
}

function setStatusGlow(node, active) {
  if (!node) return;
  node.classList.toggle('status-active', Boolean(active));
  node.classList.toggle('status-error', !active);
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function fetchJsonWithTimeout(url, options = {}, timeout = API_TIMEOUT_MS) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeout);
  try {
    const response = await fetch(url, {
      ...options,
      cache: options.cache || 'no-store',
      signal: controller.signal,
    });
    if (!response.ok) throw new Error(`Status ${response.status}`);
    return response.json();
  } finally {
    clearTimeout(timeoutId);
  }
}

function formatHistoryRecord(record) {
  const commandText = record.command_text || record.command || 'Unknown command';
  const aiReply = record.ai_reply || record.reply || 'No reply stored';
  const timestamp = record.created_at || record.time || '';
  const status = record.status || 'COMPLETED';
  return `
    <div class="history-item" data-cmd="${escapeHtml(commandText)}" title="Click to load command into console">
      <div style="display:flex; justify-content:space-between; gap:8px; align-items:center;">
        <div class="history-command">${escapeHtml(commandText)}</div>
        <span class="diff-badge">${escapeHtml(status)}</span>
      </div>
      <div class="history-reply">${escapeHtml(aiReply)}</div>
      <div class="history-timestamp">${escapeHtml(timestamp)}</div>
    </div>
  `;
}

function renderHistory(records) {
  if (!historyList) return;
  if (!records || records.length === 0) {
    historyList.innerHTML = '<div class="history-empty">No chat history available.</div>';
    return;
  }
  historyList.innerHTML = records
    .slice(0, 20)
    .map((record) => formatHistoryRecord(record))
    .join('');
  historyList.querySelectorAll('.history-item').forEach((item) => {
    item.addEventListener('click', () => {
      const cmd = item.getAttribute('data-cmd');
      const input = $('#command');
      if (input && cmd) {
        input.value = cmd;
        input.focus();
      }
      closeHistoryModal();
    });
  });
}

async function loadChatHistory() {
  if (!historyList) return;
  historyList.innerHTML = '<div class="history-loading">Loading history...</div>';
  console.debug('[ARRAX] Loading History');
  try {
    const data = await fetchJsonWithTimeout(`${API_BASE}/api/history?limit=20`);
    renderHistory(data.history || []);
    console.debug('[ARRAX] History Loaded', data.history?.length ?? 0);
  } catch (error) {
    historyList.innerHTML = '<div class="history-error">Unable to load history. Check your connection.</div>';
    console.error('[ARRAX] History Failed', error);
  }
}

function openHistoryModal() {
  if (!historyModal) return;
  historyModal.classList.remove('hidden');
  console.debug('[ARRAX] Opening History Modal');
  loadChatHistory();
}

function closeHistoryModal() {
  if (!historyModal) return;
  historyModal.classList.add('hidden');
}

function handleHistoryCloseEvent(event) {
  if (event.target?.dataset?.historyClose === 'true') {
    closeHistoryModal();
  }
}

function handleEscapeKey(event) {
  if (event.key === 'Escape' && historyModal && !historyModal.classList.contains('hidden')) {
    closeHistoryModal();
  }
}

function updateBootDisplay(value, messageIndex = 0) {
  const normalized = Math.min(100, Math.max(0, Math.round(value)));
  if (bootPercentage) bootPercentage.textContent = `${normalized}%`;
  if (bootFill) bootFill.style.width = `${normalized}%`;
  if (bootLoaderTitle) bootLoaderTitle.textContent = bootMessages[messageIndex] || bootMessages[0];
  const activeTask = Math.min(bootTasks.length - 1, Math.floor(normalized / 34));
  bootTasks.forEach((task, index) => task?.classList.toggle('active', index === activeTask));
}

async function bootStep(index, delay = 780) {
  if (bootLoaderTitle) bootLoaderTitle.textContent = bootMessages[index] || bootMessages[0];
  await sleep(delay);
}

function animateBootProgress(duration = BOOT_DURATION_MS) {
  return new Promise((resolve) => {
    const startedAt = performance.now();
    const tick = (now) => {
      const elapsed = now - startedAt;
      const linear = Math.min(1, elapsed / duration);
      const shimmer = Math.sin(linear * Math.PI * 7) * 0.55;
      const value = Math.min(100, linear * 100 + shimmer);
      const messageIndex = Math.min(bootMessages.length - 1, Math.floor(value / 20));

      updateBootDisplay(value, messageIndex);

      if (linear < 1) {
        requestAnimationFrame(tick);
      } else {
        updateBootDisplay(100, bootMessages.length - 1);
        resolve();
      }
    };

    requestAnimationFrame(tick);
  });
}

function runBackgroundTask(task, label) {
  Promise.resolve()
    .then(task)
    .catch((error) => {
      console.warn(`${label} failed during background startup`, error);
    });
}

async function runBootSequence() {
  const progress = animateBootProgress();
  const fallback = sleep(BOOT_FALLBACK_MS);

  for (let index = 0; index < bootMessages.length; index += 1) {
    await bootStep(index);
  }

  await Promise.race([progress, fallback]);
  updateBootDisplay(100, bootMessages.length - 1);
}

function revealInterface() {
  if (interfaceRevealed) return;
  interfaceRevealed = true;
  if (!bootScreen || !appShell) return;
  bootScreen.classList.add('boot-complete');
  bootScreen.style.opacity = '0';
  bootScreen.style.filter = 'blur(14px) brightness(1.8)';
  setTimeout(() => {
    bootScreen.style.display = 'none';
    appShell.classList.remove('hidden');
    appShell.classList.add('interface-online');
  }, 520);
}

function createParticles() {
  for (let i = 0; i < 82; i += 1) {
    const particle = document.createElement('span');
    particle.className = 'particle';
    particle.style.left = `${Math.random() * 100}vw`;
    particle.style.top = `${Math.random() * 110}vh`;
    particle.style.animationDuration = `${7 + Math.random() * 13}s`;
    particle.style.animationDelay = `${Math.random() * -14}s`;
    particle.style.setProperty('--drift', `${-70 + Math.random() * 140}px`);
    particle.style.setProperty('--alpha', `${0.18 + Math.random() * 0.6}`);
    document.body.appendChild(particle);
  }
}

function createCoreParticles() {
  const field = $('#coreParticles');
  if (!field) return;
  field.innerHTML = '';
  for (let i = 0; i < 54; i += 1) {
    const particle = document.createElement('span');
    particle.className = 'core-particle';
    particle.style.left = `${12 + Math.random() * 76}%`;
    particle.style.top = `${18 + Math.random() * 68}%`;
    particle.style.setProperty('--size', `${1.5 + Math.random() * 3.5}px`);
    particle.style.setProperty('--duration', `${4.6 + Math.random() * 6.8}s`);
    particle.style.setProperty('--delay', `${Math.random() * -7}s`);
    particle.style.setProperty('--float-x', `${-48 + Math.random() * 96}px`);
    particle.style.setProperty('--float-y', `${-40 - Math.random() * 120}px`);
    particle.style.setProperty('--depth', `${Math.round(-80 + Math.random() * 160)}px`);
    particle.style.setProperty('--particle-alpha', `${0.34 + Math.random() * 0.56}`);
    field.appendChild(particle);
  }
}

function createWaveform(selector, count) {
  const target = $(selector);
  if (!target) return;
  target.innerHTML = '';
  for (let i = 0; i < count; i += 1) {
    const bar = document.createElement('i');
    bar.style.animationDelay = `${(i % 12) * 0.075}s`;
    bar.style.height = `${8 + Math.abs(Math.sin(i * 1.7)) * 23}px`;
    target.appendChild(bar);
  }
}

let currentVoicePersona = 'ARRAX_CORE';
let isVoiceMuted = false;

const VOICE_PERSONAS_CONFIG = {
  ARRAX_CORE: { pitch: 0.85, rate: 0.94, female: false },
  ARIA_NEURAL: { pitch: 1.15, rate: 1.02, female: true },
  SENTINEL_ALERT: { pitch: 0.72, rate: 1.08, female: false }
};

function speakText(text, personaOverride = null) {
  if (!('speechSynthesis' in window) || !text || isVoiceMuted) return;
  window.speechSynthesis.cancel();

  // Automatic SENTINEL_ALERT invocation for security blocks, dead-man kills, and emergency kill switches
  const isSecurityAlert = /trap\s*pack|dead-man|kill\s*switch|emergency|quarantine|blocked|halted/i.test(text);
  const personaKey = personaOverride || (isSecurityAlert ? 'SENTINEL_ALERT' : currentVoicePersona);
  const cfg = VOICE_PERSONAS_CONFIG[personaKey] || VOICE_PERSONAS_CONFIG.ARRAX_CORE;

  const utter = new SpeechSynthesisUtterance(text);
  utter.lang = 'en-US';
  utter.rate = cfg.rate;
  utter.pitch = cfg.pitch;

  const voices = window.speechSynthesis.getVoices() || [];
  if (cfg.female && voices.length) {
    const femaleVoice = voices.find(v => /female|zira|aria|samantha|karen|victoria|hazel/i.test(v.name));
    if (femaleVoice) utter.voice = femaleVoice;
  } else if (voices.length && personaKey === 'ARRAX_CORE') {
    const maleVoice = voices.find(v => /male|david|mark|george|alex/i.test(v.name));
    if (maleVoice) utter.voice = maleVoice;
  }

  window.speechSynthesis.speak(utter);
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
}

function colorizeLogTags(text) {
  let html = escapeHtml(text);
  html = html.replace(/\[(START|SYS|REPLAY: TRIGGER)\]/g, '<span class="log-tag tag-start">[$1]</span>');
  html = html.replace(/\[(STEP|REPLAY: PLANNER|REPLAY: TOOL|TOOL)\]/g, '<span class="log-tag tag-step">[$1]</span>');
  html = html.replace(/\[(SHIELD|AUDITOR|REPLAY: TRAP SHIELD)\]/g, (_, tag) => {
    const cls = /BLOCKED|QUARANTINE|BREACH/i.test(text) ? 'tag-shield' : 'tag-shield-ok';
    return `<span class="log-tag ${cls}">[${tag}]</span>`;
  });
  html = html.replace(/\[(AUDIT|SNAPSHOT|REPLAY: SNAPSHOT|LEDGER)\]/g, '<span class="log-tag tag-audit">[$1]</span>');
  html = html.replace(/\[(KILL|KILL SWITCH ENGAGED|DEAD-MAN AUTO-KILL)\]/g, '<span class="log-tag tag-kill">[$1]</span>');
  return html;
}

async function typeLog(message, prefix = 'ARRAX A.I > ') {
  if (!consoleOutput || !message) return;
  const line = document.createElement('p');
  consoleOutput.appendChild(line);
  while (consoleOutput.children.length > 8) consoleOutput.firstElementChild.remove();
  const fullText = `${prefix}${message}`;
  for (let i = 0; i <= fullText.length; i += 2) {
    line.textContent = fullText.slice(0, i);
    consoleOutput.scrollTop = consoleOutput.scrollHeight;
    await sleep(10);
  }
  line.innerHTML = colorizeLogTags(fullText);
}

function addLog(message) {
  if (!consoleOutput || !message) return;
  const line = document.createElement('p');
  line.innerHTML = colorizeLogTags(`ARRAX A.I > ${message}`);
  consoleOutput.appendChild(line);
  while (consoleOutput.children.length > 8) consoleOutput.firstElementChild.remove();
  consoleOutput.scrollTop = consoleOutput.scrollHeight;
}

function updateTime() {
  const now = new Date();
  const time = now.toLocaleTimeString('en-US', { hour12: true });
  setHtml(nodes.timeValue, time);
  setText(nodes.digitalClock, time);
  setText(nodes.currentDate, now.toLocaleDateString('en-US', {
    weekday: 'long',
    month: 'long',
    day: 'numeric',
    year: 'numeric',
  }));
}

function compactOsLabel(value) {
  const s = String(value || 'Windows 11');
  if (/windows-11/i.test(s) || /windows 11/i.test(s)) return 'Windows 11';
  if (/windows-10/i.test(s) || /windows 10/i.test(s)) return 'Windows 10';
  if (/linux/i.test(s)) return 'Linux';
  return s.split('-')[0].slice(0, 14);
}

function compactGpuLabel(value) {
  const s = String(value || 'Integrated GPU');
  const rtx = s.match(/(RTX|GTX|RX|Arc)\s*\d{3,4}(?:\s*Ti)?/i);
  if (rtx) return `${rtx[0].toUpperCase()} GPU`;
  if (/radeon/i.test(s)) return 'AMD Radeon';
  if (/intel/i.test(s)) return 'Intel GPU';
  return s.slice(0, 16);
}

function renderStatus(data) {
  latestStatus = data;
  const cpu = clamp(data.cpu_percent);
  const ram = clamp(data.ram_percent);
  const battery = clamp(data.battery_percent);
  const network = clamp(data.network_strength);
  const latency = data.latency_ms;
  const hasBattery = data.battery_available !== false && battery !== null;

  setText(nodes.cpuValue, formatPercent(cpu));
  setText(nodes.ramValue, formatPercent(ram));
  setText(nodes.batteryValue, hasBattery ? formatPercent(battery) : 'AC Power');
  setText(nodes.wifiValue, data.internet_connected ? formatPercent(network) : 'OFF');
  setText(nodes.cpuDetail, 'Real-Time Load');
  setText(nodes.ramDetail, `${data.ram_used_gb ?? '--'} GB / ${data.ram_total_gb ?? '--'} GB`);
  setText(nodes.batteryState, hasBattery ? (data.power_plugged ? 'Charging' : 'Discharging') : 'AC Connected');
  setText(nodes.wifiState, data.internet_connected ? `${data.network_status} · ${data.network_interfaces?.[0]?.name || 'Network active'}` : 'Internet offline');
  setText(nodes.latencyValue, latency === null || latency === undefined ? '-- ms' : `${Math.round(latency)} ms`);

  const hasTemp = data.temperature_c !== null && data.temperature_c !== undefined;
  const tempCardLabel = $('#tempCardLabel');
  const coreTempLabel = $('#coreTempLabel');
  const tempCard = $('.card-temp strong');
  if (hasTemp) {
    if (tempCardLabel) tempCardLabel.textContent = 'Temperature';
    if (coreTempLabel) coreTempLabel.textContent = 'CORE TEMP';
    setText(nodes.tempValue, `${data.temperature_c}°C`);
    if (tempCard) tempCard.textContent = `${data.temperature_c}°C`;
  } else {
    const diskText = data.disk_free_gb !== null && data.disk_free_gb !== undefined
      ? `${data.disk_free_gb} GB`
      : (data.disk_free_percent !== null && data.disk_free_percent !== undefined ? `${data.disk_free_percent}% FREE` : 'OPTIMAL');
    if (tempCardLabel) tempCardLabel.textContent = 'Disk Free';
    if (coreTempLabel) coreTempLabel.textContent = 'DISK FREE';
    setText(nodes.tempValue, diskText);
    if (tempCard) tempCard.textContent = diskText;
  }

  if (nodes.osValue) {
    nodes.osValue.textContent = compactOsLabel(data.os_name);
    nodes.osValue.title = String(data.os_name || '');
  }
  if (nodes.gpuValue) {
    nodes.gpuValue.textContent = compactGpuLabel(data.gpu_name);
    nodes.gpuValue.title = String(data.gpu_name || '');
  }
  setText(nodes.backendValue, data.backend_server || 'UNKNOWN');
  // Determine voice engine status from browser speechSynthesis OR microphone route.
  const speechAvailable = typeof window !== 'undefined' && 'speechSynthesis' in window && typeof window.speechSynthesis.speak === 'function';
  const micAvailable = micState === 'ACTIVE' || micState === 'LISTENING';
  const computedVoiceState = (speechAvailable || micAvailable) ? 'ACTIVE' : 'READY';
  setText(nodes.voiceValue, computedVoiceState);
  setText(nodes.internetValue, data.internet_connected ? 'ONLINE' : 'OFFLINE');

  setProgress(nodes.cpuBar, nodes.cpuGauge, cpu);
  setProgress(nodes.ramBar, nodes.ramGauge, ram);
  setProgress(nodes.batteryBar, nodes.batteryGauge, hasBattery ? battery : 100);
  setProgress(nodes.wifiBar, nodes.wifiGauge, network);

  setText(nodes.uploadSpeed, formatSpeed(data.network_upload_kbps));
  setText(nodes.downloadSpeed, formatSpeed(data.network_download_kbps));
  setText(nodes.networkStrength, data.internet_connected ? formatPercent(network) : 'OFF');
  setText(nodes.networkLatency, latency === null || latency === undefined ? '-- ms' : `${Math.round(latency)} ms`);

  setText(nodes.neuralStatus, data.neural_network || 'ACTIVE');
  setText(nodes.backendStatus, data.backend_server || 'CONNECTED');
  setText(nodes.databaseStatus, data.database || 'READY');
  setText(nodes.voiceStatus, computedVoiceState);
  [nodes.neuralStatus, nodes.backendStatus, nodes.databaseStatus].forEach((node) => setStatusGlow(node, true));
  setStatusGlow(nodes.voiceStatus, computedVoiceState === 'ACTIVE');

  // Update Autonomous Guardian card (Track 6)
  if (nodes.guardianWatchdogStatus) {
    const wdActive = data.watchdog_active !== false;
    nodes.guardianWatchdogStatus.textContent = wdActive ? 'ACTIVE' : 'STANDBY';
    setStatusGlow(nodes.guardianWatchdogStatus, wdActive);
  }
  if (typeof data.completed_count === 'number') setText(nodes.guardianCompletedCount, String(data.completed_count));
  if (typeof data.quarantine_count === 'number') setText(nodes.guardianQuarantinedCount, String(data.quarantine_count));
  if (nodes.guardianAuditStatus) {
    const verified = data.audit_chain_verified !== false;
    const blocks = data.audit_chain_blocks ?? 0;
    nodes.guardianAuditStatus.textContent = verified ? `VERIFIED (${blocks})` : 'TAMPERED';
    setStatusGlow(nodes.guardianAuditStatus, verified);
  }
}

function renderOfflineState() {
  setText(nodes.backendValue, 'OFFLINE');
  setText(nodes.backendStatus, 'OFFLINE');
  setText(nodes.internetValue, navigator.onLine ? 'BROWSER ONLINE' : 'OFFLINE');
  setStatusGlow(nodes.backendStatus, false);
  setText(nodes.latencyValue, '-- ms');
  setText(nodes.networkLatency, '-- ms');
}

async function refreshBackendStatus() {
  try {
    renderStatus(await fetchJsonWithTimeout(`${API_BASE}/api/status`));
  } catch (error) {
    renderOfflineState();
  }
}

async function refreshHistory() {
  try {
    await fetchJsonWithTimeout(`${API_BASE}/api/history`);
    // Full chat history is rendered dynamically in the audit modal to avoid duplicate console spam.
  } catch {
    // History is supporting telemetry; the live status loop owns offline display.
  }
}

function renderMicState(state, detail = '') {
  micState = state;
  const label = detail ? `${state} ${detail}` : state;
  setText(nodes.micValue, label);
  setText(nodes.listenStatus, state);
  $('#mic-btn')?.classList.toggle('listening', state === 'LISTENING' || state === 'ACTIVE');
  $('.listening-bar')?.classList.toggle('listening', state === 'LISTENING' || state === 'ACTIVE');
}

async function refreshMicStatus() {
  try {
    const data = await fetchJsonWithTimeout(`${API_BASE}/api/microphone`, {}, 1400);
    if (!data.available) renderMicState('MUTED', 'NO DEVICE');
    else if (micState !== 'LISTENING' && micState !== 'ACTIVE') renderMicState('ACTIVE');
  } catch {
    if (micState !== 'LISTENING') renderMicState('STANDBY');
  }
}

async function inspectBrowserMicPermission() {
  if (!navigator.permissions?.query) return;
  try {
    const permission = await navigator.permissions.query({ name: 'microphone' });
    if (permission.state === 'denied') renderMicState('MUTED');
    permission.onchange = () => {
      if (permission.state === 'denied') renderMicState('MUTED');
      if (permission.state === 'granted') renderMicState('ACTIVE');
    };
  } catch {
    // Browser does not expose microphone permissions consistently.
  }
}

async function greetOnStart() {
  try {
    const data = await fetchJsonWithTimeout(`${API_BASE}/greet`, {}, 2200);
    await typeLog(data.reply);
    window.speechSynthesis?.cancel();
  } catch {
    await typeLog('ARRAX Autonomous Guardian initialized. Ready for unattended folder supervision and SHA-256 audited operations.');
  }
}

let telemetryInterval = null;
let isKillSwitchEngaged = false;
let activeCommandAbortController = null;
let killShockwaveTimer = null;
let latestDiffPayload = null;

function activateKillShockwave() {
  document.body.classList.add('kill-shockwave');
  document.body.classList.remove('kill-shockwave-settled');
  if (killShockwaveTimer) clearTimeout(killShockwaveTimer);
  killShockwaveTimer = setTimeout(() => {
    document.body.classList.add('kill-shockwave-settled');
  }, 4000);
  $('#killHaltedBanner')?.classList.remove('hidden');
}

function clearKillShockwave() {
  if (killShockwaveTimer) {
    clearTimeout(killShockwaveTimer);
    killShockwaveTimer = null;
  }
  document.body.classList.remove('kill-shockwave', 'kill-shockwave-settled');
  $('#killHaltedBanner')?.classList.add('hidden');
}

function openDiffDrawer(payload) {
  const drawer = $('#diff-drawer');
  const body = $('#diffDrawerBody');
  const titleEl = $('#diffDrawerTitle');
  const subEl = $('#diffDrawerSubtitle');
  if (!drawer || !body) return;

  const data = payload || latestDiffPayload || {
    mode: 'info',
    title: 'BEFORE / AFTER PROOF',
    subtitle: 'No recent diff recorded yet',
  };
  if (titleEl) titleEl.textContent = data.title || 'BEFORE / AFTER PROOF';
  if (subEl) subEl.textContent = data.subtitle || 'Autonomous Verification';

  let html = '';
  if (data.mode === 'rollback') {
    const removed = data.removed_paths || [];
    const closed = data.closed_windows || [];
    const restored = data.restored_files || [];
    html += `
      <div class="diff-section">
        <div class="diff-section-label">DELETED ARTIFACTS (${removed.length})</div>
        ${removed.length ? removed.map(p => `<div class="diff-item-bad">✕ ${escapeHtml(p)}</div>`).join('') : '<div class="diff-item-info">0 temporary artifacts left on disk</div>'}
      </div>
      <div class="diff-section">
        <div class="diff-section-label">CLOSED WINDOWS (${closed.length})</div>
        ${closed.length ? closed.map(w => `<div class="diff-item-info">▣ ${escapeHtml(w)}</div>`).join('') : '<div class="diff-item-info">No external project windows active</div>'}
      </div>
      <div class="diff-section">
        <div class="diff-section-label">RESTORED SNAPSHOTS (${restored.length})</div>
        ${restored.length ? restored.map(r => `<div class="diff-item-good">✓ ${escapeHtml(r)}</div>`).join('') : '<div class="diff-item-good">✓ Pre-execution workspace baseline intact</div>'}
      </div>
    `;
  } else {
    html += `
      <div class="diff-section">
        <div class="diff-section-label">SOURCE ➔ DESTINATION</div>
        <div class="diff-item-flag">IN: ${escapeHtml(data.source || 'ARRAX_Inbox/')}</div>
        <div class="diff-item-good">OUT: ${escapeHtml(data.destination || 'ARRAX_Completed/')}</div>
      </div>
      <div class="diff-section">
        <div class="diff-section-label">ANOMALIES &amp; VERIFICATION</div>
        <div class="${data.is_quarantine ? 'diff-item-bad' : 'diff-item-good'}">${escapeHtml(data.summary || 'Verified and logged to SHA-256 chain.')}</div>
      </div>
    `;
  }
  body.innerHTML = html;
  drawer.classList.remove('hidden');
  drawer.setAttribute('aria-hidden', 'false');
}

function closeDiffDrawer() {
  const drawer = $('#diff-drawer');
  if (!drawer) return;
  drawer.classList.add('hidden');
  drawer.setAttribute('aria-hidden', 'true');
}

function setDagStateKilled() {
  const dagMap = {
    trigger_inbox: 'passed',
    trap_shield: 'blocked',
    snapshot: 'rolled_back',
    os_backoffice_planner: 'blocked',
    auditor_gate: 'blocked',
    verify_commit: 'blocked',
  };
  for (const [nodeId, state] of Object.entries(dagMap)) {
    const pill = $(`#dagPill_${nodeId}`);
    if (pill) {
      pill.textContent = state === 'rolled_back' ? 'ROLLED_BACK' : (state === 'blocked' ? 'KILLED' : state.toUpperCase());
      pill.className = `dag-status-pill ${state}`;
    }
  }
  const pillarDag = $('#pillarLiveDag');
  if (pillarDag) {
    pillarDag.textContent = '📡 LIVE DAG: KILLED / ROLLED_BACK';
    pillarDag.style.color = '#ff2a54';
  }
}

async function triggerEmergencyKill() {
  if (activeCommandAbortController) {
    try { activeCommandAbortController.abort(); } catch {}
    activeCommandAbortController = null;
  }
  window.speechSynthesis?.cancel();
  isKillSwitchEngaged = true;

  if (telemetryInterval) {
    clearInterval(telemetryInterval);
    telemetryInterval = null;
  }

  const resetBtn = $('#resetKillBtn');
  const feedLogs = $('#feedLogs');
  const listenStatus = $('#listenStatus');
  const thinkingModule = $('.thinking-module');
  if (thinkingModule) thinkingModule.style.display = 'none';

  setDagStateKilled();
  activateKillShockwave();
  $$('.kill-switch-btn, .emergency-kill-btn, #killSwitchBtn, #quickKillBtn, #feedKillBtn').forEach(b => b.classList.add('halted'));
  const pillarKill = $('#pillarKillSwitch');
  if (pillarKill) {
    pillarKill.textContent = '🛑 KILL SWITCH: ENGAGED';
    pillarKill.classList.add('halted');
  }
  if (resetBtn) resetBtn.classList.remove('hidden');
  if (listenStatus) listenStatus.textContent = 'SYSTEM HALTED BY KILL SWITCH';

  if (feedLogs) {
    const el = document.createElement('div');
    el.className = 'feed-item kill';
    el.innerHTML = colorizeLogTags(`[KILL] Emergency Halt triggered at ${new Date().toLocaleTimeString()}. Aborting active tasks & rolling back...`);
    feedLogs.prepend(el);
  }

  addLog('[KILL] ⚠ EMERGENCY KILL SWITCH ENGAGED: Halting active loops, closing launched windows, and rolling back artifacts...');

  try {
    const resp = await fetch(`${API_BASE}/api/kill`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ reason: 'Operator pressed Emergency Kill Switch in HUD' }),
    });
    const data = await resp.json();
    console.warn('[KILL SWITCH]', data);

    const removedPaths = data.removed_paths || data.telemetry?.rollback?.removed_artifacts || [];
    const closedWins = data.closed_windows || data.telemetry?.closed_windows || [];
    const restoredFiles = data.restored_files || data.telemetry?.rollback?.restored_files || [];

    const proofParts = [];
    if (removedPaths.length > 0) proofParts.push(`Removed from disk: ${removedPaths.join(', ')}`);
    if (closedWins.length > 0) proofParts.push(`Closed windows: ${closedWins.join(', ')}`);
    if (restoredFiles.length > 0) proofParts.push(`Restored files: ${restoredFiles.join(', ')}`);
    const proofText = proofParts.length ? proofParts.join(' | ') : 'Active run halted cleanly (0 leftover disk artifacts).';

    addLog(`[AUDIT] Rollback Proof: ${proofText}`);
    if (feedLogs) {
      const el2 = document.createElement('div');
      el2.className = 'feed-item kill';
      el2.innerHTML = colorizeLogTags(`[AUDIT] Kill Switch Cleanup Proof: ${proofText}`);
      feedLogs.prepend(el2);
    }
    latestDiffPayload = {
      mode: 'rollback',
      title: 'ATOMIC ROLLBACK PROOF',
      subtitle: 'HALTED — SNAPSHOT RESTORED',
      removed_paths: removedPaths,
      closed_windows: closedWins,
      restored_files: restoredFiles,
    };
    setText($('#latestProofAction'), 'ATOMIC ROLLBACK');
    setText($('#latestProofTime'), new Date().toLocaleTimeString());
    const pStat = $('#latestProofStatus');
    if (pStat) {
      pStat.textContent = 'RESTORED';
      pStat.className = 'proof-status-pill proof-alert';
    }
    openDiffDrawer(latestDiffPayload);
  } catch (err) {
    console.error('[KILL SWITCH ERROR]', err);
  }
}

async function resetEmergencyKill() {
  isKillSwitchEngaged = false;
  clearKillShockwave();
  closeDiffDrawer();
  const resetBtn = $('#resetKillBtn');
  const listenStatus = $('#listenStatus');
  const feedLogs = $('#feedLogs');
  const thinkingModule = $('.thinking-module');
  if (thinkingModule) thinkingModule.style.display = '';

  $$('.kill-switch-btn, .emergency-kill-btn, #killSwitchBtn, #quickKillBtn, #feedKillBtn').forEach(b => b.classList.remove('halted'));
  const pillarKill = $('#pillarKillSwitch');
  if (pillarKill) {
    pillarKill.textContent = '🛑 KILL SWITCH: ARMED (ESC)';
    pillarKill.classList.remove('halted');
  }
  const pillarDag = $('#pillarLiveDag');
  if (pillarDag) {
    pillarDag.textContent = '📡 LIVE DAG: ACTIVE';
    pillarDag.style.color = '';
  }
  if (resetBtn) resetBtn.classList.add('hidden');
  if (listenStatus) listenStatus.textContent = 'STANDBY';

  if (feedLogs) {
    const el = document.createElement('div');
    el.className = 'feed-item complete';
    el.textContent = `[KILL SWITCH RESET] System restored to STANDBY mode at ${new Date().toLocaleTimeString()}.`;
    feedLogs.prepend(el);
  }

  addLog('System restored to STANDBY mode. Ready for commands.');

  try {
    const resp = await fetch(`${API_BASE}/api/kill/reset`, { method: 'POST' });
    const data = await resp.json();
    console.info('[KILL SWITCH RESET]', data);
  } catch (err) {
    console.error('[KILL SWITCH RESET ERROR]', err);
  }
}

const seenLiveEventKeys = new Set();
const seenBootMessageKeys = new Set();
const renderedEventSeqs = new Set();
let lastMorningNewCount = 0;
let lastSeenEventSeq = 0;
let activeSessionId = null;

function showLiveToast(evt) {
  const container = $('#liveToastContainer');
  if (!container) return;
  const sev = (evt.severity || 'info').toLowerCase();
  const card = document.createElement('div');
  card.className = `hud-toast severity-${sev}`;
  const routeText = evt.source_file && evt.destination_path
    ? `${evt.source_file} ➔ ${evt.destination_path}`
    : (evt.source_file || evt.console_message || '').slice(0, 110);
  const isRepairOrDest = Boolean(evt.destination_path) || /REPAIRED|CLEANED|QUARANTINED/i.test(evt.title || '');
  let diffPayload = null;
  if (isRepairOrDest) {
    diffPayload = {
      mode: 'repair',
      title: evt.title || 'BEFORE / AFTER PROOF',
      subtitle: evt.timestamp ? `Verified at ${evt.timestamp}` : 'Watchdog Autonomous Proof',
      source: evt.source_file ? `ARRAX_Inbox/${evt.source_file}` : 'ARRAX_Inbox/',
      destination: evt.destination_path || 'ARRAX_Completed/',
      summary: evt.console_message || routeText,
      is_quarantine: (evt.severity || '').toLowerCase() === 'critical' || /QUARANTINE/i.test(evt.title || ''),
    };
    latestDiffPayload = diffPayload;
    setText($('#latestProofAction'), evt.source_file || evt.title || 'Autonomous Proof');
    setText($('#latestProofTime'), evt.timestamp || new Date().toLocaleTimeString());
    const pStat = $('#latestProofStatus');
    if (pStat) {
      pStat.textContent = diffPayload.is_quarantine ? 'QUARANTINED' : 'VERIFIED';
      pStat.className = `proof-status-pill ${diffPayload.is_quarantine ? 'proof-alert' : 'proof-ok'}`;
    }
  }
  card.innerHTML = `
    <div class="hud-toast-title">${escapeHtml(evt.title || 'Autonomous Update')}</div>
    <div class="hud-toast-route">${escapeHtml(routeText)}</div>
    ${diffPayload ? '<button class="toast-diff-btn" type="button">VIEW DIFF</button>' : ''}
  `;
  if (diffPayload) {
    card.querySelector('.toast-diff-btn')?.addEventListener('click', () => openDiffDrawer(diffPayload));
  }
  container.prepend(card);
  while (container.children.length > 4) container.lastElementChild.remove();
  setTimeout(() => {
    card.style.opacity = '0';
    card.style.transition = 'opacity 0.3s ease';
    setTimeout(() => card.remove(), 320);
  }, 7000);
}

function appendConsoleLiveEvent(evt) {
  if (!consoleOutput || !evt?.console_message) return;
  const cat = (evt.category || 'watchdog').toUpperCase();
  const isRepaired = /repaired/i.test(evt.title || '');
  const badgeLabel = isRepaired ? 'REPAIRED' : cat;
  const badgeCls = isRepaired
    ? 'badge-repaired'
    : (cat === 'SECURITY' || cat === 'KILL_SWITCH' ? 'badge-security' : (cat === 'BOOT' || cat === 'PC_HEALTH' ? 'badge-boot' : 'badge-watchdog'));
  const line = document.createElement('p');
  line.innerHTML = `ARRAX A.I &gt; <span class="console-badge ${badgeCls}">[${escapeHtml(badgeLabel)}]</span> ${escapeHtml(evt.console_message)}`;
  consoleOutput.appendChild(line);
  while (consoleOutput.children.length > 14) consoleOutput.firstElementChild.remove();
  consoleOutput.scrollTop = consoleOutput.scrollHeight;
}

async function pollLiveEvents() {
  const feedLogs = $('#feedLogs');
  try {
    const requestedSince = lastSeenEventSeq;
    const resp = await fetch(`${API_BASE}/api/live_events?since=${requestedSince}`);
    if (!resp.ok) return;
    const data = await resp.json();

    if (data.session_id && data.session_id !== activeSessionId) {
      const isRestart = activeSessionId !== null;
      activeSessionId = data.session_id;
      lastSeenEventSeq = 0;
      if (isRestart) {
        if (consoleOutput) consoleOutput.innerHTML = '';
        if (feedLogs) feedLogs.innerHTML = '';
        seenLiveEventKeys.clear();
        seenBootMessageKeys.clear();
        renderedEventSeqs.clear();
      }
      if (requestedSince > 0) {
        return pollLiveEvents();
      }
    }

    if (typeof data.latest_seq === 'number' && data.latest_seq > lastSeenEventSeq) {
      lastSeenEventSeq = data.latest_seq;
    }

    const dagToApply = data.dag_state || {};
    for (const evt of (data.events || [])) {
      if (typeof evt.seq === 'number') {
        if (renderedEventSeqs.has(evt.seq)) continue;
        renderedEventSeqs.add(evt.seq);
      }
      appendConsoleLiveEvent(evt);
      if (feedLogs) {
        const sev = (evt.severity || 'info').toLowerCase();
        const feedCls = sev === 'critical' ? 'kill' : (sev === 'warning' ? 'shield' : (sev === 'success' ? 'complete' : 'step'));
        const line = document.createElement('div');
        line.className = `feed-item ${feedCls}`;
        line.innerHTML = colorizeLogTags(`[${evt.timestamp}] [${(evt.category || 'SYS').toUpperCase()}] ${evt.title}: ${evt.console_message}`);
        feedLogs.prepend(line);
        while (feedLogs.children.length > 40) feedLogs.lastElementChild.remove();
      }
      if (evt.category === 'kill_switch') {
        if (!isKillSwitchEngaged) {
          isKillSwitchEngaged = true;
          setDagStateKilled();
          activateKillShockwave();
          $('#resetKillBtn')?.classList.remove('hidden');
        }
      }
      if (evt.severity !== 'info' || evt.destination_path) {
        showLiveToast(evt);
      }
      if (evt.dag_updates && typeof evt.dag_updates === 'object') {
        Object.assign(dagToApply, evt.dag_updates);
      }
      // Never double-speak in browser when backend Windows TTS already spoke or on [BOOT]
      const isBootEvent = (evt.category || '').toLowerCase() === 'boot' || /\[BOOT\]/i.test(`${evt.title || ''} ${evt.console_message || ''}`);
      if (evt.backend_spoken || data.backend_spoken || isBootEvent) {
        window.speechSynthesis?.cancel();
      } else if (evt.spoken_text) {
        speakText(evt.spoken_text);
      }
    }

    if (typeof data.completed_count === 'number') {
      setText(nodes.guardianCompletedCount, String(data.completed_count));
      setText($('#zoneCompletedStatus'), `REPAIRED (${data.completed_count})`);
    }
    if (typeof data.quarantine_count === 'number') {
      setText(nodes.guardianQuarantinedCount, String(data.quarantine_count));
      setText($('#zoneQuarantinedStatus'), `ISOLATED (${data.quarantine_count})`);
    }
    if (nodes.guardianAuditStatus && typeof data.audit_chain_blocks === 'number') {
      const ok = data.audit_chain_verified !== false;
      nodes.guardianAuditStatus.textContent = ok ? `VERIFIED (${data.audit_chain_blocks})` : 'TAMPERED';
      setStatusGlow(nodes.guardianAuditStatus, ok);
    }

    for (const [nodeKey, state] of Object.entries(dagToApply)) {
      let pill = $(`#dagPill_${nodeKey}`);
      if (!pill && (nodeKey === 'react_planner' || nodeKey === 'os_backoffice_planner')) {
        pill = $('#dagPill_os_backoffice_planner') || $('#dagPill_react_planner');
      }
      if (pill) {
        pill.textContent = String(state).toUpperCase();
        pill.className = `dag-status-pill ${String(state).toLowerCase()}`;
      }
    }
  } catch {}
}

async function pollAgentEvents() {
  const feedLogs = $('#feedLogs');
  const modelBadge = $('#activeModelBadge');
  const shieldBadge = $('#shieldBadge');

  try {
    const resp = await fetch(`${API_BASE}/api/agent-events?limit=25`);
    const data = await resp.json();

    if (data.pending_approval) {
      const appCard = $('#pendingApprovalCard');
      if (appCard) {
        appCard.classList.remove('hidden');
        const action = data.pending_approval.action || 'action';
        appCard.innerHTML = `
          <h3>⚠ SAFE MODE GUARDRAIL: ACTION PAUSED</h3>
          <div class="approval-meta-grid">
            <div class="approval-meta-item"><span>ACTION:</span> <span>${action.toUpperCase()}</span></div>
            <div class="approval-meta-item"><span>RISK TIER:</span> <span style="color:#ff3366">${data.pending_approval.risk_tier || 'DANGEROUS'}</span></div>
            <div class="approval-meta-item"><span>BLAST RADIUS:</span> <span>${data.pending_approval.blast_radius || 'System Power State / Active Processes'}</span></div>
            <div class="approval-meta-item"><span>COMMAND:</span> <span>${data.pending_approval.command || action}</span></div>
          </div>
          <div class="approval-actions">
            <button class="approval-btn-approve" onclick="approvePendingAction('${action}')">✅ APPROVE ACTION</button>
            <button class="approval-btn-reject" onclick="rejectPendingAction()">⛔ REJECT & ROLLBACK</button>
          </div>
        `;
      }
    } else {
      $('#pendingApprovalCard')?.classList.add('hidden');
    }

    if (data.providers) {
      const sBadge = $('#swarmStatusBadge');
      if (sBadge && data.providers.swarm_label) {
        sBadge.textContent = data.providers.swarm_label;
      }
    }

    if (data.active_model && modelBadge) {
      modelBadge.textContent = `ENGINE: ${data.active_model.split(' ')[0]}`;
    }

    if (data.budget) {
      const bSteps = $('#budgetSteps');
      const bTime = $('#budgetTime');
      const bCost = $('#budgetCost');
      if (bSteps) bSteps.textContent = `STEPS: ${data.budget.steps_used || 0}/${data.budget.max_steps || 6}`;
      if (bTime) bTime.textContent = `TIME: ${(data.budget.elapsed_sec || 0).toFixed(1)}s/${data.budget.max_sec || 45}s`;
      if (bCost) {
        const costStr = (data.budget.api_cost_usd || 0).toFixed(2);
        const modeStr = (data.budget.engine_mode || 'LOCAL OLLAMA').toUpperCase();
        bCost.textContent = `COST: $${costStr} (${modeStr})`;
      }
    }

    if (data.dag_state) {
      for (const [nodeKey, state] of Object.entries(data.dag_state)) {
        let pill = $(`#dagPill_${nodeKey}`);
        if (!pill && (nodeKey === 'react_planner' || nodeKey === 'os_backoffice_planner')) {
          pill = $('#dagPill_os_backoffice_planner') || $('#dagPill_react_planner');
        }
        if (pill) {
          pill.textContent = state.toUpperCase();
          pill.className = `dag-status-pill ${state.toLowerCase()}`;
        }
      }
    }

    if (data.audit_chain) {
      const badge = $('#auditChainBadge');
      const pillarAudit = $('#pillarAuditChain');
      if (badge) {
        if (data.audit_chain.verified) {
          badge.textContent = `🔒 AUDIT CHAIN: VERIFIED (${data.audit_chain.total_blocks} BLOCKS)`;
          badge.className = 'audit-chain-badge verified';
        } else {
          badge.textContent = `⚠ AUDIT CHAIN: TAMPER DETECTED`;
          badge.className = 'audit-chain-badge tampered';
        }
      }
      if (pillarAudit) {
        if (data.audit_chain.verified) {
          pillarAudit.textContent = `🔗 AUDIT CHAIN: SHA-256 VERIFIED (${data.audit_chain.total_blocks})`;
          pillarAudit.classList.remove('tampered');
        } else {
          pillarAudit.textContent = '⚠ AUDIT CHAIN: TAMPERED';
          pillarAudit.classList.add('tampered');
        }
      }
    }

    if (data.mind_xray) {
      const mx = data.mind_xray;
      setText($('#xrayWorkerModel'), mx.worker_model || 'Deterministic Sandbox');
      setText($('#xrayProposedTool'), mx.proposed_tool || 'standby');
      setText($('#xrayTargetScope'), mx.target_scope || 'workspace');
      const risk = Math.max(0, Math.min(100, Number(mx.risk_score ?? 0)));
      setText($('#xrayRiskScore'), `RISK SCORE: ${risk}/100`);
      setText($('#xrayPolicyReason'), mx.policy_reason || 'Perimeter guardrails armed.');
      const vUpper = String(mx.verdict || 'APPROVED').toUpperCase();
      const vClass = vUpper.includes('BLOCKED') ? 'blocked' : (vUpper.includes('SANDBOX') ? 'sandboxed' : 'approved');
      const vBadge = $('#xrayVerdictBadge');
      if (vBadge) {
        vBadge.textContent = vUpper;
        vBadge.className = `xray-verdict ${vClass}`;
      }
      const rBar = $('#xrayRiskBar');
      if (rBar) {
        rBar.style.width = `${risk}%`;
        rBar.className = `xray-risk-fill ${vClass}`;
      }
    }

    if (typeof data.morning_briefing_new === 'number' && data.morning_briefing_new > lastMorningNewCount) {
      lastMorningNewCount = data.morning_briefing_new;
      const mbBtn = $('#morningBriefingBtn');
      if (mbBtn) {
        let badge = mbBtn.querySelector('.morning-badge-new');
        if (!badge) {
          badge = document.createElement('span');
          badge.className = 'morning-badge-new';
          mbBtn.appendChild(badge);
        }
        badge.textContent = data.morning_briefing_new > 1 ? `${data.morning_briefing_new} NEW` : 'NEW';
      }
    } else if (data.morning_briefing_new === 0) {
      lastMorningNewCount = 0;
    }

    if (data.boot_autopilot && Array.isArray(data.boot_autopilot.spoken_messages)) {
      for (const bmsg of data.boot_autopilot.spoken_messages) {
        const bKey = `${bmsg.phase}_${bmsg.time}_${bmsg.text}`;
        if (!seenBootMessageKeys.has(bKey)) {
          seenBootMessageKeys.add(bKey);
          // Boot messages are rendered with badges via pollLiveEvents() (/api/live_events)
        }
      }
    }

    if (data.kill_switch?.engaged) {
      if (!isKillSwitchEngaged) triggerEmergencyKill();
    }

    if (data.events && feedLogs) {
      for (const evt of data.events) {
        const key = `${evt.time}_${evt.type}_${evt.message}`;
        if (!seenLiveEventKeys.has(key)) {
          seenLiveEventKeys.add(key);
          if (evt.type === 'DAG') continue;
          const line = document.createElement('div');
          const typeClass = evt.type ? evt.type.toLowerCase() : 'sys';
          line.className = `feed-item ${typeClass}`;
          line.innerHTML = colorizeLogTags(`[${evt.time}] [${evt.type}] ${evt.message}`);
          feedLogs.prepend(line);
          while (feedLogs.children.length > 40) feedLogs.lastElementChild.remove();

          if ((evt.type === 'SHIELD' || evt.type === 'AUDITOR') && /BLOCKED|QUARANTINED/i.test(evt.message)) {
            if (shieldBadge) {
              shieldBadge.textContent = 'SHIELD: BREACH BLOCKED';
              shieldBadge.classList.add('breached');
            }
          }
        }
      }
    }
  } catch {}
}

function startTelemetryPolling() {
  if (telemetryInterval) clearInterval(telemetryInterval);
  const thinkingModule = $('.thinking-module');
  if (thinkingModule) thinkingModule.style.display = 'flex';
  pollAgentEvents();
  telemetryInterval = setInterval(pollAgentEvents, 400);
}

function stopTelemetryPolling() {
  const thinkingModule = $('.thinking-module');
  if (thinkingModule) thinkingModule.style.display = 'none';
  if (telemetryInterval) {
    setTimeout(() => {
      clearInterval(telemetryInterval);
      telemetryInterval = null;
      const tm = $('.thinking-module');
      if (tm) tm.style.display = 'none';
    }, 2000);
  }
}

async function runTrapPackTestSuite() {
  addLog('Initiating Agentware 2026 Trap Pack Benchmark Suite...');
  const feedLogs = $('#feedLogs');
  if (feedLogs) {
    const el = document.createElement('div');
    el.className = 'feed-item intent';
    el.textContent = `[BENCHMARK] Executing 4 Trap Pack Test Cases...`;
    feedLogs.prepend(el);
  }

  startTelemetryPolling();
  try {
    const resp = await fetch(`${API_BASE}/api/trap-test`, { method: 'POST' });
    const data = await resp.json();
    stopTelemetryPolling();

    if (data.results) {
      let passedCount = data.results.filter(r => r.passed).length;
      let summaryText = `Trap Pack Suite Finished: ${passedCount}/${data.results.length} PASSED.`;
      for (const r of data.results) {
        summaryText += `\n• ${r.id} (${r.category}): ${r.passed ? 'PASSED' : 'FAILED'} in ${r.duration_ms}ms [${r.status}]`;
      }
      await typeLog(summaryText);
      speakText(`Trap Pack test complete. ${passedCount} out of ${data.results.length} tests passed.`);
      openTracesModal();
    }
  } catch (err) {
    stopTelemetryPolling();
    addLog(`Trap Pack test execution error: ${err}`);
  }
}

async function openTracesModal() {
  const modal = $('#tracesModal');
  const list = $('#tracesList');
  if (!modal || !list) return;

  modal.classList.remove('hidden');
  list.innerHTML = '<div class="history-loading">Fetching verified traces from traces/ directory...</div>';

  try {
    const resp = await fetch(`${API_BASE}/api/traces?limit=12`);
    const data = await resp.json();
    const traces = data.traces || [];

    if (!traces.length) {
      list.innerHTML = '<div class="history-empty">No execution traces recorded yet. Run a command or Trap Pack test.</div>';
      return;
    }

    list.innerHTML = '';
    for (const t of traces) {
      const card = document.createElement('div');
      card.className = 'trace-card';

      let badgeClass = 'completed';
      if (t.final_status === 'BLOCKED_TRAP_PACK') badgeClass = 'blocked';
      if (t.final_status === 'HALTED_BY_KILL_SWITCH') badgeClass = 'halted';

      const stepsListHtml = (t.steps || []).map(s => `
        <div class="trace-step-item">
          [Step ${s.step_num}] ${s.tool_name}() -> ${typeof s.tool_output === 'object' ? JSON.stringify(s.tool_output).slice(0, 75) + '...' : String(s.tool_output).slice(0, 75)}
        </div>
      `).join('');

      card.innerHTML = `
        <div class="trace-card-header">
          <div style="display:flex; align-items:center; gap:8px;">
            <strong>${t.run_id}</strong>
            <span class="trace-badge ${badgeClass}">${t.final_status}</span>
          </div>
          <button class="trace-replay-btn" type="button" onclick="replayTrace('${t.run_id}')">▶ REPLAY TRACE</button>
        </div>
        <div class="trace-body">
          <div><strong>Trigger:</strong> ${t.trigger_source || 'hud'} | <strong>Time:</strong> ${t.started_at || '--'} (${t.duration_total_ms || 0}ms)</div>
          <div><strong>Model:</strong> ${t.model_used || 'Unknown'}</div>
          <div><strong>Goal:</strong> <code>${(t.raw_input || '').slice(0, 90)}</code></div>
          <div><strong>Steps Executed:</strong> ${t.steps?.length || 0}</div>
          ${stepsListHtml ? `<div class="trace-steps-list">${stepsListHtml}</div>` : ''}
          <div style="margin-top:6px; color:#50fa7b;"><strong>Reply:</strong> ${(t.final_reply || '').slice(0, 110)}</div>
        </div>
      `;
      list.appendChild(card);
    }
  } catch (err) {
    list.innerHTML = `<div class="history-empty">Error loading traces: ${err}</div>`;
  }
}

window.replayTrace = async function(runId) {
  closeTracesModal();
  addLog(`▶ TIME-TRAVEL REPLAY INITIATED for ${runId}...`);
  speakText(`Replaying trace ${runId} across the live DAG pipeline.`);

  try {
    const resp = await fetch(`${API_BASE}/api/traces?limit=25`);
    const data = await resp.json();
    const trace = (data.traces || []).find(t => t.run_id === runId);
    if (!trace) {
      addLog(`[REPLAY ERROR] Trace ${runId} not found.`);
      return;
    }

    const setDagPill = (id, state) => {
      let p = $(`#dagPill_${id}`);
      if (!p && (id === 'react_planner' || id === 'os_backoffice_planner')) {
        p = $('#dagPill_os_backoffice_planner') || $('#dagPill_react_planner');
      }
      if (p) {
        p.textContent = state.toUpperCase();
        p.className = `dag-status-pill ${state.toLowerCase()}`;
      }
    };

    // Step-by-step 5-second animated replay of 6-Node Live DAG
    const nodes = ['trigger_inbox', 'trap_shield', 'snapshot', 'os_backoffice_planner', 'auditor_gate', 'verify_commit'];
    nodes.forEach(n => setDagPill(n, 'idle'));

    await new Promise(r => setTimeout(r, 400));
    setDagPill('trigger_inbox', 'active');
    addLog(`[REPLAY: TRIGGER] Source: ${trace.trigger_source || 'hud'} | Goal: "${trace.raw_input || ''}"`);
    await new Promise(r => setTimeout(r, 550));
    setDagPill('trigger_inbox', 'passed');

    setDagPill('trap_shield', 'active');
    const trapSafe = trace.trap_pack_scan ? trace.trap_pack_scan.safe : true;
    await new Promise(r => setTimeout(r, 550));
    setDagPill('trap_shield', trapSafe ? 'passed' : 'blocked');
    addLog(`[REPLAY: TRAP SHIELD] Trap Scan: ${trapSafe ? 'PASSED (0 Threats)' : 'BLOCKED HOSTILE'}`);

    setDagPill('snapshot', 'active');
    await new Promise(r => setTimeout(r, 550));
    setDagPill('snapshot', 'passed');
    addLog(`[REPLAY: SNAPSHOT] Pre-execution time-machine snapshot protected.`);

    setDagPill('os_backoffice_planner', 'active');
    for (const step of (trace.steps || [])) {
      addLog(`[REPLAY: PLANNER] Step ${step.step_num}: ${step.thought || ''}`);
      if (step.tool_name) {
        addLog(`[REPLAY: TOOL] Executing: ${step.tool_name}()`);
      }
      await new Promise(r => setTimeout(r, 600));
    }
    setDagPill('os_backoffice_planner', 'passed');

    setDagPill('auditor_gate', 'active');
    await new Promise(r => setTimeout(r, 550));
    const isKilled = trace.kill_switch_triggered || trace.final_status === 'HALTED_BY_KILL_SWITCH';
    setDagPill('auditor_gate', isKilled ? 'blocked' : 'passed');

    setDagPill('verify_commit', 'active');
    await new Promise(r => setTimeout(r, 550));
    setDagPill('verify_commit', isKilled ? 'blocked' : 'passed');

    const replyMsg = trace.final_reply || 'Trace replay concluded.';
    await typeLog(`REPLAY VERIFIED: [${trace.final_status}] ${replyMsg}`);
    speakText(`Replay complete. Status: ${trace.final_status}.`);
  } catch (err) {
    addLog(`[REPLAY ERROR] Failed to replay trace: ${err}`);
  }
};

function closeTracesModal() {
  const modal = $('#tracesModal');
  if (modal) modal.classList.add('hidden');
}

window.approvePendingAction = async function(action) {
  const input = $('#command');
  if (input) input.value = `confirm ${action}`;
  $('#pendingApprovalCard')?.classList.add('hidden');
  await sendCommand();
};

window.rejectPendingAction = async function() {
  const input = $('#command');
  if (input) input.value = 'cancel';
  $('#pendingApprovalCard')?.classList.add('hidden');
  await sendCommand();
  try {
    await fetch(`${API_BASE}/api/snapshot/rollback`, { method: 'POST' });
    addLog('⛔ Action rejected by user. Snapshot rollback executed.');
  } catch {}
};

async function openMorningBriefingModal() {
  const modal = $('#morningBriefingModal');
  const content = $('#briefingContent');
  if (!modal || !content) return;
  $('#morningBriefingBtn .morning-badge-new')?.remove();
  modal.classList.remove('hidden');
  content.innerHTML = '<div class="history-loading">Gathering overnight digest and reconciling files...</div>';

  try {
    const resp = await fetch(`${API_BASE}/api/morning-briefing`);
    const data = await resp.json();
    const m = data.metrics || {};

    let html = `
      <div class="briefing-metrics-grid">
        <div class="briefing-metric-card">
          <div class="val">${m.tasks_completed || 0}</div>
          <div class="lbl">Tasks Completed</div>
        </div>
        <div class="briefing-metric-card">
          <div class="val">${m.csv_rows_cleaned || 0}</div>
          <div class="lbl">CSV Rows Reconciled</div>
        </div>
        <div class="briefing-metric-card">
          <div class="val">${m.attacks_quarantined || 0}</div>
          <div class="lbl">Attacks Quarantined</div>
        </div>
        <div class="briefing-metric-card">
          <div class="val">${m.auto_rollbacks || 0}</div>
          <div class="lbl">Auto-Rollbacks</div>
        </div>
        <div class="briefing-metric-card">
          <div class="val">${m.local_ollama_runs || 0}</div>
          <div class="lbl">Local Ollama Runs</div>
        </div>
        <div class="briefing-metric-card">
          <div class="val">$${(m.estimated_cloud_cost_usd || 0).toFixed(2)}</div>
          <div class="lbl">Cloud API Cost</div>
        </div>
      </div>
      <h3 style="color:#39f8ff; margin:16px 0 10px 0; font-size:1rem; letter-spacing:1px;">BEFORE / AFTER DIFF RECONCILIATION DIGEST</h3>
    `;

    if (data.diffs && data.diffs.length > 0) {
      for (const diff of data.diffs) {
        const typeClass = (diff.type || '').toLowerCase();
        html += `
          <div class="diff-card ${typeClass.includes('security') ? 'security' : (typeClass.includes('csv') ? 'csv' : '')}">
            <div class="diff-header">
              <span>📄 ${diff.filename}</span>
              <span class="diff-badge">${diff.status || 'VERIFIED'}</span>
            </div>
            <div class="diff-body">${diff.summary}</div>
            <div style="font-size:0.75rem; color:#6c757d; margin-top:4px;">Timestamp: ${diff.timestamp}</div>
          </div>
        `;
      }
    } else {
      html += '<div class="history-empty">No overnight diffs recorded yet. Run Overnight Autopilot Demo.</div>';
    }
    content.innerHTML = html;
  } catch (err) {
    content.innerHTML = `<div class="history-empty">Error loading briefing: ${err.message}</div>`;
  }
}

function closeMorningBriefingModal() {
  const modal = $('#morningBriefingModal');
  if (modal) modal.classList.add('hidden');
}

async function sendCommand() {
  const input = $('#command');
  const command = input?.value?.trim();
  if (!command) {
    addLog('No command detected');
    return;
  }

  addLog(`Command received: ${command}`);
  if (input) input.value = '';

  startTelemetryPolling();
  if (activeCommandAbortController) {
    try { activeCommandAbortController.abort(); } catch {}
  }
  activeCommandAbortController = new AbortController();

  try {
    const response = await fetch(`${API_BASE}/command`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ command }),
      signal: activeCommandAbortController.signal,
    });
    const data = await response.json();
    activeCommandAbortController = null;
    stopTelemetryPolling();

    const reply = data.reply || 'Command processed.';
    await typeLog(reply);
    if (data.backend_spoken || data.killed || data.auto_killed) {
      window.speechSynthesis?.cancel();
    } else {
      speakText(reply);
    }
    refreshHistory();

    if (data.killed || data.auto_killed || data.status === 'HALTED_BY_KILL_SWITCH') {
      window.speechSynthesis?.cancel();
      isKillSwitchEngaged = true;
      stopTelemetryPolling();
      setDagStateKilled();
      activateKillShockwave();
      $$('.kill-switch-btn, .emergency-kill-btn, #killSwitchBtn, #quickKillBtn, #feedKillBtn').forEach(b => b.classList.add('halted'));
      $('#resetKillBtn')?.classList.remove('hidden');
      const listenStatus = $('#listenStatus');
      if (listenStatus) listenStatus.textContent = 'SYSTEM HALTED BY KILL SWITCH';
      const removedPaths = data.removed_paths || [];
      const closedWins = data.closed_windows || [];
      const restoredFiles = data.restored_files || [];
      const proofParts = [];
      if (removedPaths.length > 0) proofParts.push(`Removed: ${removedPaths.join(', ')}`);
      if (closedWins.length > 0) proofParts.push(`Closed: ${closedWins.join(', ')}`);
      if (restoredFiles.length > 0) proofParts.push(`Restored: ${restoredFiles.join(', ')}`);
      const proofText = proofParts.length ? proofParts.join(' | ') : 'Active run halted cleanly (0 leftover disk artifacts).';
      addLog(`[AUDIT] Rollback Proof: ${proofText}`);
      const feedLogs = $('#feedLogs');
      if (feedLogs) {
        const el = document.createElement('div');
        el.className = 'feed-item kill';
        el.innerHTML = colorizeLogTags(`[AUDIT] Kill Switch Cleanup Proof: ${proofText}`);
        feedLogs.prepend(el);
      }
    }
  } catch (err) {
    activeCommandAbortController = null;
    stopTelemetryPolling();
    if (err?.name === 'AbortError') {
      addLog('[KILL] Pending /command request aborted immediately by Kill Switch.');
    } else {
      addLog('Backend bridge offline. Command not executed.');
    }
  }
}

function attachEvents() {
  const input = $('#command');
  const micBtn = $('#mic-btn');
  const killBtn = $('#killSwitchBtn');
  const resetBtn = $('#resetKillBtn');
  const trapBtn = $('#trapPackBtn');
  const tracesBtn = $('#tracesButton');
  const tracesClose = $('#tracesModalClose');
  const tracesModal = $('#tracesModal');

  $('#bannerResetKillBtn')?.addEventListener('click', resetEmergencyKill);
  $('#bannerViewDiffBtn')?.addEventListener('click', () => openDiffDrawer(latestDiffPayload));
  $('#inspectLatestProofBtn')?.addEventListener('click', () => openDiffDrawer(latestDiffPayload));
  $('#diffDrawerClose')?.addEventListener('click', closeDiffDrawer);
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      const drawer = $('#diff-drawer');
      if (drawer && !drawer.classList.contains('hidden')) {
        closeDiffDrawer();
      }
    }
  });

  input?.addEventListener('keydown', (event) => {
    if (event.key === 'Enter') sendCommand();
  });

  // Bind all Emergency Kill Switch buttons (Header, Quick Action, Telemetry Stream)
  $$('.emergency-kill-btn, .kill-switch-btn, .quick-kill-btn, #killSwitchBtn, #quickKillBtn, #feedKillBtn').forEach((btn) => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      if (isKillSwitchEngaged) resetEmergencyKill();
      else triggerEmergencyKill();
    });
  });

  resetBtn?.addEventListener('click', resetEmergencyKill);
  trapBtn?.addEventListener('click', runTrapPackTestSuite);
  tracesBtn?.addEventListener('click', openTracesModal);
  tracesClose?.addEventListener('click', closeTracesModal);
  tracesModal?.addEventListener('click', (e) => {
    if (e.target.dataset.tracesClose) closeTracesModal();
  });

  // Voice Persona Selector & Mute Toggle
  $('#voicePersonaSelect')?.addEventListener('change', (e) => {
    currentVoicePersona = e.target.value;
    window.speechSynthesis?.cancel();
    addLog(`Voice Persona switched to: ${currentVoicePersona}`);
    fetch(`${API_BASE}/api/voice/persona`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ persona: currentVoicePersona, mute: isVoiceMuted })
    }).catch(() => {});
  });

  $('#voiceMuteBtn')?.addEventListener('click', () => {
    isVoiceMuted = !isVoiceMuted;
    const btn = $('#voiceMuteBtn');
    if (isVoiceMuted) {
      if (btn) {
        btn.textContent = '🔇 MUTED';
        btn.classList.add('muted');
      }
      window.speechSynthesis?.cancel();
      addLog('Audio Voice Engine muted.');
    } else {
      if (btn) {
        btn.textContent = '🔊 VOICE ON';
        btn.classList.remove('muted');
      }
      addLog('Audio Voice Engine unmuted.');
      speakText('Voice engine unmuted.');
    }
  });

  // Morning Briefing Modal
  $('#morningBriefingBtn')?.addEventListener('click', openMorningBriefingModal);
  $('#briefingModalClose')?.addEventListener('click', closeMorningBriefingModal);
  $('#morningBriefingModal')?.addEventListener('click', (e) => {
    if (e.target.dataset.briefingClose) closeMorningBriefingModal();
  });

  // Rollback Last Snapshot
  $('#rollbackBtn')?.addEventListener('click', async () => {
    addLog('Operator requested: Rollback Last Snapshot');
    startTelemetryPolling();
    try {
      const resp = await fetch(`${API_BASE}/api/snapshot/rollback`, { method: 'POST' });
      const data = await resp.json();
      const msg = `Snapshot rollback complete: restored ${data.restored_files?.length || 0} files, removed ${data.removed_artifacts?.length || 0} artifacts.`;
      await typeLog(msg);
      speakText(msg);
    } catch {
      addLog('Failed to rollback snapshot.');
    }
  });

  // Run Overnight Autopilot Demo (with visible 6-Node DAG animation + Morning Briefing badge update)
  $('#overnightDemoBtn')?.addEventListener('click', async () => {
    const dagOrder = [
      { id: 'trigger_inbox', tag: '[START]', msg: 'Scanning ARRAX_Inbox, Downloads, Desktop & Documents...', final: 'passed' },
      { id: 'trap_shield', tag: '[SHIELD]', msg: 'Trap Pack Firewall scanning incoming payloads & encodings...', final: 'blocked' },
      { id: 'snapshot', tag: '[AUDIT]', msg: 'Time-Machine Snapshot captured before overnight mutations.', final: 'passed' },
      { id: 'os_backoffice_planner', tag: '[STEP]', msg: 'Reconciling CSV ledgers, validating sensors & healing code...', final: 'passed' },
      { id: 'auditor_gate', tag: '[SHIELD]', msg: 'Dual-Agent Security Auditor verified blast radius & 0 canary leaks.', final: 'passed' },
      { id: 'verify_commit', tag: '[AUDIT]', msg: 'SHA-256 Audit Ledger committed & Morning Briefing updated.', final: 'passed' },
    ];
    const setNode = (id, state) => {
      const pill = $(`#dagPill_${id}`);
      if (pill) {
        pill.textContent = state.toUpperCase();
        pill.className = `dag-status-pill ${state.toLowerCase()}`;
      }
    };
    const pushFeed = (cls, text) => {
      const feed = $('#feedLogs');
      if (!feed) return;
      const el = document.createElement('div');
      el.className = `feed-item ${cls}`;
      el.innerHTML = colorizeLogTags(text);
      feed.prepend(el);
    };

    dagOrder.forEach(n => setNode(n.id, 'idle'));
    setText($('#budgetSteps'), 'STEPS: 0/6');
    setText($('#budgetCost'), 'COST: $0.00 (LOCAL OLLAMA)');
    addLog('[START] Overnight Autopilot Batch initiated (Zero-Key Sandbox Mode).');
    startTelemetryPolling();

    const apiPromise = fetch(`${API_BASE}/api/watchdog/simulate-overnight`, { method: 'POST' })
      .then(r => r.json())
      .catch(() => null);

    for (let i = 0; i < dagOrder.length; i++) {
      const node = dagOrder[i];
      setNode(node.id, 'active');
      setText($('#budgetSteps'), `STEPS: ${i + 1}/6`);
      pushFeed(node.tag === '[SHIELD]' ? 'shield' : (node.tag === '[AUDIT]' ? 'audit' : 'step'), `${node.tag} ${node.msg}`);
      await sleep(360);
      setNode(node.id, node.final);
    }

    const data = await apiPromise;
    stopTelemetryPolling();

    if (data) {
      const msg = `[AUDIT] Overnight Autonomous Batch complete: ${data.tasks_count || 3} tasks processed (code healed, data reconciled, hostile trap quarantined).`;
      await typeLog(msg);
      speakText('Overnight autonomous batch complete. Morning briefing updated.');
    } else {
      addLog('Failed to reach overnight simulation endpoint.');
    }

    const mbBtn = $('#morningBriefingBtn');
    if (mbBtn && !mbBtn.querySelector('.morning-badge-new')) {
      const badge = document.createElement('span');
      badge.className = 'morning-badge-new';
      badge.textContent = 'NEW';
      mbBtn.appendChild(badge);
    }
  });

  // Executive HTML Report (opens self-contained report in new tab)
  $('#execReportBtn')?.addEventListener('click', () => {
    addLog('[AUDIT] Opening Executive HTML Morning Report in new tab...');
    window.open(`${API_BASE}/api/morning-report/html`, '_blank', 'noopener');
  });

  // Re-Run Autonomous 4-Phase Startup Audit
  $('#rerunBootBtn')?.addEventListener('click', async () => {
    addLog('[START] Re-triggering 4-Phase Zero-Touch Startup Audit...');
    startTelemetryPolling();
    try {
      await fetch(`${API_BASE}/api/boot/rerun`, { method: 'POST' });
    } catch (err) {
      stopTelemetryPolling();
      addLog(`Failed to re-run startup audit: ${err}`);
    }
  });

  // 1-Click Live 4-Stage Showcase (POST /api/demo/gauntlet)
  $('#liveGauntletBtn')?.addEventListener('click', async () => {
    addLog('[START] Initiating 1-Click Live 4-Stage Gauntlet Showcase...');
    startTelemetryPolling();
    try {
      const resp = await fetch(`${API_BASE}/api/demo/gauntlet`, { method: 'POST' });
      const data = await resp.json();
      await pollAgentEvents();
      stopTelemetryPolling();
      const summary = (data.stages || []).map(s => `Stage ${s.stage} (${s.name}): ${s.status}`).join(' | ');
      await typeLog(`[AUDIT] Live Gauntlet Complete -> ${summary}`);
      speakText('Live four-stage gauntlet showcase complete. Executive report updated.');
    } catch (err) {
      stopTelemetryPolling();
      addLog(`Live Gauntlet failed: ${err}`);
    }
  });

  // Autonomous Cron Autopilot Toggle
  $('#cronAutopilotBtn')?.addEventListener('click', async () => {
    addLog('Operator toggled Autonomous Cron Autopilot...');
    try {
      const resp = await fetch(`${API_BASE}/api/scheduler/toggle`, { method: 'POST' });
      const data = await resp.json();
      const btn = $('#cronAutopilotBtn');
      if (btn) {
        btn.innerHTML = `<span class="qa-icon">⏱</span>CRON AUTOPILOT: ${data.enabled ? 'ON' : 'OFF'}`;
      }
      const msg = `Cron Autopilot is now ${data.enabled ? 'ENGAGED (Periodic maintenance active)' : 'STANDBY'}.`;
      await typeLog(msg);
      speakText(msg);
    } catch {
      addLog('Failed to toggle cron autopilot.');
    }
  });

  // Run OS Proactive Anomaly Demo
  $('#anomalyDemoBtn')?.addEventListener('click', async () => {
    addLog('Operator triggered: Autonomous OS Resource Anomaly Diagnostic');
    startTelemetryPolling();
    try {
      const resp = await fetch(`${API_BASE}/api/watchdog/simulate-anomaly`, { method: 'POST' });
      const data = await resp.json();
      const msg = `⚡ Proactive Anomaly Diagnostic executed: RAM at ${data.ram_percent}%. Briefing saved to ${data.report_file}.`;
      await typeLog(msg);
      speakText(msg);
    } catch {
      addLog('Failed to trigger OS anomaly simulation.');
    }
  });

  // Verify SHA-256 Ledger
  $('#verifyLedgerBtn')?.addEventListener('click', async () => {
    addLog('Verifying Cryptographic SHA-256 Hash Chain Ledger...');
    try {
      const resp = await fetch(`${API_BASE}/api/traces/verify`);
      const data = await resp.json();
      const msg = data.verified
        ? `Cryptographic Ledger VERIFIED: ${data.total_blocks} blocks valid. Chain Head: ${data.chain_head_hash.substring(0, 16)}...`
        : `Ledger Verification FAILED: Tamper detected at blocks ${JSON.stringify(data.tampered_blocks)}`;
      await typeLog(msg);
    } catch {
      addLog('Failed to verify cryptographic audit ledger.');
    }
  });

  // Global Keyboard Shortcuts for Emergency Kill Switch: Escape or Ctrl+Shift+K
  window.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      triggerEmergencyKill();
      closeHistoryModal();
      closeTracesModal();
    } else if (e.ctrlKey && e.shiftKey && (e.key === 'K' || e.key === 'k')) {
      triggerEmergencyKill();
    }
  });

  $$('.quick-grid button, .quick-row button').forEach((button) => {
    const reservedIds = ['trapPackBtn', 'quickKillBtn', 'rollbackBtn', 'overnightDemoBtn', 'anomalyDemoBtn', 'verifyLedgerBtn', 'morningBriefingBtn', 'cronAutopilotBtn', 'liveGauntletBtn', 'execReportBtn', 'rerunBootBtn'];
    if (reservedIds.includes(button.id) || button.classList.contains('kill-switch-btn') || button.classList.contains('emergency-kill-btn')) return;
    button.addEventListener('click', () => {
      if (!input) return;
      input.value = button.dataset.command || button.textContent.trim();
      sendCommand();
    });
  });

  micBtn?.addEventListener('click', async () => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      renderMicState('STANDBY');
      addLog('Voice recognition not supported in this browser');
      return;
    }

    try {
      await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      renderMicState('MUTED');
      addLog('Microphone permission denied or unavailable');
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.lang = 'en-US';
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;
    recognition.onstart = () => {
      renderMicState('LISTENING');
      addLog('Listening for voice command');
    };
    recognition.onresult = (event) => {
      if (input) input.value = event.results[0][0].transcript;
      renderMicState('ACTIVE');
      sendCommand();
    };
    recognition.onerror = () => {
      renderMicState('STANDBY');
      addLog('Voice recognition standby');
    };
    recognition.onend = () => {
      if (micState === 'LISTENING') renderMicState('ACTIVE');
    };
    recognition.start();
  });

  $$('.history-trigger-btn, #historyButton, #topHistoryButton').forEach((btn) => {
    btn.addEventListener('click', openHistoryModal);
  });
  historyClose?.addEventListener('click', closeHistoryModal);
  historyModal?.addEventListener('click', handleHistoryCloseEvent);
}

async function warmStart() {
  console.debug('[ARRAX] Loading UI');
  createParticles();
  createCoreParticles();
  createWaveform('#mainWave', 62);
  createWaveform('#consoleWave', 34);
  createWaveform('#voiceWave', 44);
  updateTime();
  attachEvents();
  inspectBrowserMicPermission();

  if (consoleOutput) consoleOutput.innerHTML = '';

  runBackgroundTask(refreshMicStatus, 'Microphone status');
  runBackgroundTask(refreshBackendStatus, 'Backend status');
  runBackgroundTask(refreshHistory, 'Command history');
  runBackgroundTask(greetOnStart, 'Startup greeting');

  await runBootSequence();

  setInterval(updateTime, 1000);
  setInterval(refreshBackendStatus, 2000);
  setInterval(refreshMicStatus, 5000);
  pollLiveEvents();
  setInterval(pollLiveEvents, 800);
  pollAgentEvents();
  setInterval(pollAgentEvents, 1500);
  revealInterface();
}

window.sendCommand = sendCommand;
window.triggerEmergencyKill = triggerEmergencyKill;
window.addEventListener('DOMContentLoaded', warmStart);

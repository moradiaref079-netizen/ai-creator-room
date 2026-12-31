const state = {
  agents: [],
  selectedAgentId: 'competitor',
  activeTab: 'inbox', // 'inbox' | 'agent'
  autoSimulate: true,
  lastMentorVisit: 'هنوز انجام نشده',
  logs: [],
  recentlyApprovedIds: new Set(),
  lastRenderKey: ''
};

const desksGrid = document.getElementById('desksGrid');
const permissionQueue = document.getElementById('permissionQueue');
const digestList = document.getElementById('digestList');
const agentDetailBody = document.getElementById('agentDetailBody');
const agentSopBody = document.getElementById('agentSopBody');
const activityLog = document.getElementById('activityLog');
const pendingCounter = document.getElementById('pendingCounter');
const goalMonth1 = document.getElementById('goalMonth1');
const goalMonth2 = document.getElementById('goalMonth2');
const goalDaily = document.getElementById('goalDaily');
const pendingCountNum = document.getElementById('pendingCountNum');
const queueBadge = document.getElementById('queueBadge');
const allowAllBtn = document.getElementById('allowAllBtn');
const mentorUpgradeBtn = document.getElementById('mentorUpgradeBtn');
const proposeHireBtn = document.getElementById('proposeHireBtn');
const triggerRequestBtn = document.getElementById('triggerRequestBtn');
const toggleAutoBtn = document.getElementById('toggleAutoBtn');
const moreMenuBtn = document.getElementById('moreMenuBtn');
const moreDropdown = document.getElementById('moreDropdown');
const tabInbox = document.getElementById('tabInbox');
const tabOutputs = document.getElementById('tabOutputs');
const tabMessages = document.getElementById('tabMessages');
const tabLaunch = document.getElementById('tabLaunch');
const tabAgent = document.getElementById('tabAgent');
const panelInbox = document.getElementById('panelInbox');
const panelOutputs = document.getElementById('panelOutputs');
const panelMessages = document.getElementById('panelMessages');
const panelLaunch = document.getElementById('panelLaunch');
const panelAgent = document.getElementById('panelAgent');
const outputsFeed = document.getElementById('outputsFeed');
const teamChatFeed = document.getElementById('teamChatFeed');
const ownerMessageInput = document.getElementById('ownerMessageInput');
const sendOwnerMsgBtn = document.getElementById('sendOwnerMsgBtn');
const launchBlueprintBody = document.getElementById('launchBlueprintBody');
const ceoAutoCountBadge = document.getElementById('ceoAutoCountBadge');
const ownerPendingBadge = document.getElementById('ownerPendingBadge');

async function apiGet(path) {
  const res = await fetch(path, { cache: 'no-store' });
  return res.json();
}

async function apiPost(path, body = {}) {
  const res = await fetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  });
  return res.json();
}

function speakText(text) {
  if (!('speechSynthesis' in window)) return;
  window.speechSynthesis.cancel();
  const clean = (text || '').replace(/[^\u0600-\u06FFa-zA-Z0-9\s.,:!?؟،؛\n]/g, ' ');
  const utter = new SpeechSynthesisUtterance(clean);
  utter.lang = 'fa-IR';
  utter.rate = 1.02;
  const voices = window.speechSynthesis.getVoices();
  const faVoice = voices.find(v => v.lang && v.lang.toLowerCase().startsWith('fa'));
  if (faVoice) utter.voice = faVoice;
  window.speechSynthesis.speak(utter);
}

function applyServerState(data, forceRender = false) {
  const newKey = JSON.stringify({
    agents: data.agents,
    goals: data.goals,
    reelOutputs: data.reelOutputs,
    reelPipeline: data.reelPipeline,
    teamMessages: data.teamMessages,
    launchBlueprint: data.launchBlueprint,
    autoSimulate: data.autoSimulate,
    deputyAutoCount: data.deputyAutoCount
  });
  if (!forceRender && newKey === state.lastRenderKey) {
    return;
  }
  state.lastRenderKey = newKey;

  state.agents = data.agents || [];
  state.autoSimulate = Boolean(data.autoSimulate);
  state.lastMentorVisit = data.lastMentorVisit || 'هنوز انجام نشده';
  state.deputyAutoCount = data.deputyAutoCount || 0;
  state.goals = data.goals || {};
  state.launchBlueprint = data.launchBlueprint || {};
  state.reelOutputs = data.reelOutputs || [];
  state.reelPipeline = data.reelPipeline || {};
  state.teamMessages = data.teamMessages || [];
  state.logs = data.logs || [];

  if (ceoAutoCountBadge) ceoAutoCountBadge.textContent = `${state.deputyAutoCount} تایید خودکار`;
  const pendingImportant = (data.agents || []).filter(a => a.status === 'requesting').length;
  if (ownerPendingBadge) ownerPendingBadge.textContent = `${pendingImportant} تصمیم مهم`;

  if (goalMonth1 && state.goals.month1) goalMonth1.textContent = state.goals.month1;
  if (goalMonth2 && state.goals.month2) goalMonth2.textContent = state.goals.month2;
  if (goalDaily && state.goals.daily) goalDaily.textContent = state.goals.daily;

  toggleAutoBtn.dataset.active = String(state.autoSimulate);
  toggleAutoBtn.textContent = state.autoSimulate
    ? '⚡ کار خودکار: روشن'
    : '⚡ کار خودکار: خاموش';

  const winY = window.scrollY;
  const chatBox = document.getElementById('agentChatBox');
  const chatScroll = chatBox ? chatBox.scrollTop : null;
  const teamFeedScroll = teamChatFeed ? teamChatFeed.scrollTop : null;

  renderAll();

  const newChatBox = document.getElementById('agentChatBox');
  if (newChatBox && chatScroll !== null) newChatBox.scrollTop = chatScroll;
  if (teamChatFeed && teamFeedScroll !== null) teamChatFeed.scrollTop = teamFeedScroll;
  if (window.scrollY !== winY) window.scrollTo(0, winY);
}

function setActiveTab(tab) {
  state.activeTab = tab;
  tabInbox.classList.toggle('active', tab === 'inbox');
  tabOutputs.classList.toggle('active', tab === 'outputs');
  tabMessages.classList.toggle('active', tab === 'messages');
  tabLaunch.classList.toggle('active', tab === 'launch');
  tabAgent.classList.toggle('active', tab === 'agent');
  panelInbox.hidden = tab !== 'inbox';
  panelOutputs.hidden = tab !== 'outputs';
  panelMessages.hidden = tab !== 'messages';
  panelLaunch.hidden = tab !== 'launch';
  panelAgent.hidden = tab !== 'agent';
}

function createFrontAvatarSvg(agent, isApp) {
  const isReq = agent.status === 'requesting';
  const mouthPath = isApp
    ? 'M49 46 Q56 52 63 46'
    : isReq
    ? 'M52 47 Q56 49 60 47'
    : 'M51 46 Q56 49 61 46';

  return `
    <svg class="avatar-front-svg" viewBox="0 0 112 96" aria-hidden="true">
      <g class="character-body-all">
        <path d="M28 84 C28 62, 84 62, 84 84 Z" fill="${agent.shirt}" stroke="rgba(255,255,255,0.22)" stroke-width="1.5"/>
        <path d="M46 65 L56 72 L66 65" fill="none" stroke="rgba(255,255,255,0.45)" stroke-width="2" stroke-linecap="round"/>

        <g class="hand-left">
          <path d="M32 68 C26 76, 32 82, 42 82" stroke="${agent.shirt}" stroke-width="10" stroke-linecap="round" fill="none"/>
          <circle cx="43" cy="82" r="5" fill="${agent.skin}"/>
        </g>

        <g class="arm-right-group">
          <path class="hand-right" d="M80 68 C86 76, 80 82, 70 82" stroke="${agent.shirt}" stroke-width="10" stroke-linecap="round" fill="none"/>
          <circle class="hand-right" cx="69" cy="82" r="5" fill="${agent.skin}"/>
        </g>

        <rect x="50" y="53" width="12" height="12" rx="5" fill="${agent.skin}"/>

        <g class="head-group">
          <circle cx="36" cy="39" r="4.5" fill="${agent.skin}"/>
          <circle cx="76" cy="39" r="4.5" fill="${agent.skin}"/>
          <circle cx="56" cy="38" r="20" fill="${agent.skin}" stroke="rgba(0,0,0,0.22)" stroke-width="1.5"/>
          <path d="M36 35 C36 16, 76 16, 76 35 C71 25, 42 25, 36 35 Z" fill="${agent.hair}"/>
          <circle cx="48" cy="38" r="2.6" fill="#0f172a"/>
          <circle cx="64" cy="38" r="2.6" fill="#0f172a"/>
          <circle cx="49" cy="37" r="0.9" fill="#ffffff"/>
          <circle cx="65" cy="37" r="0.9" fill="#ffffff"/>
          <path d="M44 33 Q48 31 52 33" stroke="${agent.hair}" stroke-width="1.8" fill="none" stroke-linecap="round"/>
          <path d="M60 33 Q64 31 68 33" stroke="${agent.hair}" stroke-width="1.8" fill="none" stroke-linecap="round"/>

          ${agent.glasses ? `
            <rect x="42" y="34" width="12" height="9" rx="3" fill="none" stroke="#1e293b" stroke-width="1.6"/>
            <rect x="58" y="34" width="12" height="9" rx="3" fill="none" stroke="#1e293b" stroke-width="1.6"/>
            <line x1="54" y1="38" x2="58" y2="38" stroke="#1e293b" stroke-width="1.6"/>
          ` : ''}

          <circle cx="43" cy="43" r="2.5" fill="#f87171" opacity="0.28"/>
          <circle cx="69" cy="43" r="2.5" fill="#f87171" opacity="0.28"/>
          <path d="${mouthPath}" stroke="#7c2d12" stroke-width="2" fill="none" stroke-linecap="round"/>
        </g>
      </g>
    </svg>
  `;
}

function renderRoom() {
  if (typeof window.sync3DRoom === 'function') {
    window.sync3DRoom(state.agents, state.selectedAgentId);
  }
  desksGrid.innerHTML = state.agents.map(agent => {
    const isSelected = agent.id === state.selectedAgentId;
    const isReq = agent.status === 'requesting';
    const isApp = state.recentlyApprovedIds.has(agent.id);
    const statusClass = isApp ? 'approved' : agent.status;
    const statusLabel = isReq
      ? 'دستش بالاست'
      : isApp
      ? 'تایید شد!'
      : 'در حال کار';

    return `
      <div class="desk-station ${statusClass} ${isSelected ? 'selected' : ''}"
           style="--agent-color: ${agent.color}"
           data-agent-id="${agent.id}">
        <div class="level-badge" title="${agent.rank || 'حرفه‌ای'}">Lv.${agent.level || 1}</div>
        ${agent.isDeputy ? `<div class="deputy-badge">👔 جانشین (${state.deputyAutoCount || 0} تایید)</div>` : ''}
        ${isReq ? `<div class="hand-alert-bubble">✋ تصمیم مهم!</div>` : ''}
        ${isApp ? `<div class="approved-badge">✓ تایید شد</div>` : ''}

        <div class="character-front-wrap">
          <div class="chair-headrest"></div>
          ${createFrontAvatarSvg(agent, isApp)}
        </div>

        <div class="chic-desk">
          <div class="desk-top-surface">
            <span class="desk-prop-front">${agent.prop}</span>
            <div class="desk-laptop"></div>
            <div class="mini-desk-lamp">
              <div class="mini-lamp-head"></div>
              <div class="mini-lamp-stem"></div>
            </div>
          </div>
          <div class="desk-front-panel">
            <div class="desk-nameplate">
              <span class="status-dot"></span>
              <span>${agent.name}</span>
            </div>
          </div>
        </div>

        <div class="desk-role-sub">${agent.role}</div>
        <div class="model-pill">🧠 ${agent.aiModel || 'Gemini Helium'}</div>
        <div class="desk-status-sub" style="color: ${isReq ? '#fde68a' : '#94a3b8'};">
          ${statusLabel}
        </div>
        <div class="desk-actions-row">
          <button class="desk-chat-btn" data-chat-agent="${agent.id}">💬 چت</button>
          ${(agent.isLiveReporter || agent.id === 'live_reporter')
            ? `<button class="desk-speaker-btn" data-speak-agent="${agent.id}" title="پخش صوتی گزارش زنده">🔊 بلندگو</button>`
            : ''}
        </div>

        ${isReq ? `
          <div class="desk-quick-allow">
            <button class="btn-allow-mini" data-action="allow" data-id="${agent.id}">✓ Allow</button>
            <button class="btn-deny-mini" data-action="deny" data-id="${agent.id}">✕ رد</button>
          </div>
        ` : ''}
      </div>
    `;
  }).join('');
}

function renderQueueAndDigest() {
  const waiting = state.agents.filter(a => a.status === 'requesting');
  const pipe = state.reelPipeline || {};
  const hasIdeaChoice = pipe.stage === 'awaiting_user_choice' && (pipe.ideaOptions || []).length > 0;
  const totalPending = waiting.length + (hasIdeaChoice ? 1 : 0);

  pendingCountNum.textContent = totalPending;
  queueBadge.textContent = totalPending;
  pendingCounter.classList.toggle('has-pending', totalPending > 0);
  allowAllBtn.disabled = waiting.length === 0;

  let html = '';

  if (hasIdeaChoice) {
    html += `
      <div class="perm-card" style="border-color: rgba(56, 189, 248, 0.55); background: rgba(56, 189, 248, 0.08);">
        <div class="perm-card-head">
          <span style="color:#38bdf8;">💡 پیام تیم به شما: کدام ریلز را بسازیم؟</span>
        </div>
        <div class="perm-card-text">رادار، اسپارک و کوانت ۳ موضوع پربازدید را انتخاب کردند. یکی را بزنید تا خودکار به پرامپت‌نویس، سئو و ناظر تحویل شود:</div>
        <div style="display:flex; flex-direction:column; gap:6px;">
          ${pipe.ideaOptions.map(opt => `
            <button class="btn btn-secondary" style="text-align:right; font-size:11.5px; line-height:1.5;" data-select-idea="${opt.id}">
              <strong>${opt.title}</strong><br/>
              <span style="color:#86efac; font-size:10.5px;">📊 ${opt.viralScore} · ⏰ ${opt.bestHour}</span>
            </button>
          `).join('')}
        </div>
      </div>
    `;
  } else if (pipe.stage === 'handoff_complete' && pipe.selectedIdea) {
    html += `
      <div class="perm-card" style="border-color: rgba(34, 197, 94, 0.5); background: rgba(34, 197, 94, 0.08);">
        <div class="perm-card-head">
          <span style="color:#86efac;">✅ زنجیره تولید ریلز انجام شد</span>
        </div>
        <ul class="sop-list" style="margin-top:4px;">
          ${(pipe.handoffHistory || []).map(h => `<li>${h}</li>`).join('')}
        </ul>
      </div>
    `;
  }

  if (waiting.length === 0 && !hasIdeaChoice) {
    html += `<div class="empty-state">همه چیز مرتب است؛ الان کسی منتظر تایید نیست.</div>`;
  } else {
    html += waiting.map(agent => `
      <div class="perm-card">
        <div class="perm-card-head">
          <span style="color:${agent.color}">✋ ${agent.name}</span>
          <span style="color:#94a3b8; font-weight:500;">${agent.role}</span>
        </div>
        <div class="perm-card-text">${agent.pendingRequest}</div>
        <div class="perm-card-actions">
          <button class="btn-allow-mini" data-action="allow" data-id="${agent.id}">✓ Allow (تایید)</button>
          <button class="btn-deny-mini" data-action="deny" data-id="${agent.id}">✕ رد</button>
        </div>
      </div>
    `).join('');
  }

  permissionQueue.innerHTML = html;

  digestList.innerHTML = state.agents.map(agent => `
    <li class="digest-item" data-jump-agent="${agent.id}">
      <div class="digest-item-head">
        <span style="color:${agent.color}">${agent.prop} ${agent.name}</span>
        <span style="color:#94a3b8; font-weight:500;">Lv.${agent.level || 1}</span>
      </div>
      <div style="color:#cbd5e1;">${agent.sampleOutput}</div>
    </li>
  `).join('');
}

function renderInspector() {
  const agent = state.agents.find(a => a.id === state.selectedAgentId) || state.agents[0];
  if (!agent) return;

  const existingInput = document.getElementById('customTaskInput');
  const prevValue = existingInput ? existingInput.value : '';
  const hadFocus = existingInput && document.activeElement === existingInput;

  const xpPct = Math.min(100, Math.round(((agent.xp || 0) / (agent.xpToNext || 100)) * 100));

  const chatHtml = (agent.chatHistory || []).map(c => `
    <div class="agent-bubble ${c.sender === 'user' ? 'from-user' : 'from-agent'}">
      <div>${c.text}</div>
      <div style="font-size:9px; color:#94a3b8; margin-top:2px;">${c.time}</div>
    </div>
  `).join('');

  agentDetailBody.innerHTML = `
    <div style="display:flex; align-items:center; justify-content:space-between; gap:8px;">
      <strong style="font-size:15px; color:${agent.color}">${agent.prop} ${agent.name}</strong>
      <span class="detail-role-pill">Lv.${agent.level || 1} · ${agent.rank || 'حرفه‌ای'}</span>
    </div>

    <div class="detail-box" style="display:flex; align-items:center; justify-content:space-between; gap:8px;">
      <strong style="margin:0;">🧠 مدل هوش مصنوعی:</strong>
      <select class="model-select" id="agentModelSelect">
        <option value="Gemini Hydrogen" ${agent.aiModel === 'Gemini Hydrogen' ? 'selected' : ''}>Gemini Hydrogen (تحلیل عمیق)</option>
        <option value="Gemini Helium" ${agent.aiModel === 'Gemini Helium' ? 'selected' : ''}>Gemini Helium (سریع و دقیق)</option>
      </select>
    </div>

    <div class="detail-box">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
        <strong style="margin:0;">💬 گفتگوی مستقیم با ${agent.name}:</strong>
        <button class="desk-speaker-btn" id="speakLastBtn" title="خواندن آخرین پاسخ با صدا">🔊 بلندگو</button>
      </div>
      <div class="agent-chat-box" id="agentChatBox">${chatHtml}</div>
      <div class="task-input-row" style="margin-top:8px;">
        <input type="text" id="customTaskInput" placeholder="پیام به ${agent.name}..." value="${prevValue.replace(/"/g, '&quot;')}" />
        <button class="btn btn-secondary" id="voiceInputBtn" title="صحبت با میکروفون">🎤</button>
        <button class="btn btn-primary" id="sendTaskBtn">ارسال</button>
      </div>
    </div>

    <div class="detail-box">
      <strong>الان چیکار می‌کنه؟</strong>
      ${agent.status === 'requesting'
        ? `<span style="color:#fde68a;">✋ منتظر تایید شما: ${agent.pendingRequest}</span>`
        : agent.currentTask}
    </div>
  `;

  const sopHtml = (agent.sop || []).map(step => `<li>${step}</li>`).join('');
  const learnedHtml = (agent.learnedLessons || []).map(item => `<li>${item}</li>`).join('');

  agentSopBody.innerHTML = `
    <div>
      <strong style="display:block; margin-bottom:4px;">شرح وظایف:</strong>
      <ul class="sop-list">${sopHtml}</ul>
    </div>
    <div>
      <strong style="display:block; margin-bottom:4px;">دانش و تجربه‌های جدید (آپدیت: ${state.lastMentorVisit}):</strong>
      <ul class="sop-list learned-list">${learnedHtml}</ul>
    </div>
  `;

  activityLog.innerHTML = state.logs.slice(0, 12)
    .map(item => `<li class="log-${item.type}"><strong>[${item.time}]</strong> ${item.text}</li>`)
    .join('');

  const newInput = document.getElementById('customTaskInput');

  document.getElementById('speakLastBtn').addEventListener('click', () => {
    const hist = agent.chatHistory || [];
    const lastAgentMsg = [...hist].reverse().find(m => m.sender === 'agent');
    speakText(lastAgentMsg ? lastAgentMsg.text : agent.sampleOutput);
  });

  document.getElementById('voiceInputBtn').addEventListener('click', () => {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
      alert('مرورگر شما از تبدیل صدا به متن پشتیبانی نمی‌کند؛ می‌توانید پیام را تایپ کنید.');
      return;
    }
    const rec = new SpeechRec();
    rec.lang = 'fa-IR';
    rec.onresult = async (ev) => {
      const spoken = ev.results[0][0].transcript;
      const updated = await apiPost('/api/chat-agent', { agentId: agent.id, message: spoken });
      applyServerState(updated, true);
      const latest = (updated.agents || []).find(a => a.id === agent.id);
      const lastReply = latest && [...(latest.chatHistory || [])].reverse().find(m => m.sender === 'agent');
      if (lastReply) speakText(lastReply.text);
    };
    rec.start();
  });

  document.getElementById('agentModelSelect').addEventListener('change', async (e) => {
    const updated = await apiPost('/api/set-model', { agentId: agent.id, aiModel: e.target.value });
    applyServerState(updated, true);
  });

  document.getElementById('sendTaskBtn').addEventListener('click', async () => {
    const val = newInput.value.trim();
    if (!val) return;
    newInput.value = '';
    const updated = await apiPost('/api/chat-agent', { agentId: agent.id, message: val });
    applyServerState(updated, true);
  });
}

function renderLaunchBlueprint() {
  const bp = state.launchBlueprint || {};
  const namesHtml = (bp.testedNames || [])
    .map(n => `<li><strong>${n.title}</strong> (${n.handle}) — <span style="color:#86efac">${n.score}</span></li>`)
    .join('');
  const starterHtml = (bp.starterPack || []).map(item => `<li>${item}</li>`).join('');

  launchBlueprintBody.innerHTML = `
    <div class="detail-box">
      <strong>🏆 بهترین زمینه وایرال انتخاب‌شده توسط شورا:</strong>
      <div>${bp.chosenNiche || 'رازهای پنهان تاریخ ایران'}</div>
      <div style="color:#94a3b8; margin-top:4px; font-size:11px;">${bp.whyViral || ''}</div>
    </div>

    <div class="detail-box">
      <strong>🏷️ نام‌های تست‌شده پیج:</strong>
      <ul class="sop-list">${namesHtml}</ul>
    </div>

    <div class="detail-box">
      <strong>📝 بیو (Bio) آماده و طرح پروفایل:</strong>
      <pre style="white-space:pre-wrap; font-family:inherit; background:rgba(0,0,0,0.25); padding:8px; border-radius:8px; margin:4px 0;">${bp.bioDraft || ''}</pre>
      <div style="font-size:11px; color:#cbd5e1;">🎨 پروفایل: ${bp.profileConcept || ''}</div>
    </div>

    <div class="detail-box">
      <strong>🎬 ۳ محتوای اولیه آماده برای NotebookLM:</strong>
      <ul class="sop-list learned-list">${starterHtml}</ul>
    </div>

    ${bp.pageSetupApproved
      ? `<div class="detail-box" style="border-color:#22c55e; color:#86efac; text-align:center; font-weight:700;">✓ تیم مستقیماً روی پیج فعلی شما (تاریخ شگفت‌انگیز ایران) فعال است</div>`
      : `<button class="btn btn-primary" id="approveLaunchBtn" style="width:100%;">✓ شروع فعالیت روی پیج فعلی (Allow)</button>`
    }
  `;

  const btn = document.getElementById('approveLaunchBtn');
  if (btn) {
    btn.addEventListener('click', async () => {
      const updated = await apiPost('/api/approve-launch', {});
      applyServerState(updated);
    });
  }
}

function renderTeamMessages() {
  const msgs = state.teamMessages || [];
  if (msgs.length === 0) {
    teamChatFeed.innerHTML = `<div class="empty-state">هنوز پیامی ثبت نشده است.</div>`;
    return;
  }
  teamChatFeed.innerHTML = msgs.map(m => `
    <div class="chat-msg-card ${m.toTeam ? '' : 'manager-msg'}">
      <div class="chat-msg-head">
        <span>${m.from}</span>
        <span style="color:#94a3b8; font-weight:500;">${m.time}</span>
      </div>
      <div>${m.text}</div>
    </div>
  `).join('');
}

function renderOutputs() {
  const items = state.reelOutputs || [];
  const isLocal = location.hostname === 'localhost' || location.hostname === '127.0.0.1';
  if (items.length === 0) {
    outputsFeed.innerHTML = `<div class="empty-state">هنوز ویدیویی آماده نشده است.</div>`;
    return;
  }
  outputsFeed.innerHTML = items.map(item => `
    <div class="output-card">
      <div style="display:flex; justify-content:space-between; align-items:center; gap:6px; flex-wrap:wrap;">
        <span class="output-slot-pill">⏰ ${item.slot}</span>
        <span style="font-size:10.5px; color:#86efac;">${item.status}</span>
      </div>
      <strong style="font-size:13px; color:#f8fafc;">🎬 ${item.title}</strong>
      <div style="font-size:11px; color:#94a3b8;">${item.specs}</div>
      <div style="font-size:11.5px; color:#cbd5e1;">${item.summary}</div>
      ${(isLocal && item.fileName) ? `<video class="output-video-preview" controls preload="metadata" src="/media/${item.fileName}"></video>` : ''}
      <div>
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
          <strong style="font-size:11.5px;">📝 کپشن آماده و هشتگ‌ها:</strong>
          <button class="btn btn-secondary" style="padding:3px 8px; font-size:10.5px;" data-copy-caption="${item.id}">کپی کپشن</button>
        </div>
        <pre class="caption-box">${item.caption}</pre>
      </div>
    </div>
  `).join('');
}

function renderAll() {
  renderRoom();
  renderQueueAndDigest();
  renderOutputs();
  renderTeamMessages();
  renderLaunchBlueprint();
  renderInspector();
}

document.addEventListener('click', async (e) => {
  if (!e.target.closest('.more-menu-wrap')) {
    moreDropdown.hidden = true;
  }

  const copyBtn = e.target.closest('button[data-copy-caption]');
  if (copyBtn) {
    const id = copyBtn.dataset.copyCaption;
    const item = (state.reelOutputs || []).find(o => o.id === id);
    if (item && navigator.clipboard) {
      navigator.clipboard.writeText(item.caption);
      copyBtn.textContent = '✓ کپی شد';
      setTimeout(() => { copyBtn.textContent = 'کپی کپشن'; }, 1500);
    }
    return;
  }

  const ideaBtn = e.target.closest('button[data-select-idea]');
  if (ideaBtn) {
    e.stopPropagation();
    const ideaId = ideaBtn.dataset.selectIdea;
    const updated = await apiPost('/api/select-idea', { ideaId });
    applyServerState(updated);
    return;
  }

  const actionBtn = e.target.closest('button[data-action]');
  if (actionBtn) {
    e.stopPropagation();
    const action = actionBtn.dataset.action;
    const id = actionBtn.dataset.id;
    if (action === 'allow') {
      state.recentlyApprovedIds.add(id);
      setTimeout(() => {
        state.recentlyApprovedIds.delete(id);
        renderRoom();
      }, 1400);
    }
    const updated = await apiPost('/api/resolve', { agentId: id, allow: action === 'allow' });
    applyServerState(updated);
    return;
  }

  const speakBtn = e.target.closest('button[data-speak-agent]');
  if (speakBtn) {
    e.stopPropagation();
    const id = speakBtn.dataset.speakAgent;
    const updated = await apiPost('/api/chat-agent', { agentId: id, message: 'گزارش زنده وضعیت الان تیم' });
    applyServerState(updated, true);
    const ag = (updated.agents || []).find(a => a.id === id);
    const lastReply = ag && [...(ag.chatHistory || [])].reverse().find(m => m.sender === 'agent');
    speakText(lastReply ? lastReply.text : (ag ? ag.sampleOutput : ''));
    return;
  }

  const chatBtn = e.target.closest('button[data-chat-agent]');
  if (chatBtn) {
    e.stopPropagation();
    state.selectedAgentId = chatBtn.dataset.chatAgent;
    setActiveTab('agent');
    renderAll();
    const input = document.getElementById('customTaskInput');
    if (input) input.focus();
    return;
  }

  const select3d = e.target.closest('[data-select-3d]');
  if (select3d) {
    state.selectedAgentId = select3d.dataset.select3d;
    setActiveTab('agent');
    renderAll();
    return;
  }

  const desk = e.target.closest('.desk-station');
  if (desk) {
    state.selectedAgentId = desk.dataset.agentId;
    setActiveTab('agent');
    renderAll();
    return;
  }

  const digestItem = e.target.closest('[data-jump-agent]');
  if (digestItem) {
    state.selectedAgentId = digestItem.dataset.jumpAgent;
    setActiveTab('agent');
    renderAll();
  }
});

tabInbox.addEventListener('click', () => setActiveTab('inbox'));
tabOutputs.addEventListener('click', () => setActiveTab('outputs'));
tabMessages.addEventListener('click', () => setActiveTab('messages'));
tabLaunch.addEventListener('click', () => setActiveTab('launch'));
tabAgent.addEventListener('click', () => setActiveTab('agent'));

sendOwnerMsgBtn.addEventListener('click', async () => {
  const text = ownerMessageInput.value.trim();
  if (!text) return;
  ownerMessageInput.value = '';
  const updated = await apiPost('/api/send-message', { message: text });
  applyServerState(updated);
});

moreMenuBtn.addEventListener('click', (e) => {
  e.stopPropagation();
  moreDropdown.hidden = !moreDropdown.hidden;
});

mentorUpgradeBtn.addEventListener('click', async () => {
  moreDropdown.hidden = true;
  const updated = await apiPost('/api/mentor-upgrade', {});
  applyServerState(updated);
});

proposeHireBtn.addEventListener('click', async () => {
  moreDropdown.hidden = true;
  const updated = await apiPost('/api/propose-hire', {});
  applyServerState(updated);
});

triggerRequestBtn.addEventListener('click', async () => {
  moreDropdown.hidden = true;
  const updated = await apiPost('/api/trigger', {});
  applyServerState(updated);
});

toggleAutoBtn.addEventListener('click', async () => {
  moreDropdown.hidden = true;
  const updated = await apiPost('/api/toggle', {});
  applyServerState(updated);
});

allowAllBtn.addEventListener('click', async () => {
  state.agents
    .filter(a => a.status === 'requesting')
    .forEach(a => state.recentlyApprovedIds.add(a.id));
  setTimeout(() => {
    state.recentlyApprovedIds.clear();
    renderRoom();
  }, 1400);
  const updated = await apiPost('/api/resolve', { allowAll: true, allow: true });
  applyServerState(updated);
});

async function syncLoop() {
  try {
    const data = await apiGet('/api/state');
    applyServerState(data);
  } catch (err) {
    console.error('Sync failed:', err);
  }
}

syncLoop();
setInterval(syncLoop, 3000);

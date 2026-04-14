let players = [];
let totalSeats = 10;
let selections = { q1: [], q2: [], q3: [], q4: [], q5: [] };
let assignedTarget = "";
let currentSeat = null;
let isUnlocked = false;

function generateUUID() {
    try { if (crypto.randomUUID) return crypto.randomUUID(); } catch(e){}
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, c => {
        const r = Math.random()*16|0; return (c=='x' ? r : (r&0x3|0x8)).toString(16);
    });
}
const session_uuid = generateUUID();

document.addEventListener('DOMContentLoaded', () => { syncSystem(); });

function getCsrfToken() { return document.querySelector('[name=csrfmiddlewaretoken]').value; }

// ─── SYSTEM SYNC ───
async function syncSystem() {
    try {
        const [pRes, sRes] = await Promise.all([fetch('/api/players/'), fetch('/api/slots/')]);
        const pData = await pRes.json();
        const sData = await sRes.json();

        players = pData.sort(() => Math.random() - 0.5); // Shuffle per user
        totalSeats = sData.total;

        document.getElementById('total-count').innerText = totalSeats;
        document.getElementById('filled-count').innerText = sData.completed_count;

        renderSlots(sData);
        updateResultsBadge(sData.completed_count, totalSeats);

        // Populate wildcard dropdown
        const ws = document.getElementById('wildcardTarget');
        if (ws) {
            ws.innerHTML = '<option value="" disabled selected>Select Associate...</option>';
            players.forEach(p => ws.add(new Option(p, p)));
        }
    } catch(err) { console.error("Sync failed:", err); }
}

function renderSlots(data) {
    const grid = document.getElementById('slot-grid');
    if (!grid) return;
    grid.innerHTML = '';
    data.all.forEach(s => {
        const isLocked = data.locked.includes(s);
        const btn = document.createElement('div');
        btn.className = `slot-btn ${isLocked ? 'locked' : ''}`;
        btn.innerHTML = `<span class="slot-label">Seat</span>${s}`;
        if (isLocked) {
            btn.innerHTML += '<div style="font-size:0.55rem; color:var(--accent-secondary); margin-top:4px;">COMPLETED</div>';
        } else {
            btn.onclick = () => selectSeat(s);
        }
        grid.appendChild(btn);
    });
}

function updateResultsBadge(current, total) {
    const badge = document.getElementById('nav-results-badge');
    if (!badge) return;
    if (current >= total) {
        badge.innerText = 'READY';
        badge.className = 'nav-badge unlocked';
    } else {
        badge.innerText = `${current}/${total}`;
        badge.className = 'nav-badge';
    }
}

// ─── SEAT SELECTION ───
function selectSeat(s) {
    currentSeat = s;
    renderPills();
    showSection('play');
    saveProgress();
}

function renderPills() {
    for (let i = 1; i <= 5; i++) {
        const container = document.getElementById(`pills-q${i}`);
        if (!container) continue;
        container.innerHTML = '';
        players.forEach(p => {
            const pill = document.createElement('div');
            pill.className = 'pill';
            pill.innerText = p;
            pill.onclick = () => togglePill(`q${i}`, p, pill);
            container.appendChild(pill);
        });
    }
}

function togglePill(qId, name, element) {
    let list = selections[qId];
    const idx = list.indexOf(name);
    if (idx > -1) { 
        list.splice(idx, 1); 
        element.classList.remove('active'); 
        element.removeAttribute('data-rank'); 
    } else { 
        list.push(name); 
        element.classList.add('active'); 
    }

    const container = document.getElementById(`pills-${qId}`);
    container.querySelectorAll('.pill.active').forEach(pill => {
        pill.setAttribute('data-rank', list.indexOf(pill.innerText) + 1);
    });

    validatePage1();
    saveProgress();
}

function validatePage1() {
    const allFilled = Object.values(selections).every(l => l.length > 0);
    const btn = document.getElementById('btn-next-page');
    if (btn) btn.style.display = allFilled ? 'block' : 'none';
}

async function saveProgress(completed = false) {
    if (!currentSeat) return;
    try {
        const data = {
            session_uuid, slot_id: currentSeat, is_completed: completed,
            q1_vote: selections.q1.join(','), q2_vote: selections.q2.join(','),
            q3_vote: selections.q3.join(','), q4_vote: selections.q4.join(','),
            q5_vote: selections.q5.join(','),
            target_person: assignedTarget,
            good_msg: document.getElementById('goodMsg')?.value || '',
            roast_msg: document.getElementById('roastMsg')?.value || '',
            wildcard_target: document.getElementById('wildcardTarget')?.value || '',
            wildcard_msg: document.getElementById('wildcardMsg')?.value || ''
        };
        const res = await fetch('/api/save-partial/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCsrfToken() },
            body: JSON.stringify(data)
        });
        const result = await res.json();
        return result;
    } catch(err) { console.error("Save error:", err); }
}

function goToPage2() {
    document.getElementById('play-page-1').classList.remove('active');
    document.getElementById('play-page-2').classList.add('active');
    window.scrollTo({ top: 0, behavior: 'smooth' });
    rollTarget();
}

function rollTarget() {
    const div = document.getElementById('assignedTarget');
    if (!div) return;
    let count = 0;
    const interval = setInterval(() => {
        div.innerText = players[Math.floor(Math.random() * players.length)];
        count++;
        if (count > 25) {
            clearInterval(interval);
            assignedTarget = players[Math.floor(Math.random() * players.length)];
            div.innerText = assignedTarget;
            div.style.color = 'var(--accent-secondary)';
        }
    }, 70);
}

async function submitFinalSession() {
    const good = document.getElementById('goodMsg').value;
    const roast = document.getElementById('roastMsg').value;
    const wcTarget = document.getElementById('wildcardTarget').value;
    const wcMsg = document.getElementById('wildcardMsg').value;
    if (!good || !roast || !wcMsg) return alert("All fields are required to finalize.");

    const result = await saveProgress(true);
    if (result && result.unlock_key) {
        document.getElementById('myUnlockKey').innerText = result.unlock_key;
        document.getElementById('play-page-2').classList.remove('active');
        document.getElementById('play-page-3').classList.add('active');
        window.scrollTo({ top: 0, behavior: 'smooth' });
        syncSystem(); // Update home screen seat status
    }
}

// ─── RESULTS GATING ───
async function attemptUnlock() {
    const keys = document.getElementById('keyInput').value;
    const err = document.getElementById('gate_error') || document.getElementById('gate-error');
    
    try {
        const res = await fetch('/api/validate-keys/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCsrfToken() },
            body: JSON.stringify({ keys })
        });
        const data = await res.json();
        
        if (data.status === "UNLOCKED") {
            isUnlocked = true;
            document.getElementById('results-gate').style.display = 'none';
            document.getElementById('results-content').style.display = 'block';
            loadFullResults();
        } else if (data.status === "INVALID") {
            if (err) {
                err.innerText = data.message;
                err.style.display = 'block';
            }
        } else if (data.status === "LOCKED") {
            alert(`Waiting for all sessions to complete. (${data.current}/${data.target})`);
        }
    } catch(err) { console.error("Unlock error:", err); }
}

async function loadFullResults() {
    try {
        const res = await fetch('/api/results/');
        const data = await res.json();
        if (data.status === "OPEN") {
            renderReport(data);
        }
    } catch(err) { console.error("Results error:", err); }
}

function renderReport(data) {
    const ac = document.getElementById('awardsContainer');
    if (ac) {
        ac.innerHTML = '';
        data.awards.forEach(a => {
            const c = document.createElement('div');
            c.className = 'report-card';
            c.innerHTML = `<div style="font-weight:800; color:var(--accent-primary); font-size:1.1rem;">${a.name}</div><div style="font-size:0.75rem; margin-top:6px; color:var(--text-secondary);">${a.label}</div><div style="font-size:0.65rem; color:var(--accent-secondary); margin-top:12px; font-weight:900;">WEIGHTED: ${a.count}</div>`;
            ac.appendChild(c);
        });
    }

    const rc = document.getElementById('rawCompilation');
    if (rc) {
        rc.innerHTML = '';
        data.raw_responses.forEach((r, i) => {
            const entry = document.createElement('div');
            entry.className = 'raw-entry';
            let qHtml = '';
            for (let q in data.questions) {
                const k = q.replace('_vote', '');
                qHtml += `<div class="raw-q-box"><div class="raw-q-label">${data.questions[q]}</div><div class="raw-q-val">${r.votes[k] || '—'}</div></div>`;
            }
            entry.innerHTML = `
                <div class="raw-header"><span class="raw-seat">SECRET PULSE #${i+1}</span></div>
                ${qHtml}
                <div style="margin-top:1.5rem; padding-top:1.2rem; border-top:1px solid var(--border-subtle);">
                    <div class="raw-q-label">SUBJECT: ${r.roast.target}</div>
                    <div style="margin-bottom:0.5rem;"><span style="color:var(--accent-success); font-weight:700;">[+]</span> ${r.roast.good}</div>
                    <div><span style="color:var(--accent-secondary); font-weight:700;">[-]</span> ${r.roast.bad}</div>
                </div>
                <div style="margin-top:1rem;">
                    <div class="raw-q-label">WILDCARD → ${r.wildcard.target}</div>
                    <div style="font-style:italic; color:var(--text-secondary);">"${r.wildcard.msg}"</div>
                </div>
            `;
            rc.appendChild(entry);
        });
    }
}

// ─── ADMIN ───
async function resetEverything() {
    if (confirm("🚨 WARNING: This will delete ALL data. Are you sure you want to restart the entire game?")) {
        try {
            await fetch('/api/reset/', {
                method: 'POST',
                headers: { 'X-CSRFToken': getCsrfToken() }
            });
            location.reload();
        } catch(err) { console.error("Reset error:", err); }
    }
}

// ─── NAVIGATION ───
function showSection(id) {
    document.querySelectorAll('section').forEach(s => s.classList.remove('active'));
    document.getElementById(id).classList.add('active');
    document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
    const navLink = document.getElementById(`nav-${id}`);
    if (navLink) navLink.classList.add('active');

    // Page state resets
    if (id === 'play' && currentSeat) {
        document.getElementById('play-page-1').classList.add('active');
        document.getElementById('play-page-2').classList.remove('active');
        document.getElementById('play-page-3').classList.remove('active');
    }
    
    if (id === 'results') {
        const gate = document.getElementById('results-gate');
        const content = document.getElementById('results-content');
        if (isUnlocked) {
            gate.style.display = 'none';
            content.style.display = 'block';
        } else {
            gate.style.display = 'block';
            content.style.display = 'none';
            updateGateProgress();
        }
    }
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

async function updateGateProgress() {
    const res = await fetch('/api/live-stats/');
    const data = await res.json();
    const gp = document.getElementById('gate-progress');
    if (gp) gp.innerText = `${data.current}/${data.target} PARTICIPANTS READY`;
}

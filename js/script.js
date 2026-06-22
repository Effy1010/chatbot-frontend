const API_CONFIG = {
    chatwootUrl:     "http://10.50.80.245:3003",
    inboxIdentifier: "TU_INBOX_TOKEN_AQUI",
    enabled:         true,
};

let session = {
    contactIdentifier: null,
    conversationId:    null,
    lastMessageId:     0,
};

let isLoading = false;

const messagesEl = document.getElementById("messages");
const inputEl    = document.getElementById("input");
const sendBtn    = document.getElementById("sendBtn");
const botStatus  = document.getElementById("botStatus");
let welcomeEl    = document.getElementById("welcome");
const newChatBtn = document.getElementById("newChatBtn");

inputEl.addEventListener("input", () => {
    inputEl.style.height = "auto";
    inputEl.style.height = Math.min(inputEl.scrollHeight, 150) + "px";
    sendBtn.disabled = inputEl.value.trim() === "" || isLoading;
});

inputEl.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        if (!isLoading) handleSend();
    }
});

sendBtn.addEventListener("click", () => {
    if (!isLoading) handleSend();
});

bindSuggestionChips();
bindHistoryItems();

if (newChatBtn) {
    newChatBtn.addEventListener("click", resetChat);
}

document.querySelectorAll(".new-chat-btn").forEach((btn) => {
    btn.addEventListener("click", resetChat);
});

async function handleSend() {
    const text = inputEl.value.trim();
    if (!text || isLoading) return;

    if (welcomeEl) {
        welcomeEl.remove();
        welcomeEl = null;
    }

    addMessage(text, "user");

    inputEl.value = "";
    inputEl.style.height = "auto";
    sendBtn.disabled = true;
    isLoading = true;
    setStatus("thinking");

    const typingRow = showTyping();

    try {
        const reply = await fetchReply(text);
        typingRow.remove();
        addMessage(reply, "bot");
    } catch (err) {
        typingRow.remove();
        addMessage("Lo siento, no pude procesar tu consulta. Intenta de nuevo.", "bot", true);
        console.error("[Chat error]", err);
    } finally {
        isLoading = false;
        setStatus("online");
        sendBtn.disabled = inputEl.value.trim() === "";
        inputEl.focus();
    }
}

async function fetchReply(text) {
    if (!API_CONFIG.enabled) {
        return simulatedReply(text);
    }

    await ensureSession();
    return sendViaChatwoot(text);
}

async function ensureSession() {
    const saved = localStorage.getItem("aia_session");

    if (saved) {
        session = JSON.parse(saved);
        return;
    }

    const base = `${API_CONFIG.chatwootUrl}/public/api/v1/inboxes/${API_CONFIG.inboxIdentifier}`;

    // Read student details if logged in
    const studentSaved = localStorage.getItem("utn_student_user");
    let contactData = { name: "Estudiante" };
    if (studentSaved) {
        const student = JSON.parse(studentSaved);
        contactData.name = student.name;
        contactData.email = student.email;
        contactData.custom_attributes = {
            carrera: student.career
        };
    }

    const contactRes = await fetch(`${base}/contacts`, {
        method:  "POST",
        headers: { "Content-Type": "application/json" },
        body:    JSON.stringify(contactData),
    });

    if (!contactRes.ok) throw new Error("No se pudo crear contacto en Chatwoot");

    const contact = await contactRes.json();

    const convRes = await fetch(
        `${base}/contacts/${contact.source_id}/conversations`,
        {
            method: "POST",
            headers: { "Content-Type": "application/json" },
        }
    );

    if (!convRes.ok) throw new Error("No se pudo crear conversación en Chatwoot");

    const conv = await convRes.json();

    session = {
        contactIdentifier: contact.source_id,
        conversationId:    conv.id,
        lastMessageId:     0,
    };

    localStorage.setItem("aia_session", JSON.stringify(session));
}

async function sendViaChatwoot(text) {
    const base  = `${API_CONFIG.chatwootUrl}/public/api/v1/inboxes/${API_CONFIG.inboxIdentifier}`;
    const cPath = `${base}/contacts/${session.contactIdentifier}/conversations/${session.conversationId}`;

    const sendRes = await fetch(`${cPath}/messages`, {
        method:  "POST",
        headers: { "Content-Type": "application/json" },
        body:    JSON.stringify({
            content: text,
            message_type: "outgoing",
        }),
    });

    if (!sendRes.ok) throw new Error("Error al enviar mensaje a Chatwoot");

    return pollForBotReply(cPath);
}

async function pollForBotReply(conversationPath, attempt = 0) {
    if (attempt > 30) throw new Error("Tiempo de espera agotado");

    await sleep(1500);

    const res = await fetch(`${conversationPath}/messages`);

    if (!res.ok) throw new Error(`HTTP ${res.status} al obtener mensajes`);

    const data = await res.json();
    const msgs = Array.isArray(data) ? data : (data.payload ?? []);

    const botMsgs = msgs.filter(
        m => m.message_type === 1 && m.id > session.lastMessageId
    );

    if (botMsgs.length > 0) {
        const latest = botMsgs[botMsgs.length - 1];
        session.lastMessageId = latest.id;
        localStorage.setItem("aia_session", JSON.stringify(session));
        return latest.content;
    }

    return pollForBotReply(conversationPath, attempt + 1);
}

function simulatedReply(userText) {
    const lower = userText.toLowerCase();

    if (lower.includes("matrícula") || lower.includes("matricula") || lower.includes("fecha")) {
        return "Las fechas de matrícula las encontrarás en el calendario académico vigente, disponible en la página oficial de la universidad. Normalmente se abren en enero y julio para cada semestre.";
    }

    if (lower.includes("beca") || lower.includes("ayuda económica") || lower.includes("ayuda economica")) {
        return "Para solicitar una beca debes consultar los requisitos en Bienestar Estudiantil, completar el formulario correspondiente y entregar los documentos solicitados antes de la fecha límite.";
    }

    if (lower.includes("trámite") || lower.includes("tramite") || lower.includes("administrat")) {
        return "Los trámites administrativos principales incluyen constancias de estudio, certificados de notas, retiro de materias y solicitudes de equivalencias.";
    }

    if (lower.includes("reglamento") || lower.includes("normativa") || lower.includes("calendario")) {
        return "El reglamento estudiantil, las normativas académicas y el calendario del semestre están disponibles en la sección de documentos institucionales del sitio web universitario.";
    }

    return `Recibí tu consulta sobre: "${userText}". Cuando conectes Chatwoot con Ollama + Phi-3 Mini, recibirás respuestas basadas en los documentos institucionales indexados con RAG.`;
}

function addMessage(text, role, isError = false) {
    const row = document.createElement("div");
    row.className = `msg-row ${role}`;

    const now = new Date().toLocaleTimeString("es-ES", {
        hour: "2-digit",
        minute: "2-digit",
    });

    const bubbleClass = isError ? "bubble error" : "bubble";

    row.innerHTML = `
        <div class="msg-inner">
            <div class="${bubbleClass}">${escapeHtml(text)}</div>
            <span class="msg-time">${now}</span>
        </div>
    `;

    messagesEl.appendChild(row);
    scrollToBottom();

    return row;
}

function showTyping() {
    const row = document.createElement("div");
    row.className = "msg-row bot";

    row.innerHTML = `
        <div class="msg-inner">
            <div class="typing-bubble">
                <span></span><span></span><span></span>
            </div>
        </div>
    `;

    messagesEl.appendChild(row);
    scrollToBottom();

    return row;
}

function setStatus(status) {
    if (status === "thinking") {
        botStatus.textContent = "Procesando...";
        botStatus.className = "bot-status thinking";
    } else {
        botStatus.textContent = "En línea";
        botStatus.className = "bot-status";
    }
}

function bindSuggestionChips() {
    document.querySelectorAll(".suggestion-chip").forEach((chip) => {
        chip.addEventListener("click", () => {
            inputEl.value = chip.dataset.text;
            inputEl.dispatchEvent(new Event("input"));
            handleSend();
        });
    });
}

function bindHistoryItems() {
    document.querySelectorAll(".history-item").forEach((item) => {
        item.addEventListener("click", () => {
            document.querySelectorAll(".history-item").forEach((i) => i.classList.remove("active"));
            item.classList.add("active");
        });
    });
}

function resetChat() {
    messagesEl.innerHTML = `
        <div class="welcome mx-auto" id="welcome">
            <div class="welcome-icon mx-auto">
                <img src="img/robot.svg" alt="Asistente IA">
            </div>

            <span class="welcome-kicker">Universidad Técnica Nacional</span>
            <h1>¿En qué puedo ayudarte hoy?</h1>

            <p>
                Soy tu asistente virtual para consultas sobre matrícula, becas, trámites académicos,
                reglamentos, normativas y servicios universitarios de la UTN.
            </p>

            <div class="suggestions">
                <button class="suggestion-chip" type="button" data-text="¿Cuáles son las fechas de matrícula?">
                    Fechas de matrícula
                </button>
                <button class="suggestion-chip" type="button" data-text="¿Cómo solicito una beca?">
                    Solicitud de becas
                </button>
                <button class="suggestion-chip" type="button" data-text="¿Qué trámites administrativos puedo realizar?">
                    Trámites administrativos
                </button>
                <button class="suggestion-chip" type="button" data-text="¿Dónde puedo consultar el calendario académico?">
                    Calendario académico
                </button>
            </div>
        </div>
    `;

    welcomeEl = document.getElementById("welcome");

    session = {
        contactIdentifier: null,
        conversationId:    null,
        lastMessageId:     0,
    };

    localStorage.removeItem("aia_session");
    bindSuggestionChips();
    inputEl.focus();
}

function scrollToBottom() {
    messagesEl.scrollTo({
        top: messagesEl.scrollHeight,
        behavior: "smooth",
    });
}

function escapeHtml(str) {
    return str
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
}

function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

// =========================================================================
// INSTITUTIONAL AUTH LOGIC
// =========================================================================

function updateAuthUI() {
    const studentSaved = localStorage.getItem("utn_student_user");
    const loginBtns = document.querySelectorAll(".login-button, .login-sidebar-btn");
    
    if (studentSaved) {
        const student = JSON.parse(studentSaved);
        const firstName = student.name.split(' ')[0];
        
        loginBtns.forEach(btn => {
            if (btn.classList.contains("login-sidebar-btn")) {
                btn.innerHTML = `<span class="user-icon">🚪</span> <span>Salir (${firstName})</span>`;
            } else {
                btn.textContent = `Salir (${firstName})`;
            }
            btn.classList.remove("btn-outline-primary");
            btn.classList.add("btn-outline-danger");
        });
    } else {
        loginBtns.forEach(btn => {
            if (btn.classList.contains("login-sidebar-btn")) {
                btn.innerHTML = `<span class="user-icon">👤</span> <span>Iniciar sesión</span>`;
            } else {
                btn.textContent = "Iniciar sesión";
            }
            btn.classList.remove("btn-outline-danger");
            btn.classList.add("btn-outline-primary");
        });
    }
}

// Bind click handlers to all login buttons to support toggle (login/logout)
document.querySelectorAll(".login-button, .login-sidebar-btn").forEach(btn => {
    btn.addEventListener("click", () => {
        const studentSaved = localStorage.getItem("utn_student_user");
        if (studentSaved) {
            // Logout routine
            localStorage.removeItem("utn_student_user");
            localStorage.removeItem("aia_session");
            resetChat();
            updateAuthUI();
        } else {
            // Open institutional login modal
            const loginModal = new bootstrap.Modal(document.getElementById("loginModal"));
            loginModal.show();
        }
    });
});

// Handle Login Form Submission
const loginForm = document.getElementById("loginForm");
if (loginForm) {
    loginForm.addEventListener("submit", (e) => {
        e.preventDefault();
        const name = document.getElementById("studentName").value.trim();
        const email = document.getElementById("studentEmail").value.trim();
        const career = document.getElementById("studentCareer").value;
        
        localStorage.setItem("utn_student_user", JSON.stringify({ name, email, career }));
        
        // Hide the modal using Bootstrap API
        const modalElement = document.getElementById("loginModal");
        const modal = bootstrap.Modal.getInstance(modalElement) || new bootstrap.Modal(modalElement);
        modal.hide();
        
        // Reset form inputs
        loginForm.reset();
        
        // Reset current session to recreate contact in Chatwoot with student identity
        localStorage.removeItem("aia_session");
        resetChat();
        updateAuthUI();
    });
}

// Initial UI synchronization
updateAuthUI();
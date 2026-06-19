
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

/* ============================================================
   DOM REFS
   ============================================================ */
const messagesEl = document.getElementById("messages");
const inputEl    = document.getElementById("input");
const sendBtn    = document.getElementById("sendBtn");
const botStatus  = document.getElementById("botStatus");
const welcomeEl  = document.getElementById("welcome");

/* ============================================================
   TEXTAREA AUTO-RESIZE + ACTIVAR BOTÓN
   ============================================================ */
inputEl.addEventListener("input", () => {
    inputEl.style.height = "auto";
    inputEl.style.height = Math.min(inputEl.scrollHeight, 150) + "px";
    sendBtn.disabled = inputEl.value.trim() === "" || isLoading;
});

/* ============================================================
   ENVÍO — Enter (sin Shift) o click en botón
   ============================================================ */
inputEl.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        if (!isLoading) handleSend();
    }
});

sendBtn.addEventListener("click", () => {
    if (!isLoading) handleSend();
});

/* ============================================================
   CHIPS DE SUGERENCIA
   ============================================================ */
document.querySelectorAll(".suggestion-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
        inputEl.value = chip.dataset.text;
        inputEl.dispatchEvent(new Event("input"));
        handleSend();
    });
});

/* ============================================================
   FLUJO PRINCIPAL
   ============================================================ */
async function handleSend() {
    const text = inputEl.value.trim();
    if (!text || isLoading) return;

    if (welcomeEl) welcomeEl.remove();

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

/* ============================================================
   FETCH REPLY — decide entre Chatwoot real o simulación
   ============================================================ */
async function fetchReply(text) {
    if (!API_CONFIG.enabled) {
        return simulatedReply(text);
    }
    await ensureSession();
    return sendViaChatwoot(text);
}

/* ============================================================
   CHATWOOT — INICIALIZAR SESIÓN
   Crea un contacto + conversación la primera vez.
   Las siguientes cargas reutilizan la sesión guardada.
   ============================================================ */
async function ensureSession() {
    const saved = localStorage.getItem("aia_session");
    if (saved) {
        session = JSON.parse(saved);
        return;
    }

    const base = `${API_CONFIG.chatwootUrl}/public/api/v1/inboxes/${API_CONFIG.inboxIdentifier}`;

    // Crear contacto anónimo
    const contactRes = await fetch(`${base}/contacts`, {
        method:  "POST",
        headers: { "Content-Type": "application/json" },
        body:    JSON.stringify({ name: "Estudiante" }),
    });
    if (!contactRes.ok) throw new Error("No se pudo crear contacto en Chatwoot");
    const contact = await contactRes.json();

    // Crear conversación
    const convRes = await fetch(
        `${base}/contacts/${contact.source_id}/conversations`,
        { method: "POST", headers: { "Content-Type": "application/json" } }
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

/* ============================================================
   CHATWOOT — ENVIAR MENSAJE Y ESPERAR RESPUESTA DEL BOT
   ============================================================ */
async function sendViaChatwoot(text) {
    const base  = `${API_CONFIG.chatwootUrl}/public/api/v1/inboxes/${API_CONFIG.inboxIdentifier}`;
    const cPath = `${base}/contacts/${session.contactIdentifier}/conversations/${session.conversationId}`;

    // Enviar mensaje del usuario
    const sendRes = await fetch(`${cPath}/messages`, {
        method:  "POST",
        headers: { "Content-Type": "application/json" },
        body:    JSON.stringify({ content: text, message_type: "outgoing" }),
    });
    if (!sendRes.ok) throw new Error("Error al enviar mensaje a Chatwoot");

    // Esperar respuesta del bot (Phi-3 Mini vía Ollama puede tardar 5-15 s)
    return pollForBotReply(cPath);
}

/* ============================================================
   POLLING — espera la respuesta del bot con reintentos
   Phi-3 Mini en CPU puede tardar hasta 15 s; hacemos hasta 30
   intentos con 1.5 s de intervalo (= 45 s máximo).
   ============================================================ */
async function pollForBotReply(conversationPath, attempt = 0) {
    if (attempt > 30) throw new Error("Tiempo de espera agotado");

    await sleep(1500);

    const res = await fetch(`${conversationPath}/messages`);
    if (!res.ok) throw new Error(`HTTP ${res.status} al obtener mensajes`);

    const data = await res.json();
    // La API pública devuelve { payload: [...] }
    const msgs = Array.isArray(data) ? data : (data.payload ?? []);

    // message_type === 1 son mensajes entrantes (del agente/bot)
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

/* ============================================================
   MODO DEMO — respuestas simuladas mientras la API no está lista
   ============================================================ */
function simulatedReply(userText) {
    const lower = userText.toLowerCase();

    if (lower.includes("matrícula") || lower.includes("matricula") || lower.includes("fecha")) {
        return "Las fechas de matrícula las encontrarás en el calendario académico vigente, disponible en la página oficial de la universidad. Normalmente se abren en enero y julio para cada semestre.";
    }
    if (lower.includes("beca") || lower.includes("ayuda económica") || lower.includes("ayuda economica")) {
        return "Para solicitar una beca debes: (1) consultar los requisitos en Bienestar Estudiantil, (2) completar el formulario en el portal universitario, y (3) entregar los documentos solicitados antes de la fecha límite.";
    }
    if (lower.includes("trámite") || lower.includes("tramite") || lower.includes("administrat")) {
        return "Los trámites administrativos principales incluyen: constancias de estudio, certificados de notas, retiro de materias y solicitudes de equivalencias. Puedes gestionarlos en la ventanilla de Registro o a través del portal estudiantil.";
    }
    if (lower.includes("reglamento") || lower.includes("normativa") || lower.includes("calendario")) {
        return "El reglamento estudiantil, normativas académicas y el calendario del semestre están disponibles en la sección de Documentos Institucionales del sitio web universitario.";
    }

    return `Recibí tu consulta sobre: "${userText}". Cuando conectes Chatwoot con Ollama + Phi-3 Mini, recibirás respuestas basadas en los documentos institucionales indexados con RAG.`;
}

/* ============================================================
   UI HELPERS
   ============================================================ */
function addMessage(text, role, isError = false) {
    const row = document.createElement("div");
    row.className = `msg-row ${role}`;

    const now = new Date().toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" });
    const bubbleClass = isError ? "bubble error" : "bubble";

    row.innerHTML = `
        <div class="msg-inner">
            <div class="${bubbleClass}">${escapeHtml(text)}</div>
            <span class="msg-time">${now}</span>
        </div>`;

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
        </div>`;
    messagesEl.appendChild(row);
    scrollToBottom();
    return row;
}

function setStatus(s) {
    if (s === "thinking") {
        botStatus.textContent = "Procesando...";
        botStatus.className = "bot-status thinking";
    } else {
        botStatus.textContent = "En línea";
        botStatus.className = "bot-status";
    }
}

function scrollToBottom() {
    messagesEl.scrollTo({ top: messagesEl.scrollHeight, behavior: "smooth" });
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

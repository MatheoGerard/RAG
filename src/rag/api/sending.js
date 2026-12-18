const inputEl = document.getElementById("query");
const sendBtn = document.getElementById("send");
const previewEl = document.getElementById("answer_zone");

function createMessage(className, text) {
	const msg = document.createElement("div");
	msg.className = `msg ${className}`;
	msg.textContent = text;
	previewEl.appendChild(msg);
	previewEl.scrollTop = previewEl.scrollHeight;
	return msg;
}

async function sendQuestion() {
	const text = inputEl.value.trim();

	if (!text) {
		return;
	}

	// Ajoute la question et la garde affichée
	createMessage("msg-user", text);
	inputEl.value = "";
	sendBtn.disabled = true;

	// Ajoute l'animation de chargement en attendant la réponse
	const loadingEl = document.createElement("div");
	loadingEl.className = "msg msg-bot msg-loading";
	loadingEl.innerHTML = '<span></span><span></span><span></span>';
	previewEl.appendChild(loadingEl);
	previewEl.scrollTop = previewEl.scrollHeight;

	try {
		const response = await fetch("/ask", {
			method: "POST",
			headers: { "Content-Type": "application/json" },
			body: JSON.stringify({ question: text })
		});

		const data = await response.json();
		const answer = typeof data.answer === "string"
			? data.answer
			: JSON.stringify(data.answer, null, 2);

		// Remplace le loader par la vraie réponse
		loadingEl.classList.remove("msg-loading");
		loadingEl.textContent = answer;
	} catch (err) {
		loadingEl.classList.remove("msg-loading");
		loadingEl.classList.add("msg-error");
		loadingEl.textContent = "Erreur réseau : " + err.message;
	} finally {
		sendBtn.disabled = false;
		previewEl.scrollTop = previewEl.scrollHeight;
		inputEl.focus();
	}
}

sendBtn.addEventListener("click", sendQuestion);

inputEl.addEventListener("keydown", (e) => {
	if (e.key === "Enter") {
		e.preventDefault();
		sendQuestion();
	}
});

const inputEl = document.getElementById("query");
const sendBtn = document.getElementById("send");
const uploadBtn = document.getElementById("uploadBtn");
const fileInput = document.getElementById("fileInput");
const kModeEl = document.getElementById("kMode");
const previewEl = document.getElementById("answer_zone");

function createMessage(className, text) {
	const msg = document.createElement("div");
	msg.className = `msg ${className}`;
	msg.textContent = text;
	previewEl.appendChild(msg);
	previewEl.scrollTop = previewEl.scrollHeight;
	return msg;
}

function createLoadingMessage() {
	const loadingEl = document.createElement("div");
	loadingEl.className = "msg msg-bot msg-loading";
	loadingEl.innerHTML = "<span></span><span></span><span></span>";
	previewEl.appendChild(loadingEl);
	previewEl.scrollTop = previewEl.scrollHeight;
	return loadingEl;
}

async function sendQuestion() {
	const text = inputEl.value.trim();

	if (!text) {
		return;
	}

	createMessage("msg-user", text);
	inputEl.value = "";
	sendBtn.disabled = true;

	const loadingEl = createLoadingMessage();
	const parsedK = kModeEl ? Number.parseInt(kModeEl.value, 10) : 5;
	const k = Number.isFinite(parsedK) && parsedK > 0 ? parsedK : 5;

	try {
		const response = await fetch(`/ask?k=${encodeURIComponent(k)}`, {
			method: "POST",
			headers: { "Content-Type": "application/json" },
			body: JSON.stringify({ question: text })
		});

		const data = await response.json();
		const answer = typeof data.answer === "string"
			? data.answer
			: JSON.stringify(data.answer, null, 2);

		loadingEl.classList.remove("msg-loading");
		loadingEl.textContent = response.ok ? answer : `Erreur : ${data.detail ?? answer}`;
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

async function uploadFiles(files) {
	if (!files || !files.length) {
		return;
	}

	const formData = new FormData();
	for (const file of files) {
		formData.append("files", file);
	}

	uploadBtn.disabled = true;
	const statusEl = createLoadingMessage();

	try {
		const response = await fetch("/upload", {
			method: "POST",
			body: formData
		});

		const data = await response.json();
		statusEl.classList.remove("msg-loading");

		if (response.ok) {
			statusEl.textContent = `Fichier(s) ajouté(s) : ${data.saved.join(", ")}`;
		} else {
			statusEl.classList.add("msg-error");
			statusEl.textContent = `Erreur upload : ${data.detail ?? response.status}`;
		}
	} catch (err) {
		statusEl.classList.remove("msg-loading");
		statusEl.classList.add("msg-error");
		statusEl.textContent = "Erreur réseau : " + err.message;
	} finally {
		uploadBtn.disabled = false;
		fileInput.value = "";
		previewEl.scrollTop = previewEl.scrollHeight;
	}
}

sendBtn.addEventListener("click", sendQuestion);

inputEl.addEventListener("keydown", (e) => {
	if (e.key === "Enter") {
		e.preventDefault();
		sendQuestion();
	}
});

uploadBtn.addEventListener("click", () => fileInput.click());

fileInput.addEventListener("change", () => {
	uploadFiles(fileInput.files);
});

let dragCounter = 0;

window.addEventListener("dragenter", (e) => {
	e.preventDefault();
	dragCounter += 1;
	document.body.classList.add("is-dragover");
});

window.addEventListener("dragover", (e) => {
	e.preventDefault();
});

window.addEventListener("dragleave", () => {
	dragCounter -= 1;
	if (dragCounter <= 0) {
		dragCounter = 0;
		document.body.classList.remove("is-dragover");
	}
});

window.addEventListener("drop", (e) => {
	e.preventDefault();
	dragCounter = 0;
	document.body.classList.remove("is-dragover");
	uploadFiles(e.dataTransfer?.files);
});

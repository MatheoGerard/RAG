const inputEl = document.getElementById("query");
const sendBtn = document.getElementById("send");
const previewEl = document.getElementById("answer_zone");

sendBtn.addEventListener("click", async () => {
	const text = inputEl.value.trim();

	if (!text) {
		previewEl.textContent = "Champ vide.";
		return;
	}

	previewEl.textContent = text;

	inputEl.value = "";

	try {
		const response = await fetch("/ask", {
			method: "POST",
			headers: { "Content-Type": "application/json" },
			body: JSON.stringify({ question: text })
		});

		const data = await response.json();
		previewEl.textContent = JSON.stringify(data["answer"], null, 2);
	} catch (err) {
		previewEl.textContent = "Erreur réseau : " + err.message;
	}
});

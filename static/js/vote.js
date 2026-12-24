// Oyu sayfayı yenilemeden gönderir. JavaScript yoksa form normal biçimde çalışır.
(function () {
  // Oylar sırayla gider: misafirin ilk oyu çerezi alır, sonraki oy aynı kimliği kullanır.
  let queue = Promise.resolve();

  document.addEventListener("submit", (event) => {
    const form = event.target;
    if (!form.matches(".vote-form") || !event.submitter) return;
    event.preventDefault();

    // Kapalı düğmenin değeri gönderilmez; veriyi kilitlemeden önce topla.
    const data = new FormData(form);
    data.set(event.submitter.name, event.submitter.value);
    const card = form.closest(".poll-card");
    setLocked(form, true);
    showNotice(card, "");
    queue = queue.then(() => send(form, card, data));
  });

  async function send(form, card, data) {
    let message = "Bağlantı kurulamadı. Tekrar dener misin?";
    try {
      const response = await fetch(form.action, {
        method: "POST",
        body: data,
        headers: { "X-Requested-With": "fetch" },
      });
      if (response.ok) {
        const template = document.createElement("template");
        template.innerHTML = await response.text();
        const newCard = template.content.querySelector(".poll-card");
        newCard.classList.add("just-voted"); // Dolgu animasyonunu başlatır.
        card.replaceWith(newCard);
        // Basılan düğme yok oldu; klavye ve ekran okuyucu kartta kalsın.
        newCard.tabIndex = -1;
        newCard.focus({ preventScroll: true });
        return;
      }
      message = "Oyun kaydedilemedi. Sayfayı yenileyip tekrar dene.";
    } catch {
      // Ağ hatası: varsayılan mesaj gösterilir.
    }
    setLocked(form, false);
    showNotice(card, message);
  }

  function setLocked(form, locked) {
    form.querySelectorAll("button").forEach((button) => (button.disabled = locked));
    form.setAttribute("aria-busy", locked);
  }

  function showNotice(card, message) {
    const notice = card.querySelector(".notice");
    notice.textContent = message;
    notice.hidden = !message;
  }
})();

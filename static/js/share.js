// Telefonda paylaşım menüsünü açar, diğerlerinde bağlantıyı kopyalar.
(function () {
  document.documentElement.classList.add("js");
  const isTouch = window.matchMedia("(pointer: coarse)").matches;

  document.addEventListener("click", async (event) => {
    const button = event.target.closest(".share-button");
    if (!button) return;
    const url = new URL(button.dataset.url, location.origin).href;

    if (isTouch && navigator.share) {
      try {
        await navigator.share({ title: button.dataset.title, url });
        return;
      } catch (error) {
        if (error.name === "AbortError") return; // Kişi vazgeçti.
      }
    }
    try {
      await navigator.clipboard.writeText(url);
    } catch {
      window.prompt("Bağlantıyı kopyala:", url);
      return;
    }
    const label = button.firstElementChild;
    label.textContent = "Bağlantı kopyalandı";
    setTimeout(() => (label.textContent = "Paylaş"), 2000);
  });
})();

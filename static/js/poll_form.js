// JavaScript yoksa 5 alanın tamamı görünür. Varsa 2 alanla başlar, 5'e kadar çıkar.
(function () {
  const MIN = 2;
  const rows = [...document.querySelectorAll("#poll-form .option-row")];
  const inputs = rows.map((row) => row.querySelector("input"));
  const addButton = document.getElementById("add-option");

  const lastFilled = inputs.findLastIndex((input) => input.value.trim());
  let visible = Math.max(MIN, lastFilled + 1);

  const removeButtons = rows.map((row, index) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "link-button";
    button.textContent = "Kaldır";
    button.setAttribute("aria-label", `${index + 1}. seçeneği kaldır`);
    button.addEventListener("click", () => remove(index));
    row.append(button);
    return button;
  });

  function render() {
    rows.forEach((row, index) => (row.hidden = index >= visible));
    removeButtons.forEach((button) => (button.hidden = visible <= MIN));
    addButton.hidden = visible >= rows.length;
  }

  function remove(index) {
    // Sonraki yazıları birer yukarı kaydır, en alttaki alanı gizle.
    for (let i = index; i < visible - 1; i++) inputs[i].value = inputs[i + 1].value;
    inputs[visible - 1].value = "";
    visible -= 1;
    // Hata mesajları artık başka bir yazının yanında kalabilir.
    rows.forEach((row) => row.querySelector(".errorlist")?.remove());
    inputs.forEach((input) => input.removeAttribute("aria-invalid"));
    render();
    inputs[Math.min(index, visible - 1)].focus();
  }

  addButton.addEventListener("click", () => {
    visible += 1;
    render();
    inputs[visible - 1].focus();
  });

  render();
})();

for (const form of document.querySelectorAll(".ex-form")) {
  const series = form.elements.serie;
  const field = form.elements.expectativa;
  function update() {
    const last = series.value === "EM-3ª série";
    field.disabled = last;
    field.closest("details").hidden = last;
  }
  series.addEventListener("change", update);
  update();
}

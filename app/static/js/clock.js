const clock = document.querySelector("[data-clock]");
if (clock) {
  const renderTime = () => {
    clock.textContent = new Date().toLocaleString("es", {
      dateStyle: "short",
      timeStyle: "medium",
    });
  };
  renderTime();
  window.setInterval(renderTime, 1000);
}

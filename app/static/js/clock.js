const clock = document.querySelector("[data-clock]");
const date = document.querySelector("[data-date]");
if (clock && date) {
  const timeFormat = new Intl.DateTimeFormat("es", { timeStyle: "short", hourCycle: "h23" });
  const dateFormat = new Intl.DateTimeFormat("es", { dateStyle: "full" });
  const renderTime = () => {
    const now = new Date();
    clock.textContent = timeFormat.format(now);
    date.textContent = dateFormat.format(now);
  };
  renderTime();
  window.setInterval(renderTime, 1000);
}

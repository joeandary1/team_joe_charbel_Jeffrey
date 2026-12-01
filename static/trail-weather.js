/* Loads the forecast for the chosen hiking date from /api/weather/<trail_id>. */
(() => {
  const panel = document.querySelector(".trail-weather");
  if (!panel) return;

  const url = panel.dataset.weatherUrl;
  const input = panel.querySelector("#hike-date");
  const body = panel.querySelector("[data-weather-body]");
  const status = panel.querySelector("[data-weather-status]");
  const field = name => panel.querySelector("[data-weather-" + name + "]");

  // The API forecasts today through 6 days ahead, in Beirut time.
  function beirutDate(offsetDays) {
    const now = new Date(Date.now() + offsetDays * 86400000);
    return new Intl.DateTimeFormat("en-CA", {timeZone: "Asia/Beirut"}).format(now);
  }
  input.min = beirutDate(0);
  input.max = beirutDate(6);
  input.value = input.min;

  const iconFor = window.LebTrailsWeatherIcon;

  const temp = value => value == null ? "\u2014" : Number(value).toFixed(1) + "\u00b0C";
  const clock = value => typeof value === "string" && value.length >= 16 ? value.slice(11, 16) : "\u2014";

  let requestId = 0;

  async function load() {
    const date = input.value;
    if (!date || date < input.min || date > input.max) {
      body.hidden = true;
      status.classList.add("is-error");
      status.textContent = "Choose a date between today and 6 days from now.";
      return;
    }

    const id = ++requestId;
    status.classList.remove("is-error");
    status.textContent = "Loading the forecast\u2026";
    panel.setAttribute("aria-busy", "true");

    try {
      const response = await fetch(url + "?date=" + encodeURIComponent(date), {headers: {Accept: "application/json"}});
      const data = await response.json().catch(() => ({}));
      if (id !== requestId) return;            // a newer date was picked meanwhile
      if (!response.ok || !data.weather) throw new Error(data.error || "Weather is unavailable right now.");

      const w = data.weather;
      field("icon").innerHTML = iconFor(w.weather_code);
      field("desc").textContent = w.weather_description || "Forecast";
      field("max").textContent = temp(w.temperature_max);
      field("min").textContent = temp(w.temperature_min);
      field("rain").textContent = w.precipitation_probability == null ? "\u2014" : w.precipitation_probability + "%";
      field("sunrise").textContent = clock(w.sunrise);
      field("sunset").textContent = clock(w.sunset);
      body.hidden = false;
      status.textContent = "";
    } catch (error) {
      if (id !== requestId) return;
      body.hidden = true;
      status.classList.add("is-error");
      status.textContent = error.message || "Weather is unavailable right now.";
    } finally {
      if (id === requestId) panel.removeAttribute("aria-busy");
    }
  }

  input.addEventListener("change", load);
  load();
})();

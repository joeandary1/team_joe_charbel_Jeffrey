/* Adds a "Today" weather strip to each homepage trail card.
   Reads the trail id from the card's link (/trails/<id>) and asks /api/weather/<id>. */
(() => {
  const cards = document.querySelectorAll(".featured-card");
  if (!cards.length || !window.LebTrailsWeatherIcon) return;

  const today = new Intl.DateTimeFormat("en-CA", {timeZone: "Asia/Beirut"}).format(new Date());
  const round = value => value == null ? "\u2014" : Math.round(value) + "\u00b0";
  const drop = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M12 3s6 7 6 11a6 6 0 0 1-12 0c0-4 6-11 6-11z"/></svg>';

  cards.forEach(card => {
    const match = (card.getAttribute("href") || "").match(/\/trails\/(\d+)/);
    if (!match) return;

    // Reserve the strip's space right away so the card doesn't jump when data arrives.
    const strip = document.createElement("div");
    strip.className = "card-weather is-loading";
    strip.innerHTML =
      '<span class="card-weather-icon" aria-hidden="true"></span>' +
      '<span class="card-weather-text"><strong>Today</strong><span>Loading forecast\u2026</span></span>' +
      '<span class="card-weather-rain"></span>';
    card.appendChild(strip);

    fetch("/api/weather/" + match[1] + "?date=" + today, {headers: {Accept: "application/json"}})
      .then(response => response.ok ? response.json() : Promise.reject())
      .then(data => {
        const w = data.weather;
        if (!w) throw new Error();
        strip.classList.remove("is-loading");
        strip.querySelector(".card-weather-icon").innerHTML = window.LebTrailsWeatherIcon(w.weather_code);
        strip.querySelector(".card-weather-text").innerHTML =
          "<strong>Today \u00b7 " + (w.weather_description || "Forecast") + "</strong>" +
          "<span>H " + round(w.temperature_max) + "&ensp;L " + round(w.temperature_min) + "</span>";
        if (w.precipitation_probability != null) {
          strip.querySelector(".card-weather-rain").innerHTML =
            drop + '<span><span class="sr-only">Chance of rain </span>' + w.precipitation_probability + "%</span>";
        }
      })
      .catch(() => {
        strip.classList.remove("is-loading");
        strip.classList.add("is-unavailable");
        strip.querySelector(".card-weather-text span").textContent = "Forecast unavailable";
      });
  });
})();

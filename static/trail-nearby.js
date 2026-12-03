/* "Trails near me": ask for the visitor's location, then reload the trail
   list sorted by distance (?near=lat,lon). The position is rounded to about
   100 m and only used for this sort; it is not saved. */
(() => {
  const banner = document.querySelector("[data-near-ask]");
  if (!banner) return;
  const text = banner.querySelector("[data-near-text]");
  const fail = message => {
    banner.classList.add("is-error");
    text.textContent = message;
    const back = document.createElement("a");
    back.href = banner.dataset.url;
    back.textContent = "Show all trails";
    banner.append(back);
  };

  if (!("geolocation" in navigator)) {
    fail("Your browser can't share its location, so trails are shown in the usual order.");
    return;
  }
  navigator.geolocation.getCurrentPosition(
    position => {
      const lat = position.coords.latitude.toFixed(3);
      const lon = position.coords.longitude.toFixed(3);
      const url = new URL(banner.dataset.url, location.href);
      url.searchParams.set("near", lat + "," + lon);
      location.replace(url);
    },
    error => {
      const messages = {
        1: "Location access was denied, so trails are shown in the usual order. Allow it in your browser settings to see the nearest trails.",
        2: "Your location isn't available right now, so trails are shown in the usual order.",
        3: "Finding your location took too long, so trails are shown in the usual order."
      };
      fail(messages[error.code] || "We couldn't get your location.");
    },
    {enableHighAccuracy: false, timeout: 15000, maximumAge: 300000}
  );
})();

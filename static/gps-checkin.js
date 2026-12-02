// GPS check-in 
// When a .gps-checkin form is sent, ask the browser for its position, put it in the
// hidden lat / lon / accuracy fields, then send the form. The server checks everything.
document.querySelectorAll("form.gps-checkin").forEach(function (form) {
  form.addEventListener("submit", function (event) {
    event.preventDefault();                       // wait: we need the position first
    var button = form.querySelector("button");
    var status = form.parentElement.querySelector(".gps-status");
    function say(text) { if (status) { status.textContent = text; } }

    if (!("geolocation" in navigator)) {
      say("Your browser can't share its location.");
      return;
    }

    button.disabled = true;
    say("Getting your location…");

    navigator.geolocation.getCurrentPosition(
      function (position) {                       // success
        form.elements.lat.value = position.coords.latitude;
        form.elements.lon.value = position.coords.longitude;
        form.elements.accuracy.value = position.coords.accuracy;
        say("Location found, checking in…");
        form.submit();                            // sends the form for real
      },
      function (error) {                          // failure
        button.disabled = false;
        var messages = {
          1: "Location access was denied. Allow it in your browser settings and try again.",
          2: "Your position isn't available right now. Move to an open spot and try again.",
          3: "Getting your location took too long. Try again."
        };
        say(messages[error.code] || "We couldn't get your location.");
      },
      { enableHighAccuracy: true, timeout: 20000, maximumAge: 0 }
    );
  });
});
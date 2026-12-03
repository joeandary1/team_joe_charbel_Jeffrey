/* Ask before sending any form that has a data-confirm message
   (e.g. logging a hike after the daily points limit is reached). */
document.querySelectorAll("form[data-confirm]").forEach(function (form) {
  form.addEventListener("submit", function (event) {
    if (!window.confirm(form.dataset.confirm)) event.preventDefault();
  });
});

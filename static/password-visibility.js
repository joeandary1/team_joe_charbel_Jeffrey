document.querySelectorAll(".pw .eye").forEach(function (button) {
  const input = button.parentElement.querySelector("input");
  button.setAttribute("aria-controls", input.id);
  button.addEventListener("click", function () {
    const show = input.type === "password";
    input.type = show ? "text" : "password";
    button.classList.toggle("showing", show);
    const label = show ? "Hide password" : "Show password";
    button.setAttribute("aria-label", label);
    button.title = label;
    input.focus();
  });
});

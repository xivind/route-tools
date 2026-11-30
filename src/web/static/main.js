(function () {
  "use strict";

  var TOAST_MS = 6000;

  function updateScale(input) {
    var field = input.closest(".field");
    var out = field && field.querySelector("[data-scale-value]");
    if (out) out.textContent = input.value + " %";
  }

  function bindScale(root) {
    (root || document).querySelectorAll('input[name="map_scale"]').forEach(function (input) {
      if (input.dataset.scaleBound) return;
      input.dataset.scaleBound = "1";
      input.addEventListener("input", function () { updateScale(input); });
      updateScale(input);
    });
  }

  function startToast(toast) {
    if (toast.dataset.timerStarted) return;
    toast.dataset.timerStarted = "1";
    var left = TOAST_MS;
    var since = Date.now();
    var timer = null;
    function remove() { toast.remove(); }
    function run() { since = Date.now(); timer = setTimeout(remove, left); }
    function pause() {
      if (timer === null) return;
      clearTimeout(timer);
      timer = null;
      left -= Date.now() - since;
    }
    function resume() { if (timer === null) run(); }
    run();
    toast.addEventListener("mouseenter", pause);
    toast.addEventListener("mouseleave", resume);
    toast.addEventListener("focusin", pause);
    toast.addEventListener("focusout", resume);
  }

  function bindToasts(root) {
    (root || document).querySelectorAll(".toast").forEach(startToast);
  }

  function bind(root) {
    bindScale(root);
    bindToasts(root);
  }

  document.addEventListener("click", function (event) {
    var button = event.target.closest("[data-remove]");
    if (!button) return;
    var target = button.closest(button.dataset.remove);
    if (target) target.remove();
  });

  function onReady() { bind(document); }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", onReady);
  } else {
    onReady();
  }
  document.addEventListener("htmx:load", function (event) { bind(event.target); });
})();

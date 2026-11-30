(function () {
  "use strict";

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

  function onReady() {
    bindScale(document);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", onReady);
  } else {
    onReady();
  }
  document.addEventListener("htmx:load", function (event) { bindScale(event.target); });
})();

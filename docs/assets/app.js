(function () {
  "use strict";

  // Mobile menu
  var toggle = document.querySelector(".menu-toggle");
  var menu = document.getElementById("menu");
  if (toggle && menu) {
    var closeMenu = function () {
      menu.classList.remove("open");
      toggle.setAttribute("aria-expanded", "false");
    };
    toggle.addEventListener("click", function () {
      var open = menu.classList.toggle("open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
    menu.addEventListener("click", function (event) {
      if (event.target.closest("a")) closeMenu();
    });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && menu.classList.contains("open")) {
        closeMenu();
        toggle.focus();
      }
    });
  }

  // The English pages share this script with the Portuguese ones.
  var labels = document.documentElement.lang === "en"
    ? { copy: "Copy", block: "Copy this block", done: "Copied", failed: "Select and copy" }
    : { copy: "Copiar", block: "Copiar este bloco", done: "Copiado", failed: "Seleccione e copie" };

  // Every code block is a prompt: give it a copy button.
  // Hand-written blocks already sit inside .promptbox and stay as they are.
  var counter = 0;
  document.querySelectorAll("pre").forEach(function (block) {
    if (block.closest(".promptbox")) return;
    if (!block.id) block.id = "block-" + counter++;
    var box = document.createElement("div");
    box.className = "promptbox";
    block.parentNode.insertBefore(box, block);
    box.appendChild(block);
    var button = document.createElement("button");
    button.type = "button";
    button.className = "copy";
    button.setAttribute("data-copy", "#" + block.id);
    button.setAttribute("aria-label", labels.block);
    button.textContent = labels.copy;
    box.appendChild(button);
  });

  // Copy buttons
  document.querySelectorAll("[data-copy]").forEach(function (button) {
    button.addEventListener("click", function () {
      var target = document.querySelector(button.getAttribute("data-copy"));
      if (!target) return;
      var text = target.innerText || target.textContent || "";
      var done = function () {
        var before = button.textContent;
        button.textContent = labels.done;
        button.setAttribute("data-state", "done");
        setTimeout(function () {
          button.textContent = before;
          button.removeAttribute("data-state");
        }, 1800);
      };
      var failed = function () {
        button.textContent = labels.failed;
        var panel = target.closest("details");
        if (panel) panel.open = true;
        window.getSelection().selectAllChildren(target);
        target.scrollIntoView({ block: "nearest" });
      };
      function fallback() {
        var area = document.createElement("textarea");
        area.value = text;
        document.body.appendChild(area);
        area.select();
        var copied = false;
        try { copied = document.execCommand("copy"); } catch (e) { /* Manual selection below. */ }
        area.remove();
        if (copied) done();
        else failed();
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done, fallback);
      } else {
        fallback();
      }
    });
  });

  // Source filters
  var filters = document.querySelectorAll("[data-filter]");
  var sources = document.querySelectorAll(".source");
  if (filters.length && sources.length) {
    var apply = function (value) {
      var visible = 0;
      sources.forEach(function (f) {
        var show = value === "all" ||
          f.getAttribute("data-level") === value ||
          f.getAttribute("data-region") === value;
        f.classList.toggle("hidden", !show);
        if (show) visible++;
      });
      var sourceCounter = document.getElementById("source-count");
      if (sourceCounter) sourceCounter.textContent = visible;
      filters.forEach(function (b) {
        b.setAttribute("aria-pressed", b.getAttribute("data-filter") === value ? "true" : "false");
      });
    };
    filters.forEach(function (button) {
      button.addEventListener("click", function () { apply(button.getAttribute("data-filter")); });
    });
  }

  // Mark the current link in the menu
  var here = location.pathname.replace(/index\.html$/, "");
  document.querySelectorAll("nav.menu a").forEach(function (a) {
    var destination = new URL(a.href, location.origin).pathname.replace(/index\.html$/, "");
    if (destination === here) a.setAttribute("aria-current", "page");
  });
})();

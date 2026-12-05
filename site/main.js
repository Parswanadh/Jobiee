(function () {
  // Announce copy results for screen readers.
  var live = document.createElement("div");
  live.setAttribute("aria-live", "polite");
  live.className = "visually-hidden";
  document.body.appendChild(live);

  // Copy buttons for install commands.
  document.querySelectorAll("[data-copy-target]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var target = document.getElementById(btn.getAttribute("data-copy-target"));
      if (!target) return;
      var text = target.textContent.trim();
      function done() {
        var original = btn.textContent;
        btn.textContent = "Copied";
        live.textContent = "Install command copied";
        setTimeout(function () { btn.textContent = original; }, 1500);
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done, function () { fallback(); });
      } else {
        fallback();
      }
      function fallback() {
        var ta = document.createElement("textarea");
        ta.value = text;
        document.body.appendChild(ta);
        ta.select();
        try { document.execCommand("copy"); done(); } catch (e) { /* noop */ }
        document.body.removeChild(ta);
      }
    });
  });

  // Mobile nav toggle.
  var toggle = document.querySelector(".nav-toggle");
  var links = document.getElementById("nav-links");
  if (toggle && links) {
    function setOpen(open) {
      links.setAttribute("data-open", open ? "true" : "false");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      toggle.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    }
    setOpen(false);
    toggle.addEventListener("click", function () {
      setOpen(links.getAttribute("data-open") !== "true");
    });
    links.querySelectorAll("a").forEach(function (a) {
      a.addEventListener("click", function () { setOpen(false); });
    });
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape" && links.getAttribute("data-open") === "true") {
        setOpen(false);
        toggle.focus();
      }
    });
  }

  // Demo GIF: pausable, and paused by default under reduced motion.
  var media = document.getElementById("demo-media");
  var demoBtn = document.getElementById("demo-toggle");
  if (media && demoBtn) {
    var poster = media.getAttribute("data-poster");
    var gif = media.getAttribute("data-gif");
    var playing = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    function setPlaying(next) {
      playing = next;
      media.src = playing ? gif : poster;
      demoBtn.textContent = playing ? "Pause demo" : "Play demo";
      demoBtn.setAttribute("aria-pressed", playing ? "true" : "false");
    }
    setPlaying(playing);
    demoBtn.addEventListener("click", function () { setPlaying(!playing); });
  }

  // Smooth scroll respects reduced motion.
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  document.querySelectorAll('a[href^="#"]').forEach(function (a) {
    a.addEventListener("click", function (ev) {
      var id = a.getAttribute("href");
      if (id.length < 2) return;
      var el = document.querySelector(id);
      if (!el) return;
      ev.preventDefault();
      el.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
      if (history.pushState) history.pushState(null, "", id);
    });
  });
})();

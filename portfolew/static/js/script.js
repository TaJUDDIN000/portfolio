document.addEventListener("DOMContentLoaded", function () {
  /* ---- Mobile nav toggle ---- */
  var toggle = document.getElementById("navToggle");
  var links = document.getElementById("navLinks");
  if (toggle && links) {
    toggle.addEventListener("click", function () {
      var isOpen = links.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", isOpen ? "true" : "false");
    });
    links.querySelectorAll("a").forEach(function (link) {
      link.addEventListener("click", function () {
        links.classList.remove("is-open");
        toggle.setAttribute("aria-expanded", "false");
      });
    });
  }

  /* ---- Count a stat number up from 0 to its target, keeping any
     suffix like "+" or "%" ---- */
  function animateStatValue(el) {
    var raw = (el.getAttribute("data-count") || el.textContent || "").trim();
    var match = raw.match(/^(\d+)(.*)$/);
    if (!match) return; // nothing numeric to count (e.g. plain text)

    var target = parseInt(match[1], 10);
    var suffix = match[2] || "";
    var duration = 1100;
    var startTime = null;

    function step(timestamp) {
      if (startTime === null) startTime = timestamp;
      var progress = Math.min((timestamp - startTime) / duration, 1);
      var eased = 1 - Math.pow(1 - progress, 3); // ease-out cubic
      var current = Math.round(eased * target);
      el.textContent = current + suffix;
      if (progress < 1) {
        requestAnimationFrame(step);
      } else {
        el.textContent = target + suffix;
      }
    }
    requestAnimationFrame(step);
  }

  /* ---- Scroll reveal + progress bar fill + stat count-up, once each element is visible ---- */
  var revealEls = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window) {
    var observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");

            var bar = entry.target.querySelector(".progress-fill");
            if (bar) {
              var target = bar.getAttribute("data-target") || 0;
              requestAnimationFrame(function () {
                bar.style.width = target + "%";
              });
            }

            entry.target.querySelectorAll(".stat-value").forEach(animateStatValue);

            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.15 }
    );
    revealEls.forEach(function (el) { observer.observe(el); });
  } else {
    // Fallback: just show everything and fill bars/stats immediately.
    revealEls.forEach(function (el) { el.classList.add("is-visible"); });
    document.querySelectorAll(".progress-fill").forEach(function (bar) {
      bar.style.width = (bar.getAttribute("data-target") || 0) + "%";
    });
    document.querySelectorAll(".stat-value").forEach(function (el) {
      var raw = (el.getAttribute("data-count") || el.textContent || "").trim();
      el.textContent = raw;
    });
  }

  /* ---- Glow on the hero name: sweeps across on its own, all the
     time, on every device — and if the mouse moves over it, follows
     the cursor instead until the mouse leaves. ---- */
  var heroName = document.getElementById("heroName");
  if (heroName) {
    var isHovering = false;

    heroName.addEventListener("mousemove", function (e) {
      isHovering = true;
      var rect = heroName.getBoundingClientRect();
      var mx = ((e.clientX - rect.left) / rect.width) * 100;
      var my = ((e.clientY - rect.top) / rect.height) * 100;
      heroName.style.setProperty("--mx", mx + "%");
      heroName.style.setProperty("--my", my + "%");
      heroName.classList.add("is-glowing");
    });
    heroName.addEventListener("mouseleave", function () {
      isHovering = false;
    });

    // Automatic sweep, always running, regardless of the mouse.
    var sweepStart = null;
    var sweepDuration = 2600;
    function sweep(timestamp) {
      if (sweepStart === null) sweepStart = timestamp;
      if (!isHovering) {
        var elapsed = (timestamp - sweepStart) % (sweepDuration + 1200);
        if (elapsed <= sweepDuration) {
          var progress = elapsed / sweepDuration;
          heroName.style.setProperty("--mx", (progress * 100) + "%");
          heroName.classList.add("is-glowing");
        } else {
          heroName.classList.remove("is-glowing");
        }
      }
      requestAnimationFrame(sweep);
    }
    requestAnimationFrame(sweep);
  }

  /* ---- Admin "Edit Profile" form: add / remove repeatable rows ---- */
  document.querySelectorAll(".add-row").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var list = document.getElementById(btn.getAttribute("data-target"));
      var template = document.getElementById(btn.getAttribute("data-template"));
      if (!list || !template) return;
      var clone = template.content.cloneNode(true);
      list.appendChild(clone);
    });
  });

  document.addEventListener("click", function (e) {
    if (e.target.classList.contains("row-remove")) {
      var row = e.target.closest(".repeat-row");
      if (row) row.remove();
    }
  });

  /* ---- Project filter tabs ---- */
  var tabs = document.querySelectorAll(".filter-tab");
  var cards = document.querySelectorAll(".project-card");
  tabs.forEach(function (tab) {
    tab.addEventListener("click", function () {
      tabs.forEach(function (t) { t.classList.remove("is-active"); });
      tab.classList.add("is-active");

      var filter = tab.getAttribute("data-filter");
      cards.forEach(function (card) {
        var status = card.getAttribute("data-status");
        var show = filter === "all" || status === filter;
        card.style.display = show ? "" : "none";
      });
    });
  });
});

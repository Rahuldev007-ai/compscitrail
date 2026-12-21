/* Page-specific light interactions (accordions, filters, roadmap drawer, reader, plans, changelog) */
const PagesHelper = (function () {
  function toggleAccordion(btn) {
    const panel = btn.nextElementSibling;
    const expanded = btn.getAttribute("aria-expanded") === "true";
    btn.setAttribute("aria-expanded", String(!expanded));
    if (panel) panel.classList.toggle("hidden", expanded);
  }

  function initFaqFilter() {
    const input = document.getElementById("faq-search");
    const empty = document.getElementById("faq-empty");
    if (!input) return;

    input.addEventListener("input", function () {
      const q = input.value.trim().toLowerCase();
      let visibleTotal = 0;

      document.querySelectorAll(".faq-group").forEach(function (group) {
        let groupVisible = 0;
        group.querySelectorAll(".faq-item").forEach(function (item) {
          const text = item.textContent.toLowerCase();
          const match = !q || text.includes(q);
          item.classList.toggle("hidden", !match);
          if (match) {
            groupVisible += 1;
            visibleTotal += 1;
          }
        });
        group.classList.toggle("hidden", groupVisible === 0);
      });

      if (empty) empty.classList.toggle("hidden", visibleTotal > 0);
    });
  }

  function initResourceFilters() {
    const search = document.getElementById("resource-search");
    const level = document.getElementById("resource-level");
    const empty = document.getElementById("resource-empty");
    const rows = document.querySelectorAll(".resource-row");
    let activeType = "all";

    function apply() {
      const q = (search ? search.value : "").trim().toLowerCase();
      const lvl = level ? level.value : "all";
      let count = 0;

      rows.forEach(function (row) {
        const typeOk = activeType === "all" || row.getAttribute("data-type") === activeType;
        const levelOk = lvl === "all" || row.getAttribute("data-level") === lvl;
        const textOk = !q || (row.getAttribute("data-text") || "").includes(q);
        const show = typeOk && levelOk && textOk;
        row.classList.toggle("hidden", !show);
        if (show) count += 1;
      });

      if (empty) empty.classList.toggle("hidden", count > 0);
    }

    document.querySelectorAll(".sidebar-filter-btn").forEach(function (btn) {
      btn.addEventListener("click", function () {
        document.querySelectorAll(".sidebar-filter-btn").forEach(function (b) {
          b.classList.remove("is-active");
        });
        btn.classList.add("is-active");
        activeType = btn.getAttribute("data-type") || "all";
        apply();
      });
    });

    if (search) search.addEventListener("input", apply);
    if (level) level.addEventListener("change", apply);
  }

  function openRoadmapDrawer(btn) {
    const drawer = document.getElementById("roadmap-drawer");
    const backdrop = document.getElementById("roadmap-backdrop");
    if (!drawer || !backdrop) return;

    document.getElementById("drawer-step").textContent = "Step " + btn.getAttribute("data-node-step");
    document.getElementById("drawer-title").textContent = btn.getAttribute("data-node-title");
    document.getElementById("drawer-summary").textContent = btn.getAttribute("data-node-summary");

    const tracksContainer = document.getElementById("drawer-tracks");
    const tracks = window.ROADMAP_TRACKS || [];
    if (tracks.length) {
      tracksContainer.innerHTML = tracks
        .map(function (t) {
          return `<a href="/curriculum/" class="card" style="padding: 1rem;">
            <strong>${UIHelper.escapeHtml(t.title)}</strong>
            <div class="muted" style="font-size: 0.85rem;">${t.topics_count} topics</div>
          </a>`;
        })
        .join("");
    } else {
      tracksContainer.innerHTML = '<a href="/curriculum/" class="btn btn-secondary btn--sm">Browse Curriculum</a>';
    }

    drawer.classList.add("is-open");
    drawer.setAttribute("aria-hidden", "false");
    backdrop.classList.remove("hidden");
  }

  function closeRoadmapDrawer() {
    const drawer = document.getElementById("roadmap-drawer");
    const backdrop = document.getElementById("roadmap-backdrop");
    if (!drawer || !backdrop) return;
    drawer.classList.remove("is-open");
    drawer.setAttribute("aria-hidden", "true");
    backdrop.classList.add("hidden");
  }

  function initGuideReader() {
    const article = document.getElementById("guide-article");
    const tocList = document.getElementById("guide-toc-list");
    const progress = document.getElementById("reading-progress");

    if (article && tocList) {
      article.querySelectorAll(".guide-content h2").forEach(function (h2, idx) {
        if (!h2.id) h2.id = "section-" + (idx + 1);
        const li = document.createElement("li");
        const a = document.createElement("a");
        a.href = "#" + h2.id;
        a.textContent = h2.textContent;
        li.appendChild(a);
        tocList.appendChild(li);
      });

      article.querySelectorAll("pre").forEach(function (pre) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "copy-code-btn";
        btn.textContent = "Copy";
        btn.addEventListener("click", function () {
          const code = pre.querySelector("code");
          if (navigator.clipboard && code) {
            navigator.clipboard.writeText(code.textContent);
            btn.textContent = "Copied";
            setTimeout(function () { btn.textContent = "Copy"; }, 1500);
          }
        });
        pre.appendChild(btn);
      });
    }

    if (progress) {
      window.addEventListener("scroll", function () {
        const doc = document.documentElement;
        const max = doc.scrollHeight - doc.clientHeight;
        const pct = max > 0 ? Math.min(100, (window.scrollY / max) * 100) : 0;
        progress.style.width = pct + "%";
      });
    }
  }

  function setBilling(interval, btn) {
    document.querySelectorAll(".billing-toggle .chip").forEach(function (c) {
      c.classList.remove("is-active");
    });
    btn.classList.add("is-active");
    document.querySelectorAll(".plan-price").forEach(function (el) {
      el.textContent = el.getAttribute("data-" + interval) || el.textContent;
    });
  }

  function initChangelogFeed() {
    const feed = document.getElementById("changelog-feed");
    const moreWrap = document.getElementById("changelog-more-wrap");
    const moreBtn = document.getElementById("changelog-load-more");
    if (!feed) return;

    let nextUrl = "/api/public/announcements/";

    async function loadPage(url, append) {
      try {
        const data = await ApiHelper.get(url);
        const items = data.results || data || [];
        nextUrl = data.next ? new URL(data.next).pathname + new URL(data.next).search : null;

        const html = items
          .map(function (item) {
            const title = item.title || "";
            let tag = "New";
            if (title.toLowerCase().startsWith("improved")) tag = "Improved";
            if (title.toLowerCase().startsWith("fix")) tag = "Fix";
            const dateStr = item.created_at ? new Date(item.created_at).toLocaleDateString() : "";
            return `
              <article class="card changelog-entry">
                <div>
                  <span class="eyebrow">${UIHelper.escapeHtml(dateStr)}</span>
                  <div><span class="badge badge--accent">${tag}</span></div>
                </div>
                <div>
                  <h3>${UIHelper.escapeHtml(title)}</h3>
                  <p class="muted" style="margin: 0;">${UIHelper.escapeHtml(item.summary || "")}</p>
                </div>
              </article>`;
          })
          .join("");

        if (append) {
          feed.insertAdjacentHTML("beforeend", html);
        } else {
          feed.innerHTML = html || '<div class="card" style="text-align:center;"><h3>No <span class="em">announcements</span> yet</h3></div>';
        }

        if (moreWrap) moreWrap.classList.toggle("hidden", !nextUrl);
      } catch (err) {
        feed.innerHTML = `<div class="card"><p class="form-error">${UIHelper.escapeHtml(err.message)}</p></div>`;
      }
    }

    if (moreBtn) {
      moreBtn.addEventListener("click", function () {
        if (nextUrl) loadPage(nextUrl, true);
      });
    }

    loadPage(nextUrl, false);
  }

  return {
    toggleAccordion,
    initFaqFilter,
    initResourceFilters,
    openRoadmapDrawer,
    closeRoadmapDrawer,
    initGuideReader,
    setBilling,
    initChangelogFeed,
  };
})();

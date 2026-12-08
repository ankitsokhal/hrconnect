/**
 * HR Connect Client Scripts:
 * - Day / Night / System Theme Persistence
 * - Responsive Sidebar & Mobile Drawer
 * - Global Search Autocomplete
 * - Lucide Icon & Chart.js Theme Sync
 */
(function () {
  const STORAGE_KEY = "hrconnect-theme";

  function resolveTheme(pref) {
    if (pref === "system") {
      return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
    }
    return pref === "dark" ? "dark" : "light";
  }

  function applyTheme(pref) {
    const effective = resolveTheme(pref);
    document.documentElement.setAttribute("data-theme", effective);
    document.documentElement.setAttribute("data-bs-theme", effective);
    localStorage.setItem(STORAGE_KEY, pref);

    const iconEl = document.getElementById("themeToggleIcon");
    if (iconEl) {
      iconEl.setAttribute("data-lucide", effective === "dark" ? "sun" : "moon");
      if (window.lucide) window.lucide.createIcons();
    }
    window.dispatchEvent(new CustomEvent("hrconnect:theme-changed", { detail: { pref, effective } }));
  }

  window.HRConnectTheme = {
    setTheme: function (pref, persistServer = true) {
      applyTheme(pref);
      if (persistServer && document.body.dataset.authenticated === "true") {
        fetch("/settings/theme", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ theme: pref }),
        }).catch(() => {});
      }
    },
    getColors: function () {
      const style = getComputedStyle(document.documentElement);
      return {
        primary: style.getPropertyValue("--hc-primary").trim() || "#4F46E5",
        teal: style.getPropertyValue("--hc-teal").trim() || "#0D9488",
        success: style.getPropertyValue("--hc-success").trim() || "#16A34A",
        warning: style.getPropertyValue("--hc-warning").trim() || "#F59E0B",
        danger: style.getPropertyValue("--hc-danger").trim() || "#DC2626",
        text: style.getPropertyValue("--hc-text").trim() || "#111827",
        muted: style.getPropertyValue("--hc-text-muted").trim() || "#64748B",
        grid: style.getPropertyValue("--hc-chart-grid").trim() || "rgba(148,163,184,0.2)",
      };
    },
  };

  document.addEventListener("DOMContentLoaded", function () {
    const serverPref = document.body.dataset.userTheme;
    const savedPref = localStorage.getItem(STORAGE_KEY) || serverPref || "light";
    applyTheme(savedPref);

    if (window.lucide) {
      window.lucide.createIcons();
    }

    // Sidebar toggle (Desktop collapse / Mobile drawer)
    const sidebar = document.getElementById("hcSidebar");
    const backdrop = document.getElementById("hcSidebarBackdrop");
    const mobileBtn = document.getElementById("mobileMenuToggle");
    const desktopBtn = document.getElementById("desktopCollapseToggle");

    if (mobileBtn && sidebar && backdrop) {
      mobileBtn.addEventListener("click", () => {
        sidebar.classList.toggle("open");
        backdrop.classList.toggle("open");
      });
      backdrop.addEventListener("click", () => {
        sidebar.classList.remove("open");
        backdrop.classList.remove("open");
      });
    }
    if (desktopBtn && sidebar) {
      desktopBtn.addEventListener("click", () => {
        sidebar.classList.toggle("collapsed");
      });
    }

    // Quick theme toggle button in topbar cycles Light -> Dark
    const quickThemeBtn = document.getElementById("quickThemeToggle");
    if (quickThemeBtn) {
      quickThemeBtn.addEventListener("click", () => {
        const current = document.documentElement.getAttribute("data-theme") || "light";
        window.HRConnectTheme.setTheme(current === "dark" ? "light" : "dark");
      });
    }

    // Password show/hide toggles
    document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const target = document.getElementById(btn.getAttribute("data-toggle-password"));
        if (!target) return;
        const isPass = target.type === "password";
        target.type = isPass ? "text" : "password";
        const ic = btn.querySelector("i");
        if (ic) {
          ic.setAttribute("data-lucide", isPass ? "eye-off" : "eye");
          if (window.lucide) window.lucide.createIcons();
        }
      });
    });

    // Global Search
    const searchInput = document.getElementById("globalSearchInput");
    const searchBox = document.getElementById("globalSearchResults");
    if (searchInput && searchBox) {
      let timer = null;
      searchInput.addEventListener("input", () => {
        clearTimeout(timer);
        const q = searchInput.value.trim();
        if (q.length < 2) {
          searchBox.style.display = "none";
          return;
        }
        timer = setTimeout(() => {
          fetch(`/search?q=${encodeURIComponent(q)}`)
            .then((r) => r.json())
            .then((data) => {
              if (!data.results || data.results.length === 0) {
                searchBox.innerHTML = `<div class="p-3 text-muted small">No matches for "${q}"</div>`;
              } else {
                searchBox.innerHTML = data.results
                  .map(
                    (item) => `
                  <a href="${item.url}" class="d-flex justify-content-between align-items-center px-3 py-2 border-bottom text-decoration-none">
                    <div>
                      <div class="fw-semibold small text-body">${item.title}</div>
                      <div class="text-muted" style="font-size:0.75rem;">${item.subtitle}</div>
                    </div>
                    <span class="hc-badge hc-badge-primary">${item.type}</span>
                  </a>`
                  )
                  .join("");
              }
              searchBox.style.display = "block";
            })
            .catch(() => {});
        }, 200);
      });

      document.addEventListener("click", (e) => {
        if (!searchInput.contains(e.target) && !searchBox.contains(e.target)) {
          searchBox.style.display = "none";
        }
      });
    }

    // Real-time Multi-User Sync via Server-Sent Events (/api/live/stream)
    if (document.body.dataset.authenticated === "true" && window.EventSource) {
      let prevUnread = null;
      let prevNotifId = null;
      let prevApprovals = null;

      function showLiveToast(title, category, url) {
        const container = document.getElementById("hcLiveToastContainer");
        if (!container) return;
        const toastEl = document.createElement("div");
        toastEl.className = "toast show shadow border-primary mb-2";
        toastEl.setAttribute("role", "status");
        toastEl.innerHTML = `
          <div class="toast-header">
            <span class="hc-badge hc-badge-teal me-2">${category || "Live Update"}</span>
            <strong class="me-auto small">HR Connect Live</strong>
            <button type="button" class="btn-close" aria-label="Close"></button>
          </div>
          <div class="toast-body small">
            <div class="fw-semibold mb-1">${title}</div>
            ${url ? `<a href="${url}" class="small">Open now &rarr;</a>` : ""}
          </div>
        `;
        toastEl.querySelector(".btn-close").addEventListener("click", () => toastEl.remove());
        container.appendChild(toastEl);
        setTimeout(() => toastEl.remove(), 7000);
      }

      const es = new EventSource("/api/live/stream");
      es.onopen = () => {
        const dot = document.getElementById("liveSyncDot");
        if (dot) dot.classList.replace("bg-secondary", "bg-success");
      };
      es.addEventListener("pulse", (evt) => {
        try {
          const data = JSON.parse(evt.data);
          const bellBadge = document.getElementById("topbarUnreadBadge");
          const sideBadge = document.getElementById("sidebarUnreadBadge");
          [bellBadge, sideBadge].forEach((el) => {
            if (!el) return;
            el.textContent = data.unread_notifications;
            el.style.display = data.unread_notifications > 0 ? "inline-block" : "none";
          });

          if (prevUnread !== null) {
            if (data.latest_notification && data.latest_notification.id !== prevNotifId && data.unread_notifications > prevUnread) {
              showLiveToast(data.latest_notification.title, data.latest_notification.category, data.latest_notification.action_url);
            } else if (prevApprovals !== null && data.pending_approvals > prevApprovals) {
              showLiveToast("New pending leave request awaiting approval", "Approval", "/leave");
            }
          }
          prevUnread = data.unread_notifications;
          prevNotifId = data.latest_notification ? data.latest_notification.id : null;
          prevApprovals = data.pending_approvals;
        } catch (_err) {}
      });
    }
  });

  // Helper to generate strong password in HR Employee Creation / Reset forms
  window.generateTempPassword = function (inputId) {
    const chars = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789!@#$";
    let pw = "";
    for (let i = 0; i < 12; i++) {
      pw += chars.charAt(Math.floor(Math.random() * chars.length));
    }
    const el = document.getElementById(inputId);
    if (el) {
      el.value = pw;
      el.type = "text";
    }
  };

  window.copyIssuedCredentials = function () {
    const box = document.getElementById("issuedCredentialsText");
    if (!box || !navigator.clipboard) return;
    navigator.clipboard.writeText(box.innerText.trim()).then(() => {
      const btn = document.getElementById("copyCredsBtn");
      if (btn) btn.textContent = "Copied!";
    });
  };
})();

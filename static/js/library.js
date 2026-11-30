(function () {
  "use strict";

  /* ------------------------------------------------------------------
     1. Theme Toggle (Light / Dark) with localStorage persistence
     ------------------------------------------------------------------ */
  const themeBtn = document.getElementById("themeToggleBtn");
  if (themeBtn) {
    themeBtn.addEventListener("click", () => {
      const current = document.documentElement.getAttribute("data-theme") || "light";
      const next = current === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      try {
        localStorage.setItem("lib_theme", next);
      } catch (e) {}
      themeBtn.setAttribute("aria-pressed", next === "dark" ? "true" : "false");
    });
  }

  /* ------------------------------------------------------------------
     2. Mobile Sidebar Drawer
     ------------------------------------------------------------------ */
  const sidebar = document.getElementById("appSidebar");
  const backdrop = document.getElementById("sidebarBackdrop");
  const openBtn = document.getElementById("mobileMenuBtn");

  function closeSidebar() {
    if (sidebar) sidebar.classList.remove("is-open");
    if (backdrop) backdrop.classList.remove("is-open");
  }

  if (openBtn && sidebar) {
    openBtn.addEventListener("click", () => {
      const isOpen = sidebar.classList.toggle("is-open");
      if (backdrop) backdrop.classList.toggle("is-open", isOpen);
    });
  }
  if (backdrop) {
    backdrop.addEventListener("click", closeSidebar);
  }
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeSidebar();
  });

  /* ------------------------------------------------------------------
     3. Global Quick Search Keyboard Shortcut (Ctrl+K or /)
     ------------------------------------------------------------------ */
  const globalSearch = document.getElementById("globalBookSearch");
  if (globalSearch) {
    document.addEventListener("keydown", (e) => {
      const tag = (document.activeElement && document.activeElement.tagName) || "";
      const isTyping = ["INPUT", "TEXTAREA", "SELECT"].includes(tag);
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        globalSearch.focus();
        globalSearch.select();
      } else if (!isTyping && e.key === "/") {
        e.preventDefault();
        globalSearch.focus();
      }
    });
  }

  /* ------------------------------------------------------------------
     4. Flash Message Dismiss
     ------------------------------------------------------------------ */
  document.querySelectorAll("[data-dismiss-flash]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const banner = btn.closest(".flash-banner");
      if (banner) banner.remove();
    });
  });

  /* ------------------------------------------------------------------
     5. Book List View Switcher (Table Ledger vs Editorial Cards)
     ------------------------------------------------------------------ */
  const viewSwitch = document.querySelector("[data-view-switcher]");
  if (viewSwitch) {
    const tableView = document.getElementById("booksTableView");
    const cardsView = document.getElementById("booksCardsView");
    const buttons = viewSwitch.querySelectorAll("button[data-view]");

    function applyView(mode) {
      if (!tableView || !cardsView) return;
      const isCards = mode === "cards";
      tableView.hidden = isCards;
      cardsView.hidden = !isCards;
      buttons.forEach((b) => b.classList.toggle("is-active", b.dataset.view === mode));
      try {
        localStorage.setItem("lib_books_view", mode);
      } catch (e) {}
    }

    let saved = "table";
    try {
      saved = localStorage.getItem("lib_books_view") || "table";
    } catch (e) {}
    applyView(saved);

    buttons.forEach((b) => {
      b.addEventListener("click", () => applyView(b.dataset.view));
    });
  }

  /* ------------------------------------------------------------------
     6. Copy to Clipboard Helpers (ISBN / SQL)
     ------------------------------------------------------------------ */
  document.querySelectorAll("[data-copy-text]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const text = btn.getAttribute("data-copy-text") || "";
      try {
        await navigator.clipboard.writeText(text);
        const orig = btn.innerHTML;
        btn.innerHTML = "Đã sao chép";
        setTimeout(() => {
          btn.innerHTML = orig;
        }, 1400);
      } catch (e) {}
    });
  });

  /* ------------------------------------------------------------------
     7. Password Visibility Toggle (Login)
     ------------------------------------------------------------------ */
  document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const inputId = btn.getAttribute("data-toggle-password");
      const input = document.getElementById(inputId);
      if (!input) return;
      const showing = input.type === "text";
      input.type = showing ? "password" : "text";
      btn.setAttribute("aria-label", showing ? "Hiện mật khẩu" : "Ẩn mật khẩu");
    });
  });

  /* ------------------------------------------------------------------
     8. Loan Create: Live Copy Search, Quota Counter & Quick Due Dates
     ------------------------------------------------------------------ */
  const copyFilterInput = document.getElementById("copyPickerSearch");
  const copyPickerItems = Array.from(document.querySelectorAll("[data-copy-item]"));
  const selectedCounterEl = document.getElementById("selectedCopiesCount");
  const selectedBarEl = document.getElementById("selectedCopiesBar");
  const visibleCounterEl = document.getElementById("visibleCopiesCount");

  function updateLoanSelection() {
    if (!copyPickerItems.length) return;
    let checkedCount = 0;
    copyPickerItems.forEach((item) => {
      const cb = item.querySelector('input[type="checkbox"]');
      if (!cb) return;
      item.classList.toggle("is-selected", cb.checked);
      if (cb.checked) checkedCount++;
    });
    if (selectedCounterEl) {
      selectedCounterEl.textContent = `${checkedCount} / 5 cuốn`;
      selectedCounterEl.className =
        "status-pill no-dot " +
        (checkedCount > 5 ? "tone-danger" : checkedCount > 0 ? "tone-success" : "tone-neutral");
    }
    if (selectedBarEl) {
      selectedBarEl.style.width = `${Math.min(100, (checkedCount / 5) * 100)}%`;
      selectedBarEl.className = "bar-fill " + (checkedCount > 5 ? "tone-danger" : "tone-success");
    }
  }

  if (copyPickerItems.length) {
    copyPickerItems.forEach((item) => {
      const cb = item.querySelector('input[type="checkbox"]');
      if (cb) cb.addEventListener("change", updateLoanSelection);
    });
    updateLoanSelection();
  }

  if (copyFilterInput && copyPickerItems.length) {
    copyFilterInput.addEventListener("input", () => {
      const q = copyFilterInput.value.trim().toLowerCase();
      let shown = 0;
      copyPickerItems.forEach((item) => {
        const hay = (item.getAttribute("data-search-text") || "").toLowerCase();
        const match = !q || hay.includes(q);
        item.style.display = match ? "" : "none";
        if (match) shown++;
      });
      if (visibleCounterEl) visibleCounterEl.textContent = `${shown} bản sao`;
    });
  }

  // Quick due date buttons (+7, +14, +30 days)
  const dueDateInput = document.getElementById("id_han_tra");
  document.querySelectorAll("[data-add-days]").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (!dueDateInput) return;
      const days = parseInt(btn.getAttribute("data-add-days"), 10);
      const base = new Date();
      base.setDate(base.getDate() + days);
      const yyyy = base.getFullYear();
      const mm = String(base.getMonth() + 1).padStart(2, "0");
      const dd = String(base.getDate()).padStart(2, "0");
      dueDateInput.value = `${yyyy}-${mm}-${dd}`;
    });
  });

  // Member locked warning in loan_create
  const memberSelect = document.getElementById("id_doc_gia");
  const lockedWarning = document.getElementById("lockedMemberWarning");
  if (memberSelect && lockedWarning) {
    const checkMemberStatus = () => {
      const opt = memberSelect.options[memberSelect.selectedIndex];
      const isLocked = opt && opt.text.includes("[BỊ KHÓA]");
      lockedWarning.hidden = !isLocked;
    };
    memberSelect.addEventListener("change", checkMemberStatus);
    checkMemberStatus();
  }

  /* ------------------------------------------------------------------
     9. Loan Detail: Mark Lost Checkbox Disables Condition Select
     ------------------------------------------------------------------ */
  document.querySelectorAll("[data-lost-checkbox]").forEach((cb) => {
    const form = cb.closest("form");
    if (!form) return;
    const select = form.querySelector("select[name='tinh_trang_khi_tra']");
    const submitBtn = form.querySelector("button[type='submit']");

    const syncState = () => {
      if (select) select.disabled = cb.checked;
      if (submitBtn) {
        submitBtn.textContent = cb.checked ? "Xác nhận mất" : "Ghi nhận trả";
        submitBtn.classList.toggle("btn-lib-danger", cb.checked);
        submitBtn.classList.toggle("btn-lib-success", !cb.checked);
      }
    };
    cb.addEventListener("change", syncState);
    syncState();
  });

  /* ------------------------------------------------------------------
     10. Chapter 17 Calculator Presets
     ------------------------------------------------------------------ */
  document.querySelectorAll("[data-c17-preset]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const data = JSON.parse(btn.getAttribute("data-c17-preset") || "{}");
      Object.entries(data).forEach(([name, value]) => {
        const el = document.querySelector(`[name="${name}"]`);
        if (el) el.value = value;
      });
      const form = document.getElementById("c17CalcForm");
      if (form) form.submit();
    });
  });
})();

/**
 * Campus Voice - Frontend Micro-Interactions & Animation Script
 */

document.addEventListener("DOMContentLoaded", () => {
  // ---------------------------------------------------------------------------
  // 1. Dynamic Feedback Character Counter
  // ---------------------------------------------------------------------------
  const msgInput = document.getElementById("msg");
  const countDisplay = document.getElementById("count");
  const maxDisplay = document.getElementById("max-count");
  const countBadge = document.getElementById("count-badge");

  if (msgInput && countDisplay) {
    const maxLen = parseInt(msgInput.getAttribute("maxlength") || "500", 10);
    if (maxDisplay) maxDisplay.textContent = maxLen;

    const updateCounter = () => {
      const len = msgInput.value.length;
      countDisplay.textContent = len;

      if (countBadge) {
        countBadge.classList.remove("safe", "warn", "danger");
        if (len >= maxLen * 0.9) {
          countBadge.classList.add("danger");
        } else if (len >= maxLen * 0.75) {
          countBadge.classList.add("warn");
        } else if (len >= 10) {
          countBadge.classList.add("safe");
        }
      }
    };

    msgInput.addEventListener("input", updateCounter);
    updateCounter();
  }

  // ---------------------------------------------------------------------------
  // 2. Real-Time Password Strength Meter (Registration)
  // ---------------------------------------------------------------------------
  const pwInput = document.querySelector('input[type="password"][name="password"]');
  const strengthBar = document.getElementById("strength-bar");

  if (pwInput && strengthBar) {
    pwInput.addEventListener("input", () => {
      const val = pwInput.value;
      let score = 0;

      if (val.length >= 8) score += 30;
      if (val.length >= 12) score += 20;
      if (/[A-Z]/.test(val) && /[a-z]/.test(val)) score += 25;
      if (/\d/.test(val)) score += 15;
      if (/[^A-Za-z0-9]/.test(val)) score += 10;

      score = Math.min(100, score);
      strengthBar.style.width = `${score}%`;

      if (score < 40) {
        strengthBar.style.backgroundColor = "var(--danger)";
      } else if (score < 75) {
        strengthBar.style.backgroundColor = "var(--warning)";
      } else {
        strengthBar.style.backgroundColor = "var(--success)";
      }
    });
  }

  // ---------------------------------------------------------------------------
  // 3. Animated Delete Confirmation Modal
  // ---------------------------------------------------------------------------
  const deleteForms = document.querySelectorAll("form[data-confirm]");
  const modalBackdrop = document.getElementById("custom-modal");
  const modalConfirmBtn = document.getElementById("modal-confirm-btn");
  const modalCancelBtn = document.getElementById("modal-cancel-btn");
  let activeForm = null;

  if (modalBackdrop && modalConfirmBtn && modalCancelBtn) {
    deleteForms.forEach((form) => {
      form.addEventListener("submit", (e) => {
        e.preventDefault();
        activeForm = form;
        modalBackdrop.classList.add("active");
      });
    });

    const closeModal = () => {
      modalBackdrop.classList.remove("active");
      activeForm = null;
    };

    modalCancelBtn.addEventListener("click", closeModal);
    modalBackdrop.addEventListener("click", (e) => {
      if (e.target === modalBackdrop) closeModal();
    });

    modalConfirmBtn.addEventListener("click", () => {
      if (activeForm) {
        // Submit directly without triggering event listener again
        HTMLFormElement.prototype.submit.call(activeForm);
      }
    });
  } else {
    // Fallback if modal HTML is not present
    deleteForms.forEach((form) => {
      form.addEventListener("submit", (e) => {
        const msg = form.dataset.confirm || "Are you sure you want to proceed?";
        if (!confirm(msg)) {
          e.preventDefault();
        }
      });
    });
  }

  // ---------------------------------------------------------------------------
  // 4. Smooth Toast Auto-Dismissal with Fade Out
  // ---------------------------------------------------------------------------
  const flashes = document.querySelectorAll(".flash");
  flashes.forEach((flash) => {
    setTimeout(() => {
      flash.style.transition = "opacity 0.6s ease, transform 0.6s ease";
      flash.style.opacity = "0";
      flash.style.transform = "translateY(-10px)";
      setTimeout(() => flash.remove(), 600);
    }, 6000);
  });
});

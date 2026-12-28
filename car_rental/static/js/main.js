// DriveEase Car Rental Management System - Main JavaScript

document.addEventListener("DOMContentLoaded", () => {
    // 1. Auto-dismiss flash alerts after 5 seconds
    document.querySelectorAll(".alert.auto-dismiss").forEach((alertEl) => {
        setTimeout(() => {
            if (window.bootstrap && bootstrap.Alert) {
                const bsAlert = bootstrap.Alert.getOrCreateInstance(alertEl);
                bsAlert.close();
            }
        }, 5000);
    });

    // 2. Live server-side booking price calculator
    const calcForm = document.querySelector("[data-booking-calc-url]");
    if (calcForm) {
        const calcUrl = calcForm.getAttribute("data-booking-calc-url");
        const pickupInput = calcForm.querySelector("#id_pickup_date");
        const returnInput = calcForm.querySelector("#id_return_date");
        const currency = calcForm.getAttribute("data-currency") || "$";

        const daysEl = document.getElementById("calc-days");
        const subtotalEl = document.getElementById("calc-subtotal");
        const taxEl = document.getElementById("calc-tax");
        const totalEl = document.getElementById("calc-total");
        const warningEl = document.getElementById("calc-conflict-warning");
        const submitBtn = document.getElementById("booking-submit-btn");

        const updateEstimate = async () => {
            if (!pickupInput?.value || !returnInput?.value) return;
            try {
                const res = await fetch(
                    `${calcUrl}?pickup=${encodeURIComponent(pickupInput.value)}&return=${encodeURIComponent(returnInput.value)}`
                );
                const data = await res.json();
                if (!data.valid) {
                    if (warningEl) {
                        warningEl.textContent = data.error || "Invalid date range.";
                        warningEl.classList.remove("d-none");
                    }
                    if (submitBtn) submitBtn.disabled = true;
                    return;
                }
                if (daysEl) daysEl.textContent = `${data.rental_days} day${data.rental_days > 1 ? "s" : ""}`;
                if (subtotalEl) subtotalEl.textContent = `${currency}${data.subtotal}`;
                if (taxEl) taxEl.textContent = `${currency}${data.tax_amount}`;
                if (totalEl) totalEl.textContent = `${currency}${data.total_amount}`;

                if (data.conflict) {
                    if (warningEl) {
                        warningEl.textContent = "This vehicle is already booked for overlapping dates. Please choose different dates.";
                        warningEl.classList.remove("d-none");
                    }
                    if (submitBtn) submitBtn.disabled = true;
                } else {
                    if (warningEl) warningEl.classList.add("d-none");
                    if (submitBtn) submitBtn.disabled = false;
                }
            } catch (err) {
                console.error("Price estimate error:", err);
            }
        };

        pickupInput?.addEventListener("change", () => {
            if (returnInput && pickupInput.value && (!returnInput.value || returnInput.value <= pickupInput.value)) {
                const next = new Date(pickupInput.value);
                next.setDate(next.getDate() + 1);
                returnInput.value = next.toISOString().split("T")[0];
            }
            updateEstimate();
        });
        returnInput?.addEventListener("change", updateEstimate);
        if (pickupInput?.value && returnInput?.value) {
            updateEstimate();
        }
    }

    // 3. Simulated card number spacing helper
    const cardInput = document.getElementById("id_card_number");
    if (cardInput) {
        cardInput.addEventListener("input", (e) => {
            const digits = e.target.value.replace(/\D/g, "").slice(0, 16);
            e.target.value = digits.replace(/(\d{4})(?=\d)/g, "$1 ").trim();
        });
    }

    // 4. Confirm dangerous actions
    document.querySelectorAll("form[data-confirm]").forEach((form) => {
        form.addEventListener("submit", (e) => {
            const msg = form.getAttribute("data-confirm");
            if (msg && !window.confirm(msg)) {
                e.preventDefault();
            }
        });
    });
});

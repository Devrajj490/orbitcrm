document.querySelectorAll(".panel, .stat-card, .hero-card, .kanban-column").forEach((element, index) => {
    element.style.opacity = "0";
    element.style.transform = "translateY(18px)";

    window.setTimeout(() => {
        element.style.transition = "opacity 420ms ease, transform 420ms ease";
        element.style.opacity = "1";
        element.style.transform = "translateY(0)";
    }, 80 * index);
});

let draggedDealId = null;

document.querySelectorAll(".deal-card").forEach((card) => {
    card.addEventListener("dragstart", () => {
        draggedDealId = card.dataset.dealId;
        card.classList.add("dragging");
    });

    card.addEventListener("dragend", () => {
        card.classList.remove("dragging");
    });
});

document.querySelectorAll(".kanban-dropzone").forEach((zone) => {
    zone.addEventListener("dragover", (event) => {
        event.preventDefault();
        zone.classList.add("dropzone-active");
    });

    zone.addEventListener("dragleave", () => {
        zone.classList.remove("dropzone-active");
    });

    zone.addEventListener("drop", async (event) => {
        event.preventDefault();
        zone.classList.remove("dropzone-active");

        if (!draggedDealId) {
            return;
        }

        const nextStage = zone.dataset.stage;
        const dealCard = document.querySelector(`[data-deal-id="${draggedDealId}"]`);
        if (!dealCard) {
            return;
        }

        zone.appendChild(dealCard);

        try {
            await fetch(`/deals/${draggedDealId}/stage`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({ stage: nextStage }),
            });
            window.location.reload();
        } catch (error) {
            window.location.reload();
        }
    });
});

const reminderForm = document.querySelector(".dynamic-deal-reminder-form");
const reminderSelector = document.querySelector("[data-reminder-deal-selector]");

if (reminderForm && reminderSelector) {
    reminderSelector.addEventListener("change", () => {
        if (reminderSelector.value) {
            reminderForm.action = `/deals/${reminderSelector.value}/reminders/add`;
        }
    });
}

const taskTabRoot = document.querySelector("[data-task-tabs]");
if (taskTabRoot) {
    const tabButtons = taskTabRoot.querySelectorAll("[data-task-tab]");
    const tabPanels = taskTabRoot.querySelectorAll("[data-task-panel]");

    tabButtons.forEach((button) => {
        button.addEventListener("click", () => {
            const target = button.dataset.taskTab;

            tabButtons.forEach((item) => item.classList.remove("active"));
            tabPanels.forEach((panel) => panel.classList.remove("active"));

            button.classList.add("active");
            taskTabRoot.querySelector(`[data-task-panel="${target}"]`)?.classList.add("active");
        });
    });
}

const communicationTabRoot = document.querySelector("[data-communication-tabs]");
if (communicationTabRoot) {
    const tabButtons = communicationTabRoot.querySelectorAll("[data-communication-tab]");
    const tabPanels = communicationTabRoot.querySelectorAll("[data-communication-panel]");

    tabButtons.forEach((button) => {
        button.addEventListener("click", () => {
            const target = button.dataset.communicationTab;
            tabButtons.forEach((item) => item.classList.remove("active"));
            tabPanels.forEach((panel) => panel.classList.remove("active"));
            button.classList.add("active");
            communicationTabRoot.querySelector(`[data-communication-panel="${target}"]`)?.classList.add("active");
        });
    });
}

document.querySelectorAll("[data-template-selector]").forEach((selector) => {
    selector.addEventListener("change", () => {
        const scope = selector.dataset.templateSelector;
        const selected = selector.options[selector.selectedIndex];
        const subjectField = document.querySelector(`[data-template-subject="${scope}"]`);
        const messageField = document.querySelector(`[data-template-message="${scope}"]`);

        if (subjectField && selected.dataset.subject) {
            subjectField.value = selected.dataset.subject;
        }
        if (messageField && selected.dataset.message) {
            messageField.value = selected.dataset.message;
        }
    });
});

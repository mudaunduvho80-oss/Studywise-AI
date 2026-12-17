document.addEventListener("DOMContentLoaded", () => {
    const menuToggle = document.getElementById("menuToggle");
    const sidebar = document.getElementById("sidebar");

    if (menuToggle && sidebar) {
        menuToggle.addEventListener("click", () => {
            sidebar.classList.toggle("open");
        });
    }

    const notesInput = document.getElementById("content");
    const charCount = document.getElementById("charCount");

    if (notesInput && charCount) {
        const updateCount = () => {
            charCount.textContent = `${notesInput.value.length} characters`;
        };
        notesInput.addEventListener("input", updateCount);
        updateCount();
    }
});

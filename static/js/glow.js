// Home page: a soft glow follows the cursor over each menu card.
// Sets --x/--y (px, relative to the card) used by the ::before/::after
// gradients in css/pages/home.css; moves the glow off-card on mouseleave.

document.querySelectorAll(".menu-container .box, .menu-container .spanning-flexboxes").forEach((card) => {
    card.addEventListener("mousemove", (e) => {
        const rect = card.getBoundingClientRect()
        card.style.setProperty("--x", e.clientX - rect.left)
        card.style.setProperty("--y", e.clientY - rect.top)
    })

    card.addEventListener("mouseleave", () => {
        card.style.setProperty("--x", "-9999px")
        card.style.setProperty("--y", "-9999px")
    })
})

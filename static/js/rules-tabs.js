// Rules page tabs: the sidebar buttons (desktop) and the Previous/Next
// buttons (mobile) both switch which .tab-content section is visible.
// openTab() and changeTab() are called from onclick attributes in rules.html.

const tabList = [
    "Team",
    "Guidelines",
    "Competition",
    "Judgment",
    "Ranking",
    "Inquiries",
    "Hardware",
    "Software",
    "Awards",
]
let currentIndex = 0

function openTab(tabName) {
    currentIndex = tabList.indexOf(tabName)
    updateUI()
}

function changeTab(direction) {
    const newIndex = currentIndex + direction
    if (newIndex < 0 || newIndex >= tabList.length) return
    currentIndex = newIndex
    updateUI()
}

function updateUI() {
    for (const content of document.getElementsByClassName("tab-content")) {
        content.style.display = content.id === tabList[currentIndex] ? "block" : "none"
    }

    const buttons = document.getElementsByClassName("tab-btn")
    for (let i = 0; i < buttons.length; i++) {
        buttons[i].classList.toggle("active", i === currentIndex)
    }

    // Hide Previous on the first tab and Next on the last
    document.querySelector(".prev-btn").style.visibility = currentIndex === 0 ? "hidden" : "visible"
    document.querySelector(".next-btn").style.visibility =
        currentIndex === tabList.length - 1 ? "hidden" : "visible"
}

document.addEventListener("DOMContentLoaded", updateUI)

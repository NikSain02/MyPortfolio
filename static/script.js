// Slider arrows: move the target list by one item
document.querySelectorAll('[data-scroll]').forEach((button) => {
    button.addEventListener('click', () => {
        const holder = document.getElementById(button.dataset.scroll)
        const [first, second] = holder.children
        if (!second) return
        const step = second.offsetLeft - first.offsetLeft
        holder.scrollBy(step * Number(button.dataset.direction), 0)
    })
})

// LeetCode page: show the newest weeks first when the calendar has to scroll
const heatmap = document.getElementById('heatmap')
if (heatmap) heatmap.scrollLeft = heatmap.scrollWidth

// LeetCode page: details for the bar or day under the pointer
const tooltip = document.getElementById('tooltip')
if (tooltip) {
    const hide = () => { tooltip.hidden = true }
    const show = (event) => {
        const mark = event.target.closest('[data-tip-value]')
        if (!mark) return hide()
        tooltip.querySelector('strong').textContent = mark.dataset.tipValue
        tooltip.querySelector('span').textContent = mark.dataset.tipLabel
        tooltip.hidden = false
        const left = event.clientX - tooltip.offsetWidth / 2
        const top = event.clientY - tooltip.offsetHeight - 14
        tooltip.style.left = `${Math.max(8, Math.min(left, document.documentElement.clientWidth - tooltip.offsetWidth - 8))}px`
        tooltip.style.top = `${top < 8 ? event.clientY + 20 : top}px`
    }
    document.addEventListener('pointermove', show)
    document.addEventListener('pointerdown', show)
    document.addEventListener('scroll', hide, true)
    document.documentElement.addEventListener('pointerleave', hide)
}

// "Chat about me" popup, included on every page by templates/_chat.html
(() => {
    const get = (id) => document.getElementById(id)
    const toggle = get('chat-toggle'), panel = get('chat-panel'), log = get('chat-log')
    const form = get('chat-form'), input = get('chat-input'), send = get('chat-send')

    const GREETING = "Hi! I'm an AI assistant. Ask me anything about Nikunj's studies, projects or skills."
    const SUGGESTIONS = ['What has Nikunj studied?', 'Which projects stand out?', 'What are the main skills?']
    const FAILED = 'Sorry, something went wrong. Please try again.'
    const HISTORY = 9 // messages sent with each question; odd, so it starts with a question

    // Keep the conversation while the visitor moves between pages in this tab
    const load = () => {
        try { return JSON.parse(sessionStorage.getItem('chat')) || [] } catch { return [] }
    }
    const save = () => {
        try { sessionStorage.setItem('chat', JSON.stringify(messages)) } catch { /* storage is blocked */ }
    }
    let messages = load()
    let pending = null

    const add = (kind, text) => {
        const bubble = document.createElement('div')
        bubble.className = `chat-message chat-${kind}`
        bubble.textContent = text
        log.append(bubble)
        log.scrollTop = log.scrollHeight
        return bubble
    }

    const render = () => {
        log.replaceChildren()
        add('assistant', GREETING)
        messages.forEach((message) => add(message.role, message.content))
        if (messages.length) return
        const list = document.createElement('div')
        list.className = 'chat-suggestions'
        SUGGESTIONS.forEach((text) => {
            const button = document.createElement('button')
            button.type = 'button'
            button.textContent = text
            button.addEventListener('click', () => ask(text))
            list.append(button)
        })
        log.append(list)
    }

    const ask = async (question) => {
        if (pending) return
        const request = pending = new AbortController()
        send.disabled = true
        log.querySelector('.chat-suggestions')?.remove()
        add('user', question)
        const waiting = add('assistant', 'Thinking…')
        waiting.classList.add('chat-waiting')
        const asked = [...messages, { role: 'user', content: question }]
        try {
            const response = await fetch('/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ messages: asked.slice(-HISTORY) }),
                signal: request.signal,
            })
            const data = await response.json()
            if (request.signal.aborted) return
            waiting.remove()
            if (response.ok) {
                messages = [...asked, { role: 'assistant', content: data.answer }]
                save()
                add('assistant', data.answer)
            } else {
                add('error', data.error || FAILED)
                input.value ||= question
            }
        } catch {
            if (request.signal.aborted) return
            waiting.remove()
            add('error', FAILED)
            input.value ||= question
        } finally {
            if (pending === request) {
                pending = null
                send.disabled = false
            }
        }
    }

    const setOpen = (open) => {
        panel.hidden = !open
        toggle.hidden = open
        toggle.setAttribute('aria-expanded', open)
        if (open) {
            log.scrollTop = log.scrollHeight
            input.focus()
        } else {
            toggle.focus()
        }
    }

    toggle.addEventListener('click', () => setOpen(true))
    get('chat-close').addEventListener('click', () => setOpen(false))
    panel.addEventListener('keydown', (event) => {
        if (event.key === 'Escape') setOpen(false)
    })
    get('chat-clear').addEventListener('click', () => {
        pending?.abort()
        pending = null
        send.disabled = false
        messages = []
        save()
        render()
        input.focus()
    })
    form.addEventListener('submit', (event) => {
        event.preventDefault()
        const question = input.value.trim()
        if (!question || pending) return
        input.value = ''
        ask(question)
    })
    render()
})()

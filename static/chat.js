// "Chat about me" popup, included on every page by templates/_chat.html
(() => {
    const get = (id) => document.getElementById(id)
    const toggle = get('chat-toggle'), panel = get('chat-panel'), log = get('chat-log')
    const form = get('chat-form'), input = get('chat-input'), send = get('chat-send')

    const GREETING = "Hi! I'm an AI assistant. Ask me anything about Nikunj's studies, projects or skills."
    const SUGGESTIONS = ['What has Nikunj studied?', 'Which projects stand out?', 'What are the main skills?']
    const FAILED = 'Sorry, something went wrong. Please try again.'
    const HISTORY = 5 // messages sent with each question; odd, so it starts with a question
    const MAX_ANSWER = 2000 // longest earlier answer the server accepts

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

    // The server sends one JSON object per line while the model is writing
    const readAnswer = async (response, show) => {
        const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
        let buffer = '', answer = ''
        while (true) {
            const { value, done } = await reader.read()
            if (done) throw new Error('The answer was cut off')
            const lines = (buffer + value).split('\n')
            buffer = lines.pop()
            for (const line of lines) {
                const event = JSON.parse(line)
                if (event.error) return { error: event.error }
                if (event.done) return { answer: answer.trim() }
                answer += event.text
                show(answer)
            }
        }
    }

    const ask = async (question) => {
        if (pending) return
        const request = pending = new AbortController()
        send.disabled = true
        log.querySelector('.chat-suggestions')?.remove()
        add('user', question)
        const bubble = add('assistant', 'Thinking…')
        bubble.classList.add('chat-waiting')
        log.setAttribute('aria-busy', true) // screen readers wait for the whole answer
        const asked = [...messages, { role: 'user', content: question }]
        const show = (text) => {
            if (request.signal.aborted) return
            // Follow the text, unless the visitor has scrolled up
            const follow = log.scrollHeight - log.scrollTop - log.clientHeight < 40
            bubble.classList.remove('chat-waiting')
            bubble.textContent = text
            if (follow) log.scrollTop = log.scrollHeight
        }
        const fail = (error) => {
            bubble.remove()
            add('error', error)
            input.value ||= question
        }
        try {
            const recent = asked.slice(-HISTORY).map(({ role, content }) => ({ role, content: content.slice(0, MAX_ANSWER) }))
            const response = await fetch('/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ messages: recent }),
                signal: request.signal,
            })
            const result = response.ok ? await readAnswer(response, show) : await response.json()
            if (request.signal.aborted) return
            if (result.answer) {
                show(result.answer)
                messages = [...asked, { role: 'assistant', content: result.answer }]
                save()
            } else {
                fail(result.error || FAILED)
            }
        } catch {
            if (!request.signal.aborted) fail(FAILED)
        } finally {
            if (pending === request) {
                pending = null
                send.disabled = false
                log.removeAttribute('aria-busy')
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
        log.removeAttribute('aria-busy')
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

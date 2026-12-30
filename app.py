import os
import re
import smtplib
import ssl
import time
from email.message import EmailMessage

import certifi
from flask import Flask, abort, jsonify, redirect, render_template, request, send_file
from werkzeug.middleware.proxy_fix import ProxyFix

import chatbot
import leetcode
import site_content

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 64 * 1024

# Only enable this when the app runs behind exactly one trusted reverse proxy,
# otherwise visitors could fake their IP address and dodge the rate limit.
if os.environ.get('TRUST_PROXY') == '1':
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

MAX_LENGTHS = {'first_name': 100, 'last_name': 100, 'email_id': 254, 'message': 5000}
EMAIL_RE = re.compile(r'[^@\s,;<>"]+@[^@\s,;<>"]+\.[^@\s,;<>"]+')

# Contact form limit per IP address (kept in memory, so per server process)
RATE_LIMIT = 5
RATE_WINDOW = 600  # seconds
recent_messages = {}

# Every chat question keeps the model busy, so limit each visitor and the whole site
CHAT_LIMIT = 15  # per IP address in each RATE_WINDOW
CHAT_DAILY_LIMIT = 200  # all visitors together, per server process
CHAT_MAX_MESSAGES = 9
CHAT_MAX_LENGTHS = {'user': 500, 'assistant': 5000}
recent_chats = {}
daily_chats = {}


@app.context_processor
def Content():
    """Make the text from content.yaml available in every page as "content"."""
    return {'content': site_content.GetContent()}


@app.after_request
def SecurityHeaders(response):
    response.headers['Content-Security-Policy'] = (
        "default-src 'self'; "
        "style-src 'self' https://cdnjs.cloudflare.com; "
        "font-src 'self' https://cdnjs.cloudflare.com; "
        "object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
    )
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    return response


def IsRateLimited(ip, recent=recent_messages, limit=RATE_LIMIT, window=RATE_WINDOW):
    now = time.monotonic()
    for key, times in list(recent.items()):
        fresh = [t for t in times if now - t < window]
        if fresh:
            recent[key] = fresh
        else:
            recent.pop(key, None)
    times = recent.setdefault(ip, [])
    if len(times) >= limit:
        return True
    times.append(now)
    return False


def SendMail(form):
    username = os.environ['MAIL_USERNAME']
    password = os.environ['MAIL_PASSWORD']

    mail = EmailMessage()
    mail['Subject'] = 'Message from Portfolio website'
    mail['From'] = username
    mail['To'] = os.environ.get('MAIL_TO', username)
    mail['Reply-To'] = form['email_id']
    mail.set_content(
        f"{form['message']}\n\n"
        f"Message from: {form['first_name']} {form['last_name']}\n"
        f"Reply to: {form['email_id']}\n"
    )
    with smtplib.SMTP('smtp.gmail.com', 587, timeout=10) as smtp:
        smtp.starttls(context=ssl.create_default_context(cafile=certifi.where()))
        smtp.login(username, password)
        smtp.send_message(mail)


def ContactError(error, status, form):
    return render_template('contact.html', error=error, form=form), status


@app.route("/")
def LandingPage():
    return render_template('home.html')

@app.route("/home")
def HomePage():
    return render_template('home.html')

@app.route("/about")
def AboutPage():
    return render_template('about.html')

@app.route("/project")
def ProjectsPage():
    return render_template('projects.html')

@app.route("/leetcode")
def LeetCodePage():
    username = os.environ.get('LEETCODE_USERNAME', '').strip()
    if not username:
        app.logger.error('LEETCODE_USERNAME is not set')
    stats = leetcode.GetStats(username) if username else None
    return render_template('leetcode.html', stats=stats), 200 if stats else 503

@app.route("/contact")
def ContactPage():
    return render_template('contact.html', form={})

@app.route("/redirect")
def AfterMessage():
    return render_template('contact.html', form={}, sent=True)

@app.route('/download')
def DowloadManager():
    path = "Resume.pdf"
    return send_file(path, as_attachment= True)

@app.route('/SendMessage', methods = ['POST'])
def NotifyMe():
    # Browsers label requests submitted from other websites
    if request.headers.get('Sec-Fetch-Site') == 'cross-site':
        abort(403)

    # Hidden field that people never see but spam bots tend to fill in
    if request.form.get('website'):
        return redirect("/redirect")

    form = {name: request.form.get(name, '').strip() for name in MAX_LENGTHS}
    if any(not value or len(value) > MAX_LENGTHS[name] for name, value in form.items()):
        return ContactError('Please fill in every field and keep your message under 5000 characters.', 400, form)
    if not form['email_id'].isascii() or not EMAIL_RE.fullmatch(form['email_id']):
        return ContactError('Please enter a valid e-mail address.', 400, form)
    if IsRateLimited(request.remote_addr):
        return ContactError('Too many messages sent. Please try again in a few minutes.', 429, form)

    try:
        SendMail(form)
    except (KeyError, ValueError, OSError):  # SMTPException is an OSError
        app.logger.exception('Contact form message could not be sent')
        return ContactError('Sorry, your message could not be sent. Please e-mail me directly instead.', 503, form)

    return redirect("/redirect")

def ValidChat(messages):
    """Check for a list of alternating messages that starts and ends with the visitor."""
    if not isinstance(messages, list) or len(messages) % 2 == 0 or len(messages) > CHAT_MAX_MESSAGES:
        return False
    for i, message in enumerate(messages):
        role = 'assistant' if i % 2 else 'user'
        if not isinstance(message, dict) or set(message) != {'role', 'content'} or message['role'] != role:
            return False
        text = message['content']
        if not isinstance(text, str) or not text.strip() or len(text) > CHAT_MAX_LENGTHS[role]:
            return False
    return True

@app.route('/chat', methods = ['POST'])
def Chat():
    if request.headers.get('Sec-Fetch-Site') == 'cross-site':
        abort(403)

    data = request.get_json(silent=True)
    messages = data.get('messages') if isinstance(data, dict) else None
    if not ValidChat(messages):
        return jsonify(error='Please ask a question of up to 500 characters.'), 400
    if IsRateLimited(request.remote_addr, recent_chats, CHAT_LIMIT):
        return jsonify(error='Too many questions. Please try again in a few minutes.'), 429
    if IsRateLimited('everyone', daily_chats, CHAT_DAILY_LIMIT, 24 * 60 * 60):
        return jsonify(error='The chat has reached its daily limit. Please use the Contact page instead.'), 429

    try:
        return jsonify(answer=chatbot.Answer(messages))
    except chatbot.ChatError:
        app.logger.exception('Chat question could not be answered')
        return jsonify(error='The chat is not available right now. Please use the Contact page instead.'), 503

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000)

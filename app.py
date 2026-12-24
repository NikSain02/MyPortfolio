import os
import re
import smtplib
import ssl
import time
from email.message import EmailMessage

import certifi
from flask import Flask, abort, redirect, render_template, request, send_file
from werkzeug.middleware.proxy_fix import ProxyFix

import leetcode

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


def IsRateLimited(ip):
    now = time.monotonic()
    for key, times in list(recent_messages.items()):
        fresh = [t for t in times if now - t < RATE_WINDOW]
        if fresh:
            recent_messages[key] = fresh
        else:
            recent_messages.pop(key, None)
    times = recent_messages.setdefault(ip, [])
    if len(times) >= RATE_LIMIT:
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

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)

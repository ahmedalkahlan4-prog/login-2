import http.server
import socketserver
import sqlite3
import json
from html import escape

PORT = 3000
DB_FILE = 'database.sqlite'


def init_db():
    conn = sqlite3.connect(DB_FILE)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            identifier TEXT NOT NULL,
            password TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now', 'localtime'))
        )
    ''')
    conn.commit()
    conn.close()


LOGIN_HTML = '''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Log in</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
      background: #0a0a0f;
      color: white;
      min-height: 100vh;
    }

    /* Background page (behind the modal) */
    .page {
      min-height: 100vh;
      padding: 24px;
      display: flex;
      flex-direction: column;
    }
    .page-nav {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 60px;
    }
    .brand { font-size: 22px; font-weight: 700; opacity: 0.6; }
    .open-login {
      background: #fe2c55;
      color: white;
      border: none;
      padding: 10px 22px;
      border-radius: 4px;
      font-size: 14px;
      font-weight: 600;
      cursor: pointer;
      font-family: inherit;
    }
    .open-login:hover { background: #e02849; }
    .page-content {
      max-width: 600px;
      margin: 0 auto;
      text-align: center;
      padding: 40px 20px;
      opacity: 0.5;
    }
    .page-content h2 { font-size: 28px; margin-bottom: 12px; font-weight: 600; }
    .page-content p { color: #aaa; line-height: 1.6; }

    /* Modal overlay */
    .modal-overlay {
      position: fixed;
      inset: 0;
      background: rgba(0, 0, 0, 0.7);
      display: flex;
      align-items: center;
      justify-content: center;
      z-index: 1000;
      padding: 20px;
      animation: fadeIn 0.2s ease;
    }
    .modal-overlay.hidden { display: none; }
    @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }

    /* Modal box */
    .modal {
      background: #161823;
      border-radius: 12px;
      width: 100%;
      max-width: 540px;
      max-height: 92vh;
      overflow-y: auto;
      position: relative;
      display: flex;
      flex-direction: column;
      animation: slideUp 0.25s ease;
    }
    @keyframes slideUp {
      from { transform: translateY(20px); opacity: 0; }
      to { transform: translateY(0); opacity: 1; }
    }

    .modal-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 16px 20px 0;
    }
    .icon-btn {
      background: none;
      border: none;
      color: white;
      cursor: pointer;
      width: 36px;
      height: 36px;
      display: flex;
      align-items: center;
      justify-content: center;
      border-radius: 50%;
      font-size: 22px;
      padding: 0;
      line-height: 1;
      font-family: inherit;
    }
    .close-btn { background: rgba(255,255,255,0.08); }
    .close-btn:hover { background: rgba(255,255,255,0.15); }

    .modal-body {
      padding: 8px 40px 40px;
    }
    h1 {
      text-align: center;
      font-size: 32px;
      font-weight: 700;
      margin-bottom: 32px;
    }
    .label-row {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 12px;
    }
    .label { font-weight: 600; font-size: 15px; color: white; }
    .alt-link {
      color: white;
      font-size: 14px;
      font-weight: 600;
      text-decoration: none;
      cursor: pointer;
      opacity: 0.85;
    }
    .alt-link:hover { opacity: 1; }
    .field {
      position: relative;
      margin-bottom: 12px;
    }
    .field input {
      width: 100%;
      background: #2a2a2c;
      border: 1px solid transparent;
      color: white;
      padding: 16px 50px 16px 16px;
      font-size: 16px;
      border-radius: 4px;
      outline: none;
      font-family: inherit;
    }
    .field input::placeholder { color: #888; }
    .field input:focus { border-color: #555; }
    .toggle-pw {
      position: absolute;
      right: 12px;
      top: 50%;
      transform: translateY(-50%);
      background: none;
      border: none;
      color: #888;
      cursor: pointer;
      font-size: 18px;
      padding: 4px;
    }
    .toggle-pw:hover { color: white; }
    .forgot {
      color: white;
      font-size: 14px;
      font-weight: 600;
      text-decoration: none;
      display: inline-block;
      margin: 4px 0 24px;
      opacity: 0.9;
    }
    .forgot:hover { opacity: 1; }
    .login-btn {
      width: 100%;
      background: #38383a;
      color: white;
      border: none;
      padding: 16px;
      font-size: 16px;
      font-weight: 600;
      border-radius: 4px;
      cursor: pointer;
      margin-bottom: 12px;
      transition: background 0.2s;
      font-family: inherit;
    }
    .login-btn.active { background: #fe2c55; }
    .login-btn.active:hover { background: #e02849; }
    #status { text-align: center; min-height: 18px; font-size: 14px; margin-top: 4px; }
    #status.success { color: #4ade80; }
    #status.error { color: #ef4444; }

    .modal-footer {
      padding: 20px;
      text-align: center;
      font-size: 14px;
      color: #ccc;
      border-top: 1px solid rgba(255,255,255,0.08);
    }
    .modal-footer a {
      color: #fe2c55;
      font-weight: 600;
      text-decoration: none;
      margin-left: 4px;
    }
    .modal-footer a:hover { text-decoration: underline; }

    @media (max-width: 600px) {
      .modal-body { padding: 8px 24px 32px; }
      h1 { font-size: 26px; }
    }
  </style>
</head>
<body>

  <!-- Background page -->
  <div class="page">
    <div class="page-nav">
      <span class="brand">Welcome</span>
      <button class="open-login" id="openLogin" type="button">Log in</button>
    </div>
    <div class="page-content">
      <h2>Welcome</h2>
      <p>Click the Log in button to open the login modal.</p>
    </div>
  </div>

  <!-- Modal overlay (visible by default) -->
  <div class="modal-overlay" id="modalOverlay">
    <div class="modal">
      <div class="modal-header">
        <button class="icon-btn" type="button" aria-label="Back">&larr;</button>
        <button class="icon-btn close-btn" type="button" id="closeModal" aria-label="Close">&times;</button>
      </div>
      <div class="modal-body">
        <h1>Log in</h1>
        <form id="loginForm">
          <div class="label-row">
            <span class="label">Email or username</span>
            <a href="#" class="alt-link">Log in with phone</a>
          </div>
          <div class="field">
            <input type="text" id="identifier" name="identifier" placeholder="Email or username" required autofocus>
          </div>
          <div class="field">
            <input type="password" id="password" name="password" placeholder="Password" required>
            <button type="button" class="toggle-pw" id="togglePw" aria-label="Show password">&#128065;</button>
          </div>
          <a href="#" class="forgot">Forgot password?</a>
          <button type="submit" class="login-btn" id="loginBtn">Log in</button>
          <p id="status"></p>
        </form>
      </div>
      <div class="modal-footer">
        Don&apos;t have an account?<a href="#">Sign up</a>
      </div>
    </div>
  </div>

  <script>
    const form = document.getElementById('loginForm');
    const idInput = document.getElementById('identifier');
    const pwInput = document.getElementById('password');
    const btn = document.getElementById('loginBtn');
    const status = document.getElementById('status');
    const togglePw = document.getElementById('togglePw');
    const modal = document.getElementById('modalOverlay');
    const closeBtn = document.getElementById('closeModal');
    const openBtn = document.getElementById('openLogin');

    function checkInputs() {
      btn.classList.toggle('active', idInput.value.length > 0 && pwInput.value.length > 0);
    }
    idInput.addEventListener('input', checkInputs);
    pwInput.addEventListener('input', checkInputs);

    togglePw.addEventListener('click', () => {
      pwInput.type = pwInput.type === 'password' ? 'text' : 'password';
    });

    closeBtn.addEventListener('click', () => modal.classList.add('hidden'));
    openBtn.addEventListener('click', () => {
      modal.classList.remove('hidden');
      idInput.focus();
    });
    modal.addEventListener('click', (e) => {
      if (e.target === modal) modal.classList.add('hidden');
    });

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        const res = await fetch('/save', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ identifier: idInput.value, password: pwInput.value })
        });
        if (res.ok) {
          status.textContent = 'Saved successfully';
          status.className = 'success';
          form.reset();
          checkInputs();
        } else {
          status.textContent = 'Error saving';
          status.className = 'error';
        }
      } catch (err) {
        status.textContent = 'Connection error';
        status.className = 'error';
      }
    });
  </script>
</body>
</html>'''


def view_html(rows):
    if rows:
        rows_html = ''.join(
            f'<tr><td>{row[0]}</td><td>{escape(row[1])}</td><td>{escape(row[2])}</td><td>{row[3]}</td></tr>'
            for row in rows
        )
        table = (
            '<table><thead><tr>'
            '<th>ID</th><th>Email/Username/Phone</th><th>Password</th><th>Saved at</th>'
            f'</tr></thead><tbody>{rows_html}</tbody></table>'
        )
    else:
        table = '<div class="empty">No entries yet. Go back and submit the form.</div>'

    return f'''<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Database entries</title>
<style>
  body {{ font-family: system-ui, sans-serif; padding: 40px; background: #f5f5f7; color: #333; }}
  h1 {{ margin-bottom: 24px; }}
  table {{ border-collapse: collapse; width: 100%; background: white; box-shadow: 0 1px 3px rgba(0,0,0,.1); border-radius: 8px; overflow: hidden; }}
  th, td {{ padding: 12px 16px; text-align: left; border-bottom: 1px solid #eee; }}
  th {{ background: #fafafa; font-weight: 600; color: #555; }}
  a {{ color: #667eea; text-decoration: none; }}
  a:hover {{ text-decoration: underline; }}
  .empty {{ padding: 40px; text-align: center; color: #999; background: white; border-radius: 8px; }}
  .top {{ margin-bottom: 16px; }}
</style></head><body>
<h1>Database entries ({len(rows)})</h1>
<p class="top"><a href="/">&larr; Back to login</a></p>
{table}
</body></html>'''


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send_html(self, body, status=200):
        self.send_response(status)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(body.encode('utf-8'))

    def _send_json(self, body, status=200):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(body.encode('utf-8'))

    def do_GET(self):
        if self.path == '/':
            self._send_html(LOGIN_HTML)
        elif self.path == '/view':
            conn = sqlite3.connect(DB_FILE)
            rows = conn.execute(
                'SELECT id, identifier, password, created_at FROM users ORDER BY id DESC'
            ).fetchall()
            conn.close()
            self._send_html(view_html(rows))
        else:
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b'Not found')

    def do_POST(self):
        if self.path != '/save':
            self.send_response(404)
            self.end_headers()
            return
        length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(length).decode('utf-8')
        try:
            data = json.loads(body)
            identifier = (data.get('identifier') or '').strip()
            password = (data.get('password') or '').strip()
            if not identifier or not password:
                self._send_json('{"error":"Both fields required"}', status=400)
                return
            conn = sqlite3.connect(DB_FILE)
            conn.execute(
                'INSERT INTO users (identifier, password) VALUES (?, ?)',
                (identifier, password)
            )
            conn.commit()
            conn.close()
            self._send_json('{"success":true}')
        except Exception:
            self._send_json('{"error":"Server error"}', status=500)


if __name__ == '__main__':
    init_db()
    print()
    print('  Login project running')
    print('  ---------------------')
    print(f'  Login page:    http://localhost:{PORT}')
    print(f'  View entries:  http://localhost:{PORT}/view')
    print()
    print('  Press Ctrl+C to stop')
    print()
    with socketserver.TCPServer(('', PORT), Handler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print('\n  Stopped.')

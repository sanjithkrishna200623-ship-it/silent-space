from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3

app = Flask(__name__)
app.secret_key = 'secret123'


# ---------------- DATABASE ----------------
def init_db():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    # USERS
    c.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT
    )
    ''')

    # POSTS
    c.execute('''
    CREATE TABLE IF NOT EXISTS posts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        content TEXT,
        mood TEXT
    )
    ''')

    # LIKES
    c.execute('''
    CREATE TABLE IF NOT EXISTS likes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        post_id INTEGER
    )
    ''')

    # COMMENTS (parent_id for replies)
    c.execute('''
    CREATE TABLE IF NOT EXISTS comments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        post_id INTEGER,
        content TEXT,
        parent_id INTEGER
    )
    ''')

    conn.commit()
    conn.close()

init_db()


# ---------------- REGISTER ----------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        try:
            c.execute("INSERT INTO users (username, password) VALUES (?, ?)",
                      (username, password))
            conn.commit()
        except:
            conn.close()
            return "Username already exists!"
        conn.close()
        return redirect(url_for('login'))

    return render_template('register.html')


# ---------------- LOGIN ----------------
@app.route('/', methods=['GET', 'POST'])
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?",
                  (username, password))
        user = c.fetchone()
        conn.close()

        if user:
            session['user_id'] = user[0]
            session['username'] = user[1]
            return redirect(url_for('dashboard'))
        else:
            return "Invalid Credentials!"

    return render_template('login.html')


# ---------------- DASHBOARD ----------------
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    # All posts
    c.execute("""
    SELECT posts.id, posts.content, posts.mood, users.username
    FROM posts
    JOIN users ON posts.user_id = users.id
    ORDER BY posts.id DESC
    """)
    posts = c.fetchall()

    # Like count
    c.execute("SELECT post_id, COUNT(*) FROM likes GROUP BY post_id")
    like_data = c.fetchall()
    like_counts = {row[0]: row[1] for row in like_data}

    # All comments
    c.execute("""
    SELECT comments.id, comments.post_id, comments.content,
           comments.parent_id, users.username
    FROM comments
    JOIN users ON comments.user_id = users.id
    """)
    comments = c.fetchall()

    conn.close()

    return render_template(
        'dashboard.html',
        posts=posts,
        comments=comments,
        like_counts=like_counts,
        username=session['username']
    )


# ---------------- ADD POST ----------------
@app.route('/add_post', methods=['GET', 'POST'])
def add_post():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        content = request.form['content']
        mood = request.form['mood']

        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute("INSERT INTO posts (user_id, content, mood) VALUES (?, ?, ?)",
                  (session['user_id'], content, mood))
        conn.commit()
        conn.close()

        return redirect(url_for('dashboard'))

    return render_template('add_post.html')


# ---------------- LIKE ----------------
@app.route('/like/<int:post_id>')
def like(post_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    # prevent duplicate like
    c.execute("SELECT * FROM likes WHERE user_id=? AND post_id=?",
              (session['user_id'], post_id))
    existing = c.fetchone()

    if not existing:
        c.execute("INSERT INTO likes (user_id, post_id) VALUES (?, ?)",
                  (session['user_id'], post_id))
        conn.commit()

    conn.close()
    return redirect(url_for('dashboard'))


# ---------------- COMMENT ----------------
@app.route('/comment/<int:post_id>', methods=['POST'])
def comment(post_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    content = request.form['content']
    parent_id = request.form.get('parent_id')

    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    c.execute("""
    INSERT INTO comments (user_id, post_id, content, parent_id)
    VALUES (?, ?, ?, ?)
    """, (session['user_id'], post_id, content, parent_id))

    conn.commit()
    conn.close()

    return redirect(url_for('dashboard'))


# ---------------- TIPS ----------------
@app.route('/tips')
def tips():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('tips.html')


# ---------------- LOGOUT ----------------
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# ---------------- RUN ----------------
if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5000, debug=True)
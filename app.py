from flask import Flask, request, render_template, redirect, url_for, session, flash
import sqlite3
import hashlib

app = Flask(__name__)

app.secret_key = "some_random_secret_key_change_later"


@app.route('/')
def home():
    if 'user_id' in session:
        username = session.get('username')
        return (
            f"Hello {username}! You are logged in.<br>"
            f"<a href='{url_for('logout')}'>Logout</a>"
        )

    return (
        "You are not logged in. "
        f"<a href='{url_for('login')}'>Login</a> or "
        f"<a href='{url_for('register')}'>Register</a>"
    )


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']

        hashed_password = hashlib.sha256(password.encode()).hexdigest()

        conn = sqlite3.connect('blog.db')
        cur = conn.cursor()

        cur.execute("INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
                    (username, email, hashed_password))
        conn.commit()
        conn.close()

        flash("Registration successful! Please log in.", "success")
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        return render_template('login.html')

    email = request.form['email']
    password = request.form['password']

    hashed_password = hashlib.sha256(password.encode()).hexdigest()

    conn = sqlite3.connect('blog.db')
    cur = conn.cursor()

    cur.execute(
        "SELECT id, username, password FROM users WHERE email=?", (email,))
    user = cur.fetchone()

    conn.close()

    if user is None:
        flash("No account found with that email.", "error")
        return redirect(url_for('login'))

    user_id = user[0]
    username_in_db = user[1]
    password_in_db = user[2]

    if hashed_password == password_in_db:
        session['user_id'] = user_id
        session['username'] = username_in_db

        flash("Logged in successfully!", "success")
        return redirect(url_for('home'))
    else:
        flash("Wrong password. Try again.", "error")
        return redirect(url_for('login'))


@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out.", "success")  # remove all data from session
    return redirect(url_for('home'))


@app.route('/create_post', methods=['GET', 'POST'])
def create_post():
    if request.method == 'GET':
        return render_template('create_post.html')

    title = request.form['title']
    content = request.form['content']
    user_id = session['user_id']

    conn = sqlite3.connect('blog.db')
    cur = conn.cursor()

    if 'user_id' not in session:
        flash("log in kro ji pehle.", "error")
        return redirect(url_for('login'))

    cur.execute("INSERT INTO posts (user_id,title,content)VALUES(?,?,?)",
                (user_id, title, content)
                )

    conn.commit()
    conn.close()

    flash("Post created!", "success")
    return redirect(url_for('view_posts'))


@app.route('/posts')
def view_posts():
    conn = sqlite3.connect('blog.db')
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    cur.execute("""
        SELECT 
            posts.id,
            posts.user_id,          
            posts.title,
            posts.content,
            posts.created_at,
            users.username
        FROM posts
        JOIN users ON posts.user_id = users.id
        ORDER BY posts.created_at DESC
    """)

    posts = cur.fetchall()
    conn.close()

    return render_template('view_posts.html', posts=posts)


@app.route('/edit_post/<int:post_id>', methods=['GET', 'POST'])
def edit_post(post_id):
    if 'user_id' not in session:
        return "login karo pehle"

    conn = sqlite3.connect('blog.db')
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    cur.execute("SELECT*FROM posts where id =?", (post_id,))
    post = cur.fetchone()

    if post is None:
        conn.close()
        return "post nai hai idhar"

    logged_in_user_id = session['user_id']
    if post['user_id'] != session['user_id']:
        conn.close()
        flash("You cannot edit someone else's post.", "error")
        return redirect(url_for('view_posts'))

    if request.method == 'GET':
        conn.close()
        return render_template('edit_post.html', post=post)

    new_title = request.form['title']
    new_content = request.form['content']

    cur.execute(
        "UPDATE posts SET title = ?, content = ? WHERE id=?",
        (new_title, new_content, post_id)
    )

    conn.commit()
    conn.close()

    flash("Post updated!", "success")
    return redirect(url_for('view_posts'))


@app.route('/delete_post/<int:post_id>')
def delete_post(post_id):
    # Must be logged in
    if 'user_id' not in session:
        return "You must log in first."

    conn = sqlite3.connect('blog.db')
    cur = conn.cursor()

    # Check the post exists + owner
    cur.execute("SELECT user_id FROM posts WHERE id = ?", (post_id,))
    post = cur.fetchone()

    if post is None:
        conn.close()
        return "Post not found."

    # Permission check
    if post[0] != session['user_id']:
        conn.close()
        flash("You cannot delete someone else's post.", "error")
        return redirect(url_for('view_posts'))

    # Delete the post
    cur.execute("DELETE FROM posts WHERE id = ?", (post_id,))
    conn.commit()
    conn.close()

    flash("Post deleted.", "success")
    return redirect(url_for('view_posts'))


@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404


if __name__ == '__main__':
    app.run(debug=True)

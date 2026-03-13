from flask import Flask, request, jsonify, render_template, make_response
import sqlite3

app = Flask(__name__)
DATABASE = 'database.db'
ADMIN_KEY = '12345'

# Ma'lumotlar bazasiga ulanish funksiyasi
def get_db():
    db = sqlite3.connect(DATABASE)
    # Bu qator row-larni lug'at (dict) ko'rinishida olish imkonini beradi
    db.row_factory = sqlite3.Row
    return db

# Bazani yaratish
def init_db():
    with app.app_context():
        db = get_db()
        db.execute('''
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                company_name TEXT NOT NULL,
                location TEXT NOT NULL,
                salary TEXT,
                job_type TEXT NOT NULL,
                experience TEXT,
                description TEXT NOT NULL,
                requirements TEXT,
                phone TEXT,
                telegram TEXT
            )
        ''')
        db.commit()


def get_filtered_jobs(search_term: str = '', location: str = '', job_type: str = ''):
    db = get_db()
    query = 'SELECT * FROM jobs'
    where_clauses = []
    params = []

    if search_term:
        like = f"%{search_term.lower()}%"
        where_clauses.append(
            '''
            (
                lower(title) LIKE ?
                OR lower(company_name) LIKE ?
                OR lower(description) LIKE ?
                OR lower(COALESCE(requirements, '')) LIKE ?
            )
            '''
        )
        params.extend([like, like, like, like])

    if location:
        where_clauses.append('lower(location) LIKE ?')
        params.append(f"%{location.lower()}%")

    if job_type:
        where_clauses.append('lower(job_type) = ?')
        params.append(job_type.lower())

    if where_clauses:
        query += ' WHERE ' + ' AND '.join(where_clauses)

    query += ' ORDER BY id DESC'
    return db.execute(query, params).fetchall()


def insert_job(data):
    db = get_db()
    cursor = db.execute(
        '''
        INSERT INTO jobs (
            title, company_name, location, salary, job_type,
            experience, description, requirements, phone, telegram
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''',
        (
            data.get('title', '').strip(),
            data.get('company_name', '').strip(),
            data.get('location', '').strip(),
            data.get('salary', '').strip(),
            data.get('job_type', '').strip(),
            data.get('experience', '').strip(),
            data.get('description', '').strip(),
            data.get('requirements', '').strip(),
            data.get('phone', '').strip(),
            data.get('telegram', '').strip(),
        ),
    )
    db.commit()
    return cursor.lastrowid


def validate_required_fields(data):
    required_fields = ['title', 'company_name', 'location', 'job_type', 'description']
    return [field for field in required_fields if not str(data.get(field, '')).strip()]


def current_filters():
    return {
        'search_term': (request.values.get('q', '') or '').strip(),
        'location': (request.values.get('location', '') or '').strip(),
        'job_type': (request.values.get('job_type', '') or '').strip(),
    }

@app.route("/")
def home():
    return render_template("index.html")


@app.route('/jobs', methods=['GET'])
def jobs_partial():
    rows = get_filtered_jobs(**current_filters())
    return render_template('partials/jobs_list.html', jobs=rows)


@app.route('/jobs', methods=['POST'])
def create_job_htmx():
    data = request.form
    missing = validate_required_fields(data)

    if missing:
        return (
            render_template(
                'partials/form_message.html',
                message=f"Majburiy maydonlar toʻldirilmagan: {', '.join(missing)}",
                message_type='error',
            ),
            400,
        )

    insert_job(data)
    response = make_response(
        render_template(
            'partials/form_message.html',
            message='Eʼlon muvaffaqiyatli joylandi.',
            message_type='success',
        ),
        201,
    )
    response.headers['HX-Trigger'] = 'jobsChanged'
    return response


@app.route('/jobs/<int:job_id>', methods=['DELETE'])
def delete_job_htmx(job_id: int):
    admin_key = (request.headers.get('X-Admin-Key') or request.headers.get('HX-Prompt') or '').strip()
    filters = current_filters()

    if admin_key != ADMIN_KEY:
        rows = get_filtered_jobs(**filters)
        return (
            render_template(
                'partials/jobs_list.html',
                jobs=rows,
                form_message='Oʻchirish uchun admin kalit notoʻgʻri.',
                form_message_type='error',
            ),
            403,
        )

    db = get_db()
    cursor = db.execute('DELETE FROM jobs WHERE id = ?', (job_id,))
    db.commit()

    if cursor.rowcount == 0:
        rows = get_filtered_jobs(**filters)
        return (
            render_template(
                'partials/jobs_list.html',
                jobs=rows,
                form_message='Eʼlon topilmadi.',
                form_message_type='error',
            ),
            404,
        )

    rows = get_filtered_jobs(**filters)
    return render_template(
        'partials/jobs_list.html',
        jobs=rows,
        form_message='Eʼlon o‘chirildi.',
        form_message_type='success',
    )

@app.route('/api/jobs', methods=['GET'])
def get_jobs():
    rows = get_filtered_jobs(**current_filters())
    jobs = [dict(row) for row in rows]
    return jsonify(jobs)

@app.route('/api/jobs', methods=['POST'])
def create_job():
    data = request.get_json(silent=True) or {}

    missing = validate_required_fields(data)
    if missing:
        return jsonify({'error': f"Majburiy maydonlar toʻldirilmagan: {', '.join(missing)}"}), 400

    job_id = insert_job(data)
    db = get_db()
    job = db.execute('SELECT * FROM jobs WHERE id = ?', (job_id,)).fetchone()
    return jsonify(dict(job)), 201

@app.route('/api/jobs/<int:job_id>', methods=['DELETE'])
def delete_job(job_id: int):
    admin_key = (request.headers.get('X-Admin-Key') or request.headers.get('HX-Prompt') or '').strip()
    if admin_key != ADMIN_KEY:
        return jsonify({'error': 'Oʻchirish uchun admin kalit notoʻgʻri.'}), 403

    db = get_db()
    cursor = db.execute('DELETE FROM jobs WHERE id = ?', (job_id,))
    db.commit()

    if cursor.rowcount == 0:
        return jsonify({'error': 'Eʼlon topilmadi.'}), 404

    return jsonify({'message': 'Eʼlon o‘chirildi.'})

if __name__ == '__main__':
    init_db()
    app.run(debug=True)

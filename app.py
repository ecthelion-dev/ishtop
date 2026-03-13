from flask import Flask, request, jsonify, render_template
import sqlite3
import os

app = Flask(__name__)
DATABASE = 'database.db'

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

@app.route("/")
def home():
    # Avvalgi HTML faylingizni templates papkasiga joylashtiring
    return render_template("index.html")

@app.route('/api/jobs', methods=['GET'])
def get_jobs():
    db = get_db()
    # Qidiruv va filter mantiqi bu yerda bo'lishi mumkin
    rows = db.execute('SELECT * FROM jobs ORDER BY id DESC').fetchall()
    jobs = [dict(row) for row in rows]
    return jsonify(jobs)

@app.route('/api/jobs', methods=['POST'])
def create_job():
    data = request.get_json(silent=True) or {}
    
    required_fields = ['title', 'company_name', 'location', 'job_type', 'description']
    missing = [field for field in required_fields if not str(data.get(field, '')).strip()]
    
    if missing:
        return jsonify({'error': f"Majburiy maydonlar toʻldirilmagan: {', '.join(missing)}"}), 400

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
    
    job_id = cursor.lastrowid
    job = db.execute('SELECT * FROM jobs WHERE id = ?', (job_id,)).fetchone()
    return jsonify(dict(job)), 201

@app.route('/api/jobs/<int:job_id>', methods=['DELETE'])
def delete_job(job_id: int):
    admin_key = request.headers.get('X-Admin-Key', '')
    if admin_key != '12345':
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
CREATE TABLE IF NOT EXISTS users (
    user_id SERIAL PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin', 'mentor', 'student', 'parent'))
);

CREATE TABLE IF NOT EXISTS mentors (
    mentor_id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    user_id INTEGER UNIQUE REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS students (
    student_id SERIAL PRIMARY KEY,
    roll_no TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    mentor_id INTEGER REFERENCES mentors(mentor_id),
    user_id INTEGER UNIQUE REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS parents (
    parent_id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    student_id INTEGER REFERENCES students(student_id) ON DELETE CASCADE,
    user_id INTEGER UNIQUE REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS marks (
    mark_id SERIAL PRIMARY KEY,
    student_id INTEGER REFERENCES students(student_id) ON DELETE CASCADE,
    subject TEXT NOT NULL,
    marks INTEGER NOT NULL,
    mentor_id INTEGER REFERENCES mentors(mentor_id) ON DELETE SET NULL,
    published BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS announcements (
    announcement_id SERIAL PRIMARY KEY,
    mentor_id INTEGER REFERENCES mentors(mentor_id) ON DELETE SET NULL,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    target_role TEXT NOT NULL CHECK (target_role IN ('student', 'parent', 'both')),
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

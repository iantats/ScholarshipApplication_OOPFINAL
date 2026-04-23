CREATE DATABASE IF NOT EXISTS scholarship_portal CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE scholarship_portal;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(160) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('admin','student') NOT NULL DEFAULT 'student',
    course VARCHAR(120),
    student_no VARCHAR(80) UNIQUE,
    contact VARCHAR(80),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS scholarships (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(180) NOT NULL,
    description TEXT NOT NULL,
    amount DECIMAL(10,2) NOT NULL DEFAULT 0,
    slots INT NOT NULL DEFAULT 1,
    deadline DATE NOT NULL,
    requirements TEXT NOT NULL,
    status ENUM('Open','Closed') NOT NULL DEFAULT 'Open',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS applications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    scholarship_id INT NOT NULL,
    full_name VARCHAR(160) NOT NULL,
    student_no VARCHAR(80) NOT NULL,
    course VARCHAR(120) NOT NULL,
    year_level VARCHAR(60) NOT NULL,
    gwa DECIMAL(4,2) NOT NULL,
    household_income DECIMAL(12,2) NOT NULL,
    address TEXT NOT NULL,
    contact VARCHAR(80) NOT NULL,
    guardian_name VARCHAR(160) NOT NULL,
    statement TEXT NOT NULL,
    document_path VARCHAR(255),
    status ENUM('Pending','Approved','Rejected') NOT NULL DEFAULT 'Pending',
    remarks TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY unique_student_scholarship (student_id, scholarship_id),
    FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (scholarship_id) REFERENCES scholarships(id) ON DELETE CASCADE
);

INSERT INTO scholarships (title, description, amount, slots, deadline, requirements, status)
SELECT 'Academic Excellence Scholarship', 'For students with outstanding academic performance and active school involvement.', 15000.00, 25, '2026-08-30', 'Latest grades, certificate of enrollment, valid school ID, and good moral certificate.', 'Open'
WHERE NOT EXISTS (SELECT 1 FROM scholarships WHERE title='Academic Excellence Scholarship');

INSERT INTO scholarships (title, description, amount, slots, deadline, requirements, status)
SELECT 'Financial Assistance Grant', 'For qualified students who need financial support to continue their studies.', 10000.00, 40, '2026-09-15', 'Proof of income, barangay indigency certificate, enrollment form, and valid school ID.', 'Open'
WHERE NOT EXISTS (SELECT 1 FROM scholarships WHERE title='Financial Assistance Grant');

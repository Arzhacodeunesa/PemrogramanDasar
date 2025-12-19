
CREATE DATABASE IF NOT EXISTS hospital_system;
USE hospital_system;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100),
    phone VARCHAR(20),
    role ENUM('admin', 'doctor', 'staff', 'patient') NOT NULL,
    specialization VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);



CREATE TABLE IF NOT EXISTS patients (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    dob DATE,
    gender ENUM('Laki-laki', 'Perempuan') NOT NULL,
    address TEXT,
    phone VARCHAR(20),
    email VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);


CREATE TABLE IF NOT EXISTS doctors (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    name VARCHAR(100) NOT NULL,
    specialization VARCHAR(100),
    license_number VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);


CREATE TABLE IF NOT EXISTS appointments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id INT,
    doctor_id INT,
    appointment_date DATETIME NOT NULL,
    status ENUM('pending', 'confirmed', 'cancelled', 'completed') DEFAULT 'pending',
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE SET NULL,
    FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE SET NULL
);


CREATE TABLE IF NOT EXISTS health_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id INT,
    doctor_id INT,
    age INT,
    weight DECIMAL(5,2),
    height DECIMAL(5,2),
    blood_sugar INT,
    blood_pressure VARCHAR(20),
    bmi DECIMAL(5,2),
    bmi_category VARCHAR(20),
    sugar_status VARCHAR(20),
    pressure_status VARCHAR(20),
    risk_level VARCHAR(20),
    recommendation TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE SET NULL,
    FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE SET NULL
);


INSERT INTO users (username, password, name, email, phone, role, specialization) VALUES
('admin', 'admin123', 'Admin Sistem', 'admin@example.com', '081112223334', 'admin', NULL),
('dokter', 'dokter123', 'Dr. Ahmad Santoso', 'dokter@example.com', '081234567890', 'doctor', 'Penyakit Dalam'),
('staff', 'staff123', 'Staff Demo', 'staff@example.com', '081298765432', 'staff', NULL),
('pasien1', 'pasien123', 'Pasien Demo', 'pasien@example.com', '081555666777', 'patient', NULL);

INSERT INTO patients (name, dob, gender, phone, email) VALUES
('FAHMI UNESA', '1990-05-15', 'Laki-laki', '081234567891', 'fahmi@example.com'),
('ARZHA UNESA', '1985-11-22', 'Laki-laki', '081234567892', 'arzha@example.com');

INSERT INTO doctors (user_id, name, specialization, license_number) VALUES
(2, 'Dr. Ahmad Santoso', 'Penyakit Dalam', 'DR-001'),
(2, 'Dr. Sari Dewi', 'Anak', 'DR-002');

INSERT INTO appointments (patient_id, doctor_id, appointment_date, status) VALUES
(1, 1, '2024-01-25 10:00:00', 'confirmed');
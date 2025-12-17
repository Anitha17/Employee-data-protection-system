show databases;

CREATE DATABASE secure_hr CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
use secure_hr;
CREATE TABLE  users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARBINARY(100) NOT NULL,
    role ENUM('admin','hr','employee') NOT NULL,
    kek_salt VARBINARY(32) NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE  employee_keys (
    emp_user_id INT NOT NULL,
    wrapped_key VARBINARY(256) NOT NULL,
    nonce VARBINARY(16) NOT NULL,
    auth_tag VARBINARY(16) NOT NULL,
    PRIMARY KEY (emp_user_id),
    CONSTRAINT fk_emp_keys_user FOREIGN KEY (emp_user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE  hr_employee_map (
    hr_user_id INT NOT NULL,
    emp_user_id INT NOT NULL,
    PRIMARY KEY (hr_user_id, emp_user_id),
    CONSTRAINT fk_map_hr FOREIGN KEY (hr_user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_map_emp FOREIGN KEY (emp_user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE  employee_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    emp_user_id INT NOT NULL,
    name_ct VARBINARY(1024) NULL,
    name_nonce VARBINARY(16) NULL,
    name_tag VARBINARY(16) NULL,

    salary_ct VARBINARY(1024) NULL,
    salary_nonce VARBINARY(16) NULL,
    salary_tag VARBINARY(16) NULL,

    contact_ct VARBINARY(1024) NULL,
    contact_nonce VARBINARY(16) NULL,
    contact_tag VARBINARY(16) NULL,

    aadhar_ct VARBINARY(1024) NULL,
    aadhar_nonce VARBINARY(16) NULL,
    aadhar_tag VARBINARY(16) NULL,

    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uniq_emp_record (emp_user_id),
    CONSTRAINT fk_rec_emp FOREIGN KEY (emp_user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE TABLE hr_keys (
    hr_user_id INT NOT NULL PRIMARY KEY,
    wrapped_key VARBINARY(256) NOT NULL,
    nonce VARBINARY(16) NOT NULL,
    auth_tag VARBINARY(16) NOT NULL,
    CONSTRAINT fk_hr_keys_user FOREIGN KEY (hr_user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE hr_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    hr_user_id INT NOT NULL UNIQUE,
    name_ct VARBINARY(1024),
    name_nonce VARBINARY(16),
    name_tag VARBINARY(16),
    contact_ct VARBINARY(1024),
    contact_nonce VARBINARY(16),
    contact_tag VARBINARY(16),
    salary_ct VARBINARY(1024),
    salary_nonce VARBINARY(16),
    salary_tag VARBINARY(16),
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_rec_hr FOREIGN KEY (hr_user_id) REFERENCES users(id) ON DELETE CASCADE
);

show tables;
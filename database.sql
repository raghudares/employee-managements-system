CREATE DATABASE ems;
USE ems;

CREATE TABLE user (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(100),
    password VARCHAR(100),
    role VARCHAR(20),
    is_verified INT DEFAULT 0
);

CREATE TABLE employee (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    dept VARCHAR(100),
    salary INT
);

CREATE TABLE contact (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    phone VARCHAR(20),
    email VARCHAR(100),
    reason TEXT
);


INSERT INTO user (email, password, role, is_verified)
VALUES ('saladinagaraghu40398@gmail.com', 'raghu123', 'admin', 1);

select * from user;
drop table user;



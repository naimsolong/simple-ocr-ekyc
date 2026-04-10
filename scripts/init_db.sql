-- Simple OCR E-KYC Database Initialization
-- Creates database and tables for Malaysian IC/Passport verification

CREATE DATABASE IF NOT EXISTS ekYC_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE ekyc_db;

-- Verification table
CREATE TABLE IF NOT EXISTS verification (
    id INT AUTO_INCREMENT PRIMARY KEY,
    verification_id VARCHAR(64) NOT NULL UNIQUE,
    status ENUM('PENDING', 'UPLOADED', 'PROCESSING', 'COMPLETED', 'FAILED') NOT NULL DEFAULT 'PENDING',
    document_type ENUM('IC_FRONT', 'IC_BACK', 'PASSPORT') NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_verification_id (verification_id),
    INDEX idx_status (status),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Verification images table
CREATE TABLE IF NOT EXISTS verification_image (
    id INT AUTO_INCREMENT PRIMARY KEY,
    verification_id VARCHAR(64) NOT NULL,
    image_type ENUM('IC_FRONT', 'IC_BACK', 'PASSPORT') NOT NULL,
    file_path VARCHAR(512) NOT NULL,
    original_filename VARCHAR(255),
    content_type VARCHAR(100),
    file_hash VARCHAR(64),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (verification_id) REFERENCES verification(verification_id) ON DELETE CASCADE,
    INDEX idx_verification_id (verification_id),
    INDEX idx_image_type (image_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Extracted data table
CREATE TABLE IF NOT EXISTS extracted_data (
    id INT AUTO_INCREMENT PRIMARY KEY,
    verification_id VARCHAR(64) NOT NULL,
    data_type ENUM('nric', 'passport') NOT NULL,
    json_data JSON NOT NULL,
    raw_ocr_text TEXT,
    ocr_confidence FLOAT DEFAULT 0.0,
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (verification_id) REFERENCES verification(verification_id) ON DELETE CASCADE,
    INDEX idx_verification_id (verification_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Liveness result table
CREATE TABLE IF NOT EXISTS liveness_result (
    id INT AUTO_INCREMENT PRIMARY KEY,
    verification_id VARCHAR(64) NOT NULL,
    selfie_path VARCHAR(512) NOT NULL,
    match_score FLOAT NOT NULL,
    confidence FLOAT NOT NULL,
    liveness_passed BOOLEAN NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (verification_id) REFERENCES verification(verification_id) ON DELETE CASCADE,
    INDEX idx_verification_id (verification_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

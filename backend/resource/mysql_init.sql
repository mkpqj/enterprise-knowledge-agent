CREATE DATABASE IF NOT EXISTS `ai_chatkit`
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE `ai_chatkit`;

CREATE TABLE IF NOT EXISTS `department` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `name` VARCHAR(50) NOT NULL,
  `parent_id` INT DEFAULT 0,
  `manager_id` INT DEFAULT 0,
  `create_time` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `edit_time` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uniq_department_name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `employee` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `employee_no` VARCHAR(50) NOT NULL,
  `name` VARCHAR(50) NOT NULL,
  `gender` INT NOT NULL DEFAULT 0,
  `birth_date` DATE DEFAULT NULL,
  `phone` VARCHAR(20) NOT NULL,
  `email` VARCHAR(100) NOT NULL,
  `department_id` INT NOT NULL,
  `position` VARCHAR(50) NOT NULL,
  `entry_date` DATE NOT NULL,
  `status` INT NOT NULL DEFAULT 2,
  `create_time` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `edit_time` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uniq_employee_no` (`employee_no`),
  KEY `idx_employee_name` (`name`),
  KEY `idx_employee_department_id` (`department_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `department` (`id`, `name`, `parent_id`, `manager_id`)
VALUES
  (1, 'human resource', 0, 0),
  (2, 'technology', 0, 0),
  (3, 'product', 0, 0)
ON DUPLICATE KEY UPDATE
  `name` = VALUES(`name`),
  `parent_id` = VALUES(`parent_id`),
  `manager_id` = VALUES(`manager_id`);

INSERT INTO `employee` (
  `id`, `employee_no`, `name`, `gender`, `birth_date`, `phone`,
  `email`, `department_id`, `position`, `entry_date`, `status`
)
VALUES
  (1, '1', 'jack', 1, '1990-10-01', '13800138000', 'jack@cc.com', 1, 'HR', '2025-01-01', 2),
  (2, '2', 'alice', 2, '1995-05-12', '13800138001', 'alice@cc.com', 2, 'AI Engineer', '2025-03-01', 2),
  (3, '3', 'tom', 1, '1993-08-20', '13800138002', 'tom@cc.com', 3, 'Product Manager', '2024-11-15', 2)
ON DUPLICATE KEY UPDATE
  `name` = VALUES(`name`),
  `gender` = VALUES(`gender`),
  `birth_date` = VALUES(`birth_date`),
  `phone` = VALUES(`phone`),
  `email` = VALUES(`email`),
  `department_id` = VALUES(`department_id`),
  `position` = VALUES(`position`),
  `entry_date` = VALUES(`entry_date`),
  `status` = VALUES(`status`);


-- 电商离线数仓：初始化数据库与批次变量
-- 运行方式：hive --hivevar dt=2025-01-05 -f 00_init_database.sql
CREATE DATABASE IF NOT EXISTS ecom_dw
COMMENT '电商订单与用户行为离线数仓';
USE ecom_dw;

-- ==============================================================
-- 企业知识库问答系统 - 数据库初始化脚本 (MySQL 8)
-- 数据库名: db_enterprise_qa  端口: 3308
-- ==============================================================

-- 创建数据库
CREATE DATABASE IF NOT EXISTS db_enterprise_qa DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE db_enterprise_qa;

-- -----------------------------------------------------------
-- 用户表: 存储管理员和普通用户信息
-- -----------------------------------------------------------
DROP TABLE IF EXISTS `user`;
CREATE TABLE `user` (
  `id`          INT           NOT NULL AUTO_INCREMENT  COMMENT '用户ID',
  `username`    VARCHAR(50)   NOT NULL                 COMMENT '用户名',
  `password`    VARCHAR(64)   NOT NULL                 COMMENT '密码(MD5加密)',
  `role`        VARCHAR(10)   NOT NULL DEFAULT 'user'  COMMENT '角色: admin-管理员, user-普通用户',
  `nickname`    VARCHAR(50)   DEFAULT NULL             COMMENT '昵称',
  `email`       VARCHAR(100)  DEFAULT NULL             COMMENT '邮箱',
  `avatar`      VARCHAR(255)  DEFAULT NULL             COMMENT '头像URL',
  `status`      TINYINT       NOT NULL DEFAULT 1       COMMENT '状态: 1-启用, 0-禁用',
  `create_time` DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_username` (`username`)
) ENGINE=InnoDB AUTO_INCREMENT=1 DEFAULT CHARSET=utf8mb4 COMMENT='用户表';

-- -----------------------------------------------------------
-- 知识库表: 存储知识库基本信息
-- -----------------------------------------------------------
DROP TABLE IF EXISTS `knowledge_base`;
CREATE TABLE `knowledge_base` (
  `id`          INT           NOT NULL AUTO_INCREMENT  COMMENT '知识库ID',
  `name`        VARCHAR(100)  NOT NULL                 COMMENT '知识库名称',
  `description` TEXT          DEFAULT NULL             COMMENT '知识库描述',
  `icon`        VARCHAR(255)  DEFAULT NULL             COMMENT '图标',
  `user_id`     INT           NOT NULL                 COMMENT '创建者用户ID',
  `status`      TINYINT       NOT NULL DEFAULT 1       COMMENT '状态: 1-启用, 0-禁用',
  `create_time` DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_user_id` (`user_id`),
  CONSTRAINT `fk_kb_user` FOREIGN KEY (`user_id`) REFERENCES `user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=1 DEFAULT CHARSET=utf8mb4 COMMENT='知识库表';

-- -----------------------------------------------------------
-- 文档表: 存储上传到知识库的文档内容
-- -----------------------------------------------------------
DROP TABLE IF EXISTS `document`;
CREATE TABLE `document` (
  `id`          INT           NOT NULL AUTO_INCREMENT  COMMENT '文档ID',
  `kb_id`       INT           NOT NULL                 COMMENT '所属知识库ID',
  `title`       VARCHAR(200)  NOT NULL                 COMMENT '文档标题',
  `content`     LONGTEXT      DEFAULT NULL             COMMENT '文档正文内容',
  `file_type`   VARCHAR(20)   DEFAULT 'text'           COMMENT '文件类型: text/pdf/docx/md',
  `file_path`   VARCHAR(500)  DEFAULT NULL             COMMENT '文件存储路径',
  `status`      TINYINT       NOT NULL DEFAULT 1       COMMENT '状态: 1-正常, 0-删除',
  `create_time` DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_kb_id` (`kb_id`),
  CONSTRAINT `fk_doc_kb` FOREIGN KEY (`kb_id`) REFERENCES `knowledge_base` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=1 DEFAULT CHARSET=utf8mb4 COMMENT='文档表';

-- -----------------------------------------------------------
-- 问答记录表: 存储用户提问和RAG回答的完整记录
-- -----------------------------------------------------------
DROP TABLE IF EXISTS `qa_record`;
CREATE TABLE `qa_record` (
  `id`          INT           NOT NULL AUTO_INCREMENT  COMMENT '记录ID',
  `user_id`     INT           NOT NULL                 COMMENT '提问用户ID',
  `kb_id`       INT           DEFAULT NULL             COMMENT '关联知识库ID',
  `question`    TEXT          NOT NULL                 COMMENT '用户问题',
  `answer`      LONGTEXT      DEFAULT NULL             COMMENT 'RAG回答内容',
  `sources`     TEXT          DEFAULT NULL             COMMENT '回答引用的文档来源(JSON格式)',
  `feedback`    TINYINT       DEFAULT NULL             COMMENT '用户反馈: 1-有用, 0-无用',
  `create_time` DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '提问时间',
  PRIMARY KEY (`id`),
  KEY `idx_user_id` (`user_id`),
  KEY `idx_kb_id` (`kb_id`),
  CONSTRAINT `fk_qa_user` FOREIGN KEY (`user_id`) REFERENCES `user` (`id`),
  CONSTRAINT `fk_qa_kb` FOREIGN KEY (`kb_id`) REFERENCES `knowledge_base` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB AUTO_INCREMENT=1 DEFAULT CHARSET=utf8mb4 COMMENT='问答记录表';

-- ==============================================================
-- 插入测试数据 (所有密码均为 123456 的 MD5 值)
-- MD5('123456') = e10adc3949ba59abbe56e057f20f883e
-- ==============================================================

-- 插入管理员账号
INSERT INTO `user` (`username`, `password`, `role`, `nickname`, `email`, `status`) VALUES
('admin',    'e10adc3949ba59abbe56e057f20f883e', 'admin', '系统管理员', 'admin@enterprise.com', 1),
('zhangsan', 'e10adc3949ba59abbe56e057f20f883e', 'user',  '张三',       'zhangsan@enterprise.com', 1),
('lisi',     'e10adc3949ba59abbe56e057f20f883e', 'user',  '李四',       'lisi@enterprise.com', 1),
('wangwu',   'e10adc3949ba59abbe56e057f20f883e', 'user',  '王五',       'wangwu@enterprise.com', 0);

-- 插入知识库测试数据
INSERT INTO `knowledge_base` (`name`, `description`, `icon`, `user_id`, `status`) VALUES
('公司规章制度',   '包含员工手册、考勤管理、绩效考核等公司内部制度文档', NULL, 1, 1),
('产品技术文档',   '涵盖产品架构、API接口文档、部署指南等技术资料',     NULL, 1, 1),
('运维知识库',     '服务器部署、监控告警、故障处理等运维相关文档',       NULL, 1, 1),
('市场营销指南',   '市场策略、竞品分析、营销活动方案等市场相关资料',     NULL, 2, 1);

-- 插入文档测试数据
INSERT INTO `document` (`kb_id`, `title`, `content`, `file_type`, `status`) VALUES
(1, '员工入职指南', '新员工入职流程包括以下步骤：\n1. 签订劳动合同\n2. 领取办公设备\n3. 开通系统账号\n4. 参加入职培训\n5. 分配导师', 'text', 1),
(1, '考勤管理制度', '公司实行弹性工作制，核心工作时间为9:30-18:00。员工每月可享受2天远程办公。请假需提前在OA系统提交申请，病假需提供医院证明。', 'text', 1),
(1, '绩效考核办法', '绩效考核每季度进行一次，分为自评、上级评价和跨部门评价三个环节。考核结果分为S/A/B/C/D五个等级，直接影响季度奖金和年度晋升。', 'text', 1),
(2, '系统架构概述', '本系统采用微服务架构，前端使用Vue3，后端使用Spring Cloud，数据库使用MySQL 8，缓存使用Redis，消息队列使用RabbitMQ。', 'text', 1),
(2, 'API接口规范', '所有API接口遵循RESTful规范，请求和响应数据格式为JSON。接口地址统一以/api/v1开头，需在Header中携带Token进行身份认证。', 'text', 1),
(2, '部署环境要求', '生产环境最低配置：4核CPU、16GB内存、100GB SSD磁盘。操作系统推荐CentOS 7+或Ubuntu 20.04+。需要预先安装Docker和Kubernetes。', 'text', 1),
(3, '服务器监控方案', '使用Prometheus + Grafana进行服务器监控。关键指标包括CPU使用率、内存使用率、磁盘IO、网络流量。告警阈值：CPU > 80%持续5分钟触发警告。', 'text', 1),
(3, '数据库备份策略', '数据库每天凌晨2:00进行全量备份，每4小时进行一次增量备份。备份保留30天。备份文件加密后上传至对象存储服务。', 'text', 1),
(3, '常见故障处理', '1. 服务宕机：重启服务并检查日志\n2. 数据库连接池满：调大连接数并排查慢查询\n3. 磁盘空间不足：清理日志和临时文件\n4. CPU飙升：使用top命令定位高消耗进程', 'text', 1),
(4, '2024年市场策略', '本年度市场策略重点：\n1. 加大线上渠道投入\n2. 拓展三四线城市市场\n3. 建立品牌联盟\n4. 优化用户增长模型', 'text', 1);

-- 插入问答记录测试数据
INSERT INTO `qa_record` (`user_id`, `kb_id`, `question`, `answer`, `sources`, `feedback`) VALUES
(2, 1, '请问公司的考勤制度是怎样的？', '公司实行弹性工作制，核心工作时间为9:30-18:00。员工每月可享受2天远程办公。请假需提前在OA系统提交申请，病假需提供医院证明。', '[{"title":"\u8003\u52e4\u7ba1\u7406\u5236\u5ea6","id":2}]', 1),
(2, 2, '系统的技术架构是什么？', '本系统采用微服务架构，前端使用Vue3，后端使用Spring Cloud，数据库使用MySQL 8，缓存使用Redis，消息队列使用RabbitMQ。', '[{"title":"\u7cfb\u7edf\u67b6\u6784\u6982\u8ff0","id":4}]', 1);

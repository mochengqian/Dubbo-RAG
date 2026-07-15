-- PostgreSQL Initial Data for Dubbo-RAG

INSERT INTO t_user (id, username, password, role, avatar, create_time, update_time, deleted)
VALUES (2001523723396308993, 'admin', 'admin', 'admin', NULL, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 0);

INSERT INTO t_sample_question (id, title, description, question, create_time, update_time, deleted)
VALUES
    ('2026071500000000001', '注册中心配置', '检索 dubbo-go 的公开配置资料', 'dubbo-go 中如何配置服务注册中心？', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 0),
    ('2026071500000000002', '错误与配置', '按错误线索查找可能相关的配置项', '这个错误可能与哪个配置项有关？', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 0),
    ('2026071500000000003', 'Issue 与修复', '核对公开 Issue 和对应 PR', '某个 Issue 是否已经有对应修复 PR？', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 0),
    ('2026071500000000004', '版本状态', '查找改动对应的公开 Release 信息', '某项改动在哪个版本发布？', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 0),
    ('2026071500000000005', '跨仓库关系', '检索两个 Dubbo 子项目的公开关联资料', 'dubbo-admin 与 dubbo-go-pixiu 在该功能上有什么关系？', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 0)
ON CONFLICT (id) DO UPDATE SET
    title = EXCLUDED.title,
    description = EXCLUDED.description,
    question = EXCLUDED.question,
    update_time = CURRENT_TIMESTAMP,
    deleted = 0;
